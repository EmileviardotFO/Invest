import Foundation

/// Portefeuille : export CSV des transactions Trade Republic, lu et gardé UNIQUEMENT dans le téléphone
/// (fichier dans le dossier Application Support de l'app). Rien n'est envoyé nulle part.
/// On ne garde que l'investissement : achats, ventes, transferts de titres, coupons, dividendes, bonus.
struct Tx: Codable {
    var d: String
    var t: String
    var acct: String
    var cat: String
    var type: String
    var cls: String
    var name: String
    var isin: String
    var q: Double
    var px: Double
    var amt: Double
    var fee: Double
    var tax: Double
}

struct PortfolioMeta: Codable {
    var imported: String
    var from: String
    var to: String
    var kept: Int
    var total: Int
}

struct PortfolioFile: Codable {
    var tx: [Tx]
    var meta: PortfolioMeta
}

struct Position: Identifiable {
    var id: String { isin }
    var isin: String
    var name: String
    var cls: String
    var acct: String
    var q: Double
    var cost: Double
    var transfer: Bool
    var first: String = ""
}

/// Ligne valorisée, prête à afficher.
struct Line: Identifiable {
    var id: String { isin }
    var isin: String
    var label: String
    var kind: String
    var expo: String
    var acct: String
    var ticker: String?
    var q: Double
    var value: Double
    var cost: Double?
    var src: String
    var estimated: Bool
    var logoKey: String = ""
    var transfer: Bool = false
    var costFromTransfer: Bool = false
    var income: Double = 0
    var first: String = ""
    var bondPct: Double? = nil
    var short: String? = nil

    /// ETF et fonds : vignette noire harmonisée avec un libellé court (« S&P 500 »), pas de logo d'émetteur.
    var isFund: Bool { kind == "ETF" || kind == "Fonds" }
    var fundLabel: String {
        if let s = short, !s.isEmpty { return s }
        let n = label.uppercased()
        for (k, v) in [("S&P 500", "S&P 500"), ("NASDAQ", "NASDAQ"), ("SEMICONDUCTOR", "SEMI"), ("WORLD", "MONDE"), ("MONDE", "MONDE"),
                       ("EUROPE", "EUROPE"), ("FRANCE", "FRANCE"), ("EMERGING", "ÉMERGENTS"), ("BIG DATA", "IA"), ("DIVIDEND", "DIV")] where n.contains(k) {
            return v
        }
        return String(label.split(separator: " ").prefix(2).joined(separator: " ")).uppercased()
    }

    var pl: Double? { cost.map { value - $0 } }
    var plPct: Double? {
        guard let c = cost, c > 0 else { return nil }
        return (value - c) / c * 100
    }
    var isPEA: Bool { acct.uppercased() == "PEA" }
    var isBond: Bool { kind == "Obligation" }
    /// Poche d'affichage
    var pocket: String {
        if isPEA { return "pea" }
        switch kind {
        case "Obligation": return "oblig"
        case "Crypto": return "crypto"
        case "Action": return "actions"
        default: return "etf"
        }
    }
}

enum PortfolioError: LocalizedError {
    case notTR
    var errorDescription: String? {
        "Ce fichier ne ressemble pas à l'export des transactions Trade Republic (colonnes symbol et category attendues)."
    }
}

enum PortfolioIO {
    static var fileURL: URL {
        let dir = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir.appendingPathComponent("portefeuille.json")
    }

    static func load() -> PortfolioFile? {
        guard let d = try? Data(contentsOf: fileURL) else { return nil }
        return try? JSONDecoder().decode(PortfolioFile.self, from: d)
    }

    static func save(_ p: PortfolioFile?) {
        if let p = p, let d = try? JSONEncoder().encode(p) {
            try? d.write(to: fileURL, options: [.atomic, .completeFileProtection])
        } else {
            try? FileManager.default.removeItem(at: fileURL)
        }
    }

    /// Lecture CSV avec guillemets (même logique que la page Portefeuille du site).
    static func parseCSV(_ text: String) -> [[String: String]] {
        var rows: [[String]] = []
        var row: [String] = []
        var field = ""
        var quoted = false
        let chars = Array(text)
        var i = 0
        while i < chars.count {
            let c = chars[i]
            if quoted {
                if c == "\"" {
                    if i + 1 < chars.count && chars[i + 1] == "\"" {
                        field.append("\"")
                        i += 1
                    } else {
                        quoted = false
                    }
                } else {
                    field.append(c)
                }
            } else if c == "\"" {
                quoted = true
            } else if c == "," {
                row.append(field)
                field = ""
            } else if c == "\n" || c == "\r\n" {
                row.append(field)
                rows.append(row)
                row = []
                field = ""
            } else if c != "\r" {
                field.append(c)
            }
            i += 1
        }
        if !field.isEmpty || !row.isEmpty {
            row.append(field)
            rows.append(row)
        }
        guard !rows.isEmpty else { return [] }
        let head = rows.removeFirst().map { $0.trimmingCharacters(in: .whitespaces) }
        return rows.filter { $0.count == head.count }.map { r in
            var o: [String: String] = [:]
            for (k, h) in head.enumerated() { o[h] = r[k] }
            return o
        }
    }

    static func importTR(_ text: String) throws -> PortfolioFile {
        let all = parseCSV(text)
        guard let first = all.first, first["symbol"] != nil, first["category"] != nil else { throw PortfolioError.notTR }
        func n(_ s: String?) -> Double { Double((s ?? "").replacingOccurrences(of: ",", with: ".")) ?? 0 }
        let keep: ([String: String]) -> Bool = { r in
            ["TRADING", "DELIVERY"].contains(r["category"] ?? "") ||
                ["INTEREST_PAYMENT", "DIVIDEND", "BENEFITS_SAVEBACK"].contains(r["type"] ?? "")
        }
        var tx = all.filter(keep).map { r in
            Tx(d: r["date"] ?? "", t: r["datetime"] ?? r["date"] ?? "", acct: r["account_type"] ?? "", cat: r["category"] ?? "",
               type: r["type"] ?? "", cls: r["asset_class"] ?? "", name: r["name"] ?? "", isin: r["symbol"] ?? "",
               q: n(r["shares"]), px: n(r["price"]), amt: n(r["amount"]), fee: n(r["fee"]), tax: n(r["tax"]))
        }
        tx.sort { $0.t < $1.t }
        let dates = all.compactMap { $0["date"] }.filter { !$0.isEmpty }.sorted()
        let meta = PortfolioMeta(imported: Fmt.isoDay.string(from: Date()), from: dates.first ?? "", to: dates.last ?? "",
                                 kept: tx.count, total: all.count)
        return PortfolioFile(tx: tx, meta: meta)
    }

    /// Positions au prix de revient moyen pondéré.
    static func positions(_ tx: [Tx]) -> [Position] {
        var P: [String: Position] = [:]
        var order: [String] = []
        for r in tx where r.cat == "TRADING" || r.cat == "DELIVERY" {
            if P[r.isin] == nil {
                P[r.isin] = Position(isin: r.isin, name: r.name, cls: r.cls, acct: r.acct, q: 0, cost: 0, transfer: false, first: r.d)
                order.append(r.isin)
            }
            var p = P[r.isin]!
            if r.type == "SELL" {
                let avg = p.q > 0 ? p.cost / p.q : 0
                let sold = -r.q
                p.cost -= avg * sold
                p.q -= sold
            } else {
                if p.q <= 1e-9 { p.first = r.d }
                p.q += r.q
                p.cost += -r.amt
                if r.type == "FREE_RECEIPT" { p.transfer = true }
            }
            p.acct = r.acct
            P[r.isin] = p
        }
        return order.compactMap { P[$0] }.filter { $0.q > 1e-9 }
    }

    /// Revenus nets reçus par ligne (coupons, dividendes), impôt retenu déduit.
    static func income(_ tx: [Tx]) -> [String: Double] {
        var out: [String: Double] = [:]
        for r in tx where r.type == "INTEREST_PAYMENT" || r.type == "DIVIDEND" {
            out[r.isin, default: 0] += r.amt + r.tax
        }
        return out
    }

    /// Valorisation : cours du soir (pipeline), sinon cours de référence daté, sinon prix payé.
    /// transferCost : prix de revient des lignes transférées sans prix (cours au jour du transfert, calculé par l'historique).
    static func lines(_ tx: [Tx], core: Core, extra: [String: String] = [:], transferCost: [String: Double] = [:]) -> [Line] {
        let fx = core.eurusd
        let inc = income(tx)
        func toEUR(_ v: Double, _ cur: String?) -> Double? {
            let c = cur ?? "EUR"
            if c == "EUR" { return v }
            if c == "USD" { return v / fx }
            return nil
        }
        return positions(tx).map { p in
            let I = core.instruments[p.isin]
            let B = core.bonds[p.isin]
            let ticker = I?.ticker ?? extra[p.isin]
            var value = p.cost
            var src = "au prix payé"
            var est = true
            var pct: Double?
            if B != nil || p.cls == "BOND" {
                let ccy = B?.ccy ?? (p.isin.hasPrefix("US") ? "USD" : "EUR")
                if let rp = B?.refPct {
                    value = p.q * rp / 100 / (ccy == "USD" ? fx : 1)
                    pct = rp
                    src = "estimation \(Fmt.num(rp, 1)) % · \(B?.refDate ?? "")"
                }
            } else if let tk = ticker, let s = core.px[tk], let v = toEUR(s.last, s.cur) {
                value = p.q * v
                src = "cours du \(Fmt.date(s.date))"
                est = false
            } else if let tk = ticker, let qv = core.quotes[tk], let l = qv.last, let v = toEUR(l, qv.cur) {
                value = p.q * v
                src = "cours du \(Fmt.date(qv.date))"
                est = false
            } else if let ref = I?.ref {
                value = p.q * ref
                src = "référence \(Fmt.date(I?.refDate))"
            }
            let kind: String = {
                if B != nil || p.cls == "BOND" { return "Obligation" }
                if let k = I?.kind, !k.isEmpty { return k }
                switch p.cls {
                case "STOCK": return "Action"
                case "FUND": return "ETF"
                case "MUTUAL_FUND": return "Fonds"
                case "CRYPTO": return "Crypto"
                default: return p.cls.capitalized
                }
            }()
            var cost: Double? = (p.transfer && p.cost <= 0) ? nil : p.cost
            var fromTransfer = false
            if cost == nil, let tc = transferCost[p.isin] {
                cost = tc
                fromTransfer = true
            }
            return Line(isin: p.isin, label: I?.name ?? B?.name ?? p.name, kind: kind, expo: I?.expo ?? "", acct: p.acct,
                        ticker: ticker, q: p.q, value: value, cost: cost, src: src, estimated: est,
                        logoKey: B?.logo ?? I?.logo ?? I?.ticker ?? p.isin, transfer: p.transfer, costFromTransfer: fromTransfer,
                        income: inc[p.isin] ?? 0, first: p.first, bondPct: pct, short: I?.short)
        }.sorted { $0.value > $1.value }
    }
}

/// Listes de suivi (Long terme, Court terme, Dividendes…), gardées dans le téléphone.
struct FollowItem: Codable, Hashable {
    var tk: String
    var at: String
    var px: Double?
}

struct FollowList: Codable, Identifiable, Hashable {
    var id: String
    var name: String
    var items: [FollowItem]

    static let defaults = [FollowList(id: "lt", name: "Long terme", items: []),
                           FollowList(id: "ct", name: "Court terme", items: []),
                           FollowList(id: "div", name: "Dividendes", items: [])]
}
