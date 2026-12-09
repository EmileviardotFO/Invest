import Foundation

/// Historique de cours lu directement chez Yahoo depuis le téléphone (gratuit, sans clé), pour les valeurs
/// qui n'ont pas de fichier de graphique dans le dépôt (sociétés du fichier, fonds du PEA, etc.).
enum YahooHistory {
    static func get(_ symbol: String, range: String, interval: String) async -> (pts: [(Date, Double)], cur: String?, divs: [(Date, Double)])? {
        let enc = symbol.addingPercentEncoding(withAllowedCharacters: .urlPathAllowed) ?? symbol
        let ev = interval == "1mo" ? "&events=div" : ""
        guard let url = URL(string: "https://query1.finance.yahoo.com/v8/finance/chart/\(enc)?range=\(range)&interval=\(interval)\(ev)") else { return nil }
        var req = URLRequest(url: url)
        req.setValue("Mozilla/5.0", forHTTPHeaderField: "User-Agent")
        req.timeoutInterval = 20
        guard let res = try? await URLSession.shared.data(for: req), let j = JSON.decode(res.0) else { return nil }
        let r = j["chart"]["result"][0]
        let ts = r["timestamp"].arr.compactMap { $0.dbl }
        let closes = r["indicators"]["quote"][0]["close"].arr
        var pts: [(Date, Double)] = []
        for (k, t) in ts.enumerated() {
            if k < closes.count, let c = closes[k].dbl { pts.append((Date(timeIntervalSince1970: t), c)) }
        }
        var divs: [(Date, Double)] = []
        if case .object(let o) = r["events"]["dividends"] {
            for v in o.values {
                if let t = v["date"].dbl, let a = v["amount"].dbl { divs.append((Date(timeIntervalSince1970: t), a)) }
            }
        }
        guard !pts.isEmpty else { return nil }
        return (pts, r["meta"]["currency"].str, divs.sorted { $0.0 < $1.0 })
    }

    /// Même forme que les fichiers docs/charts/<valeur>.json : d / c (quotidien), mx (mensuel depuis la cotation), dv (dividendes).
    static func chartJSON(_ symbol: String) async -> JSON? {
        async let daily = get(symbol, range: "5y", interval: "1d")
        async let monthly = get(symbol, range: "max", interval: "1mo")
        let (d, m) = await (daily, monthly)
        guard let d = d else { return nil }
        let day = Fmt.isoDay
        let ym = DateFormatter()
        ym.dateFormat = "yyyy-MM"
        ym.locale = Locale(identifier: "en_US_POSIX")
        var o: [String: JSON] = [
            "d": .array(d.pts.map { .string(day.string(from: $0.0)) }),
            "c": .array(d.pts.map { .number($0.1) }),
            "cur": d.cur.map { .string($0) } ?? .null,
            "src": .string("yahoo"),
        ]
        if let m = m {
            o["mx"] = .array(m.pts.map { .array([.string(ym.string(from: $0.0)), .number($0.1)]) })
            var byMonth: [String: Double] = [:]
            for (t, a) in m.divs { byMonth[ym.string(from: t), default: 0] += a }
            o["dv"] = .array(byMonth.keys.sorted().map { .array([.string($0), .number(byMonth[$0]!)]) })
        }
        return .object(o)
    }
}

/// Symbole Yahoo d'un ISIN (fonds Amundi du PEA, etc.), trouvé par la recherche Yahoo et gardé dans le téléphone.
enum YahooSearch {
    static let key = "io-isin-map"

    static var cache: [String: String] {
        get { (UserDefaults.standard.dictionary(forKey: key) as? [String: String]) ?? [:] }
        set { UserDefaults.standard.set(newValue, forKey: key) }
    }

    static func symbol(isin: String) async -> String? {
        if let s = cache[isin] { return s.isEmpty ? nil : s }
        guard let url = URL(string: "https://query2.finance.yahoo.com/v1/finance/search?q=\(isin)&quotesCount=5&newsCount=0") else { return nil }
        var req = URLRequest(url: url)
        req.setValue("Mozilla/5.0", forHTTPHeaderField: "User-Agent")
        req.timeoutInterval = 15
        guard let res = try? await URLSession.shared.data(for: req), let j = JSON.decode(res.0) else { return nil }
        let quotes = j["quotes"].arr
        // Préférence : cotation en euros à Paris, sinon la première
        let pick = quotes.first { ($0["symbol"].str ?? "").hasSuffix(".PA") } ?? quotes.first { ($0["symbol"].str ?? "").hasPrefix("0P") } ?? quotes.first
        let s = pick?["symbol"].str ?? ""
        var c = cache
        c[isin] = s
        cache = c
        return s.isEmpty ? nil : s
    }
}
