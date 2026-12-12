import Foundation

/// Valeur du portefeuille jour par jour depuis la première opération, recalculée dans le téléphone :
/// quantités détenues ce jour-là × clôture du jour (Yahoo), converties en euros au cours du jour.
/// Montant investi = prix de revient des lignes détenues (méthode du coût moyen).
/// Obligations : pas d'historique gratuit, valorisées au prix payé puis à l'estimation du jour.
struct PHPoint: Identifiable {
    var id: Date { d }
    var d: Date
    var v: Double
    var inv: Double
    /// Valeur et prix de revient de chaque ligne (ISIN) ce jour-là, pour la courbe d'une sélection
    var parts: [String: Double] = [:]
    var partsInv: [String: Double] = [:]
    var pl: Double { v - inv }

    /// Point restreint à une sélection de lignes (nil : tout le portefeuille, liquidités comprises).
    func only(_ isins: Set<String>?) -> PHPoint {
        guard let s = isins else { return self }
        var v = 0.0, inv = 0.0
        for k in s { v += parts[k] ?? 0; inv += partsInv[k] ?? 0 }
        return PHPoint(d: d, v: v, inv: inv)
    }
}

struct PortfolioHistoryResult {
    var points: [PHPoint] = []
    var transferCost: [String: Double] = [:]
    /// Cours en euros par ligne (ISIN), pour la courbe de la fiche produit
    var prices: [String: [(d: Date, v: Double)]] = [:]
}

enum PortfolioHistory {
    static func dayKey(_ d: Date) -> String { Fmt.isoDay.string(from: d) }

    static func daily(_ symbol: String, from: Date) async -> (pts: [(Date, Double)], cur: String?)? {
        let enc = symbol.addingPercentEncoding(withAllowedCharacters: .urlPathAllowed) ?? symbol
        let p1 = Int(from.timeIntervalSince1970) - 7 * 86400
        let p2 = Int(Date().timeIntervalSince1970) + 86400
        guard let url = URL(string: "https://query1.finance.yahoo.com/v8/finance/chart/\(enc)?period1=\(p1)&period2=\(p2)&interval=1d") else { return nil }
        var req = URLRequest(url: url)
        req.setValue("Mozilla/5.0", forHTTPHeaderField: "User-Agent")
        req.timeoutInterval = 25
        guard let res = try? await URLSession.shared.data(for: req), let j = JSON.decode(res.0) else { return nil }
        let r = j["chart"]["result"][0]
        let ts = r["timestamp"].arr.compactMap { $0.dbl }
        let closes = r["indicators"]["quote"][0]["close"].arr
        var pts: [(Date, Double)] = []
        for (k, t) in ts.enumerated() where k < closes.count {
            if let c = closes[k].dbl { pts.append((Date(timeIntervalSince1970: t), c)) }
        }
        return pts.isEmpty ? nil : (pts, r["meta"]["currency"].str)
    }

    /// unit : valeur actuelle d'une part en euros (lignes sans historique : fonds non trouvés, obligations).
    static func build(tx: [Tx], core: Core, extra: [String: String], unit: [String: Double]) async -> PortfolioHistoryResult {
        let trades = tx.filter { $0.cat == "TRADING" || $0.cat == "DELIVERY" }.sorted { $0.t < $1.t }
        guard let firstDay = trades.first.flatMap({ Fmt.parse($0.d) }) else { return PortfolioHistoryResult() }
        // Symbole de chaque ligne (les obligations n'en ont pas)
        var sym: [String: String] = [:]
        for r in trades where sym[r.isin] == nil && core.bonds[r.isin] == nil && r.cls != "BOND" {
            if let s = core.instruments[r.isin]?.ticker ?? extra[r.isin] { sym[r.isin] = s }
        }
        // Cours quotidiens
        var raw: [String: (pts: [(Date, Double)], cur: String?)] = [:]
        await withTaskGroup(of: (String, (pts: [(Date, Double)], cur: String?)?).self) { g in
            for (isin, s) in sym { g.addTask { (isin, await daily(s, from: firstDay)) } }
            for await (isin, r) in g { if let r = r { raw[isin] = r } }
        }
        // Change : EUR → devise, cours du jour
        var fxs: [String: [String: Double]] = [:]
        let curs = Set(raw.values.compactMap { $0.cur }).subtracting(["EUR"])
        await withTaskGroup(of: (String, [String: Double]).self) { g in
            for c in curs {
                g.addTask {
                    var m: [String: Double] = [:]
                    if let r = await daily("EUR\(c == "GBp" ? "GBP" : c)=X", from: firstDay) {
                        for (d, v) in r.pts { m[dayKey(d)] = c == "GBp" ? v * 100 : v }
                    }
                    return (c, m)
                }
            }
            for await (c, m) in g { fxs[c] = m }
        }
        // Cours en euros par jour
        var eur: [String: [String: Double]] = [:]
        var out = PortfolioHistoryResult()
        for (isin, r) in raw {
            let cur = r.cur ?? "EUR"
            var m: [String: Double] = [:]
            var lastFx: Double?
            var series: [(d: Date, v: Double)] = []
            for (d, v) in r.pts {
                let k = dayKey(d)
                var e: Double? = v
                if cur != "EUR" {
                    if let f = fxs[cur]?[k] { lastFx = f }
                    e = lastFx.map { v / $0 } ?? (cur == "USD" ? v / core.eurusd : nil)
                }
                if let e = e {
                    m[k] = e
                    series.append((d: d, v: e))
                }
            }
            eur[isin] = m
            out.prices[isin] = series
        }
        // Journée par journée
        var q: [String: Double] = [:]
        var cost: [String: Double] = [:]
        var lastPx: [String: Double] = [:]
        var pending: [String] = []
        var cash = 0.0
        var cashCost = 0.0  // transferts sans prix : prix de revient = premier cours connu
        var k = 0
        var day = Calendar.current.startOfDay(for: firstDay)
        let end = Date()
        let today = dayKey(end)
        func isBond(_ isin: String) -> Bool { core.bonds[isin] != nil || (isin.hasPrefix("XS") && eur[isin] == nil && sym[isin] == nil) }
        while day <= end {
            let key = dayKey(day)
            for (isin, m) in eur { if let v = m[key] { lastPx[isin] = v } }
            while k < trades.count && trades[k].d <= key {
                let r = trades[k]
                if r.type == "SELL" {
                    let held = q[r.isin] ?? 0
                    let avg = held > 0 ? (cost[r.isin] ?? 0) / held : 0
                    cost[r.isin, default: 0] -= avg * (-r.q)
                    q[r.isin] = held + r.q
                    // Le produit de la vente reste compté (en liquidités) jusqu'à son réinvestissement :
                    // sans cela la courbe plonge entre une vente et le rachat suivant.
                    cash += r.amt + r.fee
                    cashCost += avg * (-r.q)
                } else {
                    if r.type == "BUY" && cash > 0 {
                        let use = min(cash, -r.amt)
                        cashCost -= cashCost * use / cash
                        cash -= use
                    }
                    q[r.isin, default: 0] += r.q
                    if r.type == "FREE_RECEIPT" && r.amt == 0 {
                        pending.append(r.isin)
                    } else {
                        cost[r.isin, default: 0] += -r.amt
                    }
                }
                if r.px > 0 && lastPx[r.isin] == nil && core.bonds[r.isin] == nil && r.cls != "BOND" { lastPx[r.isin] = r.px }
                k += 1
            }
            pending = pending.filter { isin in
                guard let p = lastPx[isin] ?? (eur[isin] == nil ? unit[isin] : nil) else { return true }
                let c = (q[isin] ?? 0) * p
                cost[isin, default: 0] += c
                out.transferCost[isin, default: 0] += c
                return false
            }
            var v = max(0, cash)
            var inv = max(0, cashCost)
            var parts: [String: Double] = [:]
            var partsInv: [String: Double] = [:]
            for (isin, qq) in q where qq > 1e-9 {
                let c = cost[isin] ?? 0
                var lv: Double
                if let p = lastPx[isin] {
                    lv = qq * p
                } else if let u = unit[isin], !isBond(isin) || key == today {
                    lv = qq * u
                } else {
                    lv = c
                }
                inv += c
                v += lv
                parts[isin] = lv
                partsInv[isin] = c
            }
            if inv > 0 || v > 0 { out.points.append(PHPoint(d: day, v: v, inv: inv, parts: parts, partsInv: partsInv)) }
            guard let next = Calendar.current.date(byAdding: .day, value: 1, to: day) else { break }
            day = next
        }
        return out
    }
}

/// Rendement actuariel d'une obligation à coupon semestriel (prix en % du nominal).
enum BondMath {
    static func ytm(price: Double, coupon: Double, maturity: Date, from: Date = Date()) -> Double? {
        let years = maturity.timeIntervalSince(from) / (365.25 * 86400)
        guard years > 0, price > 0 else { return nil }
        let n = max(1, Int((years * 2).rounded()))
        func f(_ y: Double) -> Double {
            var s = 0.0
            for k in 1...n { s += coupon / 2 / pow(1 + y / 2, Double(k)) }
            return s + 100 / pow(1 + y / 2, Double(n)) - price
        }
        var lo = -0.05, hi = 0.5
        for _ in 0..<80 {
            let m = (lo + hi) / 2
            if f(m) > 0 { lo = m } else { hi = m }
        }
        return (lo + hi) / 2 * 100
    }

    /// Prochaine date de coupon (semestriel, calé sur le jour et le mois de l'échéance).
    static func nextCoupon(maturity: Date, from: Date = Date()) -> Date? {
        var d = maturity
        while let prev = Calendar.current.date(byAdding: .month, value: -6, to: d), prev > from { d = prev }
        return d > from ? d : nil
    }
}
