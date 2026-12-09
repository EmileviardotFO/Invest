import Foundation

/// Cours en direct pour la performance du portefeuille dans la journée.
/// Source : point d'accès public des graphiques Yahoo Finance (gratuit, sans clé), appelé depuis le téléphone.
/// Cotations européennes souvent différées d'environ 15 minutes ; le cours de clôture du soir reste la référence.
struct LiveQuote: Sendable {
    var price: Double
    var prevClose: Double?
    var currency: String?
    var time: Date
    var points: [(t: Date, v: Double)]

    var change: Double? {
        guard let p = prevClose, p > 0 else { return nil }
        return (price / p - 1) * 100
    }
}

enum LiveAPI {
    static func fetch(_ symbol: String) async -> LiveQuote? {
        let enc = symbol.addingPercentEncoding(withAllowedCharacters: .urlPathAllowed) ?? symbol
        guard let url = URL(string: "https://query1.finance.yahoo.com/v8/finance/chart/\(enc)?range=1d&interval=5m") else { return nil }
        var req = URLRequest(url: url)
        req.setValue("Mozilla/5.0", forHTTPHeaderField: "User-Agent")
        req.timeoutInterval = 15
        req.cachePolicy = .reloadIgnoringLocalCacheData
        guard let res = try? await URLSession.shared.data(for: req), let j = JSON.decode(res.0) else { return nil }
        let r = j["chart"]["result"][0]
        let meta = r["meta"]
        guard let price = meta["regularMarketPrice"].dbl else { return nil }
        let ts = r["timestamp"].arr.compactMap { $0.dbl }
        let closes = r["indicators"]["quote"][0]["close"].arr
        var pts: [(t: Date, v: Double)] = []
        for (k, t) in ts.enumerated() {
            if let c = closes.count > k ? closes[k].dbl : nil { pts.append((t: Date(timeIntervalSince1970: t), v: c)) }
        }
        let time = meta["regularMarketTime"].dbl.map { Date(timeIntervalSince1970: $0) } ?? Date()
        return LiveQuote(price: price, prevClose: meta["chartPreviousClose"].dbl ?? meta["previousClose"].dbl,
                         currency: meta["currency"].str, time: time, points: pts)
    }
}

/// Valeur du portefeuille dans la journée, par tranches de 5 minutes (cours manquants : dernier connu).
struct LivePortfolio {
    var value: Double = 0
    var prevValue: Double = 0
    var covered: Double = 0
    var lastTime: Date?
    var curve: [(t: Date, v: Double)] = []

    var change: Double { value - prevValue }
    var changePct: Double? { prevValue > 0 ? change / prevValue * 100 : nil }

    static func compute(lines: [Line], live: [String: LiveQuote], eurusd: Double) -> LivePortfolio {
        var out = LivePortfolio()
        func eur(_ v: Double, _ cur: String?) -> Double? {
            let c = cur ?? "EUR"
            if c == "EUR" { return v }
            if c == "USD" { return v / eurusd }
            return nil
        }
        var buckets = Set<TimeInterval>()
        var series: [(q: Double, cur: String?, pts: [(TimeInterval, Double)], prev: Double, fixed: Double?)] = []
        for l in lines {
            if let tk = l.ticker, let lq = live[tk], let px = eur(lq.price, lq.currency) {
                let v = l.q * px
                let prev = lq.prevClose.flatMap { eur($0, lq.currency) }.map { l.q * $0 } ?? v
                out.value += v
                out.prevValue += prev
                out.covered += v
                if out.lastTime == nil || lq.time > out.lastTime! { out.lastTime = lq.time }
                let pts = lq.points.map { (floor($0.t.timeIntervalSince1970 / 300) * 300, $0.v) }
                pts.forEach { buckets.insert($0.0) }
                series.append((q: l.q, cur: lq.currency, pts: pts, prev: prev, fixed: nil))
            } else {
                out.value += l.value
                out.prevValue += l.value
                series.append((q: l.q, cur: nil, pts: [], prev: l.value, fixed: l.value))
            }
        }
        let times = buckets.sorted()
        if times.count >= 2 {
            out.curve = times.map { t in
                var total = 0.0
                for s in series {
                    if let f = s.fixed { total += f; continue }
                    if let last = s.pts.last(where: { $0.0 <= t }), let px = eur(last.1, s.cur) {
                        total += s.q * px
                    } else {
                        total += s.prev
                    }
                }
                return (t: Date(timeIntervalSince1970: t), v: total)
            }
        }
        return out
    }
}
