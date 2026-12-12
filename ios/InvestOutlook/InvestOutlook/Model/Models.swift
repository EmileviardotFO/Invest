import Foundation

// Modèles lus dans les fichiers publics de docs/data/app/ (écrits par scripts/build_app.py).

struct Quote {
    var cur: String?
    var last: Double?
    var date: String?
    var perf: [String: Double]
    var pe: Double?
    var fpe: Double?
    var mc: Double?
    var mcur: String?
    var web: String?
    var hi: Double?
    var lo: Double?

    /// Ordre du tableau : [devise, dernier, date, d1, w1, m1, ytd, y1, y5, PER, PER prévu, cap., devise cap., domaine, haut 52s, bas 52s]
    init(_ a: JSON) {
        cur = a[0].str
        last = a[1].dbl
        date = a[2].str
        var p: [String: Double] = [:]
        for (i, k) in ["d1", "w1", "m1", "ytd", "y1", "y5"].enumerated() {
            if let v = a[3 + i].dbl { p[k] = v }
        }
        perf = p
        pe = a[9].dbl
        fpe = a[10].dbl
        mc = a[11].dbl
        mcur = a[12].str
        web = a[13].str
        hi = a[14].dbl
        lo = a[15].dbl
    }
}

struct Item: Identifiable, Hashable {
    var id: String { tk }
    var tk: String
    var name: String
    var sym: String
    var pays: String = ""
    var sub: String = ""
    var desc: String?
    var domain: String?
    var etf: Bool = false
    var ter: Double?
    var cat: String = ""
}

struct Analysis {
    var d: String
    var by: String
    var verdict: String
    var s: String
    var q: Double?
    var p: Double?
    var v: Double?
    var conf: String?
    var per: Double?
    /// complète | rapide | mise à jour
    var type: String
    /// Cours à la date de l'analyse.
    var cours: Double?
    /// Ce qui a changé depuis l'analyse précédente.
    var chg: String
    /// Notes des piliers à cette date ("02" → 3).
    var pil: [String: Double] = [:]

    init(_ j: JSON) {
        type = j["type"].str ?? ""
        cours = j["cours"].dbl
        chg = j["chg"].str ?? ""
        for (k, v) in j["pil"].obj { if let x = v.dbl { pil[k] = x } }
        d = j["d"].str ?? ""
        by = j["by"].str ?? ""
        verdict = j["verdict"].str ?? ""
        s = j["s"].str ?? ""
        q = j["n"]["q"].dbl
        p = j["n"]["p"].dbl
        v = j["n"]["v"].dbl
        conf = j["n"]["conf"].str
        per = j["n"]["per"].dbl
    }

    var hasNotes: Bool { q != nil || p != nil || v != nil }
}

struct NewsItem: Identifiable, Hashable {
    var id: String { url }
    var ticker: String
    var date: String
    var kind: String
    var title: String
    var source: String
    var url: String
    var tone: String
    var top: Bool
    var topic: String?
    var cat: String = ""
    var lang: String?

    var isMarket: Bool { ticker.hasPrefix("_") }
}

struct Category: Identifiable {
    var id: String
    var name: String
    var updated: String?
    var headline: String?
    var dir: String?
    var points: [(dir: String, text: String)]
    var companies: [Item]
    var etfs: [Item]
}

struct Instrument {
    var ticker: String?
    var name: String
    var kind: String
    var expo: String
    var ccy: String
    var ref: Double?
    var refDate: String?
    var refSrc: String?
    var logo: String? = nil
    var short: String? = nil
}

struct Bond {
    var name: String
    var ccy: String
    var maturity: String
    var refPct: Double?
    var refDate: String?
    var coupon: Double? = nil
    var logo: String? = nil
    var issuer: String? = nil
}

struct Core {
    var updated: String = ""
    var eurusd: Double = 1.08
    var quotes: [String: Quote] = [:]
    var cats: [String: Category] = [:]
    var families: [(name: String, ids: [String])] = []
    var analyses: [String: [Analysis]] = [:]
    var fiches: [String: String] = [:]
    var charts: Set<String> = []
    /// Composition des ETF : symbole -> fichier docs/etf/<f>.json (scripts/fetch_holdings.py)
    var etf: [String: String] = [:]
    var news: [NewsItem] = []
    var newsCats: [(id: String, name: String)] = []
    var logos: Set<String> = []
    var seuil: Double = 8
    var seuils: [String: Double] = [:]
    var watch: [String] = []
    var valo: [String: [String: Double]] = [:]
    /// Seuils des tableaux de veille (data/veille/*.json) : symbole, sous / au-dessus, libellé
    var veille: [(tk: String, below: Double?, above: Double?, label: String)] = []
    var instruments: [String: Instrument] = [:]
    var bonds: [String: Bond] = [:]
    var px: [String: (last: Double, date: String, cur: String)] = [:]
    var items: [String: Item] = [:]
    var queueDone = 0
    var queueTotal = 0

    init() {}

    init(_ j: JSON) {
        updated = j["updated"].str ?? ""
        eurusd = j["eurusd"].dbl ?? 1.08
        for (k, v) in j["v"].obj { quotes[k] = Quote(v) }
        for (id, c) in j["cats"].obj {
            func items(_ a: JSON) -> [Item] {
                a.arr.compactMap { i in
                    guard let tk = i["tk"].str else { return nil }
                    return Item(tk: tk, name: i["name"].str ?? tk, sym: i["sym"].str ?? tk, pays: i["pays"].str ?? "",
                                sub: i["sub"].str ?? "", desc: i["desc"].str, domain: i["domain"].str,
                                etf: i["etf"].boolean, ter: i["ter"].dbl, cat: id)
                }
            }
            let cat = Category(id: id, name: c["name"].str ?? id, updated: c["updated"].str,
                               headline: c["insight"]["headline"].str, dir: c["insight"]["dir"].str,
                               points: c["insight"]["points"].arr.map { (dir: $0["dir"].str ?? "flat", text: $0["text"].str ?? "") },
                               companies: items(c["companies"]), etfs: items(c["etfs"]))
            cats[id] = cat
        }
        families = j["families"].arr.map { f in
            (name: f["name"].str ?? "", ids: f["cats"].arr.compactMap { $0["id"].str })
        }
        for (tk, a) in j["an"].obj { analyses[tk] = Array(a.arr.map(Analysis.init).enumerated()).sorted { $0.element.d != $1.element.d ? $0.element.d > $1.element.d : $0.offset > $1.offset }.map { $0.element } }
        for (tk, f) in j["fiches"].obj { if let s = f["f"].str { fiches[tk] = s } }
        charts = Set(j["charts"].strings)
        for (tk, f) in j["etf"].obj { if let s = f.str { etf[tk] = s } }
        news = j["news"].arr.compactMap { n in
            guard let url = n["url"].str, let title = n["title"].str else { return nil }
            return NewsItem(ticker: n["ticker"].str ?? "", date: n["date"].str ?? "", kind: n["kind"].str ?? "Presse",
                            title: title, source: n["source"].str ?? "", url: url, tone: n["tone"].str ?? "flat",
                            top: n["top"].boolean, topic: n["topic"].str, cat: n["cat"].str ?? "", lang: n["lang"].str)
        }
        newsCats = j["newsCats"].arr.compactMap { c in c["id"].str.map { (id: $0, name: c["name"].str ?? $0) } }
        logos = Set(j["logos"].strings)
        seuil = j["suivi"]["seuil"].dbl ?? 8
        for (k, v) in j["suivi"]["seuils"].obj { if let d = v.dbl { seuils[k] = d } }
        watch = j["suivi"]["tickers"].strings
        veille = j["suivi"]["veille"].arr.compactMap { a in
            a["ticker"].str.map { (tk: $0, below: a["below"].dbl, above: a["above"].dbl, label: a["label"].str ?? $0) }
        }
        for (k, v) in j["suivi"]["valo"].obj {
            var r: [String: Double] = [:]
            for (kk, vv) in v.obj { if let d = vv.dbl { r[kk] = d } }
            valo[k] = r
        }
        for (isin, i) in j["instruments"].obj {
            instruments[isin] = Instrument(ticker: i["ticker"].str, name: i["name"].str ?? isin, kind: i["kind"].str ?? "",
                                           expo: i["expo"].str ?? "", ccy: i["ccy"].str ?? "EUR", ref: i["ref"].dbl,
                                           refDate: i["ref_date"].str, refSrc: i["ref_src"].str, logo: i["logo"].str,
                                    short: i["short"].str)
        }
        for (isin, b) in j["bonds"].obj {
            bonds[isin] = Bond(name: b["name"].str ?? isin, ccy: b["ccy"].str ?? "EUR", maturity: b["maturity"].str ?? "",
                               refPct: b["ref_pct"].dbl, refDate: b["ref_date"].str, coupon: b["coupon"].dbl,
                               logo: b["logo"].str, issuer: b["issuer"].str)
        }
        for (tk, a) in j["px"].obj {
            if let l = a[0].dbl { px[tk] = (last: l, date: a[1].str ?? "", cur: a[2].str ?? "EUR") }
        }
        queueDone = Int(j["queue"]["fait"].dbl ?? 0)
        queueTotal = Int(j["queue"]["total"].dbl ?? 0)
        for c in cats.values {
            for i in c.companies + c.etfs where items[i.tk] == nil { items[i.tk] = i }
        }
    }
}

/// Ligne du fichier entreprises (analyses + radar).
struct FRow: Identifiable, Hashable {
    var id: String { tk }
    var tk: String
    var name: String
    var sect: String
    var pays: String
    var q: Double?
    var p: Double?
    var v: Double?
    var conf: String?
    var verdict: String?
    var d: String?
    var cap: Double?
    var per: Double?
    var rq: Double?
    var rd: Double?
    var piege: Bool
    var why: String?
    var maillon: String?
    var ratios: [String: Double]
    var classes: [String]
    var analysed: Bool

    init(_ j: JSON) {
        tk = j["tk"].str ?? ""
        name = j["name"].str ?? tk
        sect = j["sect"].str ?? ""
        pays = j["pays"].str ?? ""
        q = j["q"].dbl
        p = j["p"].dbl
        v = j["v"].dbl
        conf = j["conf"].str
        verdict = j["verdict"].str
        d = j["d"].str
        cap = j["cap"].dbl
        per = j["per"].dbl
        rq = j["rq"].dbl
        rd = j["rd"].dbl
        piege = j["piege"].boolean
        why = j["why"].str
        maillon = j["maillon"].str
        var r: [String: Double] = [:]
        for (k, x) in j["r"].obj { if let d = x.dbl { r[k] = d } }
        ratios = r
        classes = j["cl"].strings
        analysed = j["src"].str == "analyse"
    }

    /// Note de synthèse sur 100 : moyenne des trois notes d'analyse, sinon qualité et décote du radar.
    var score: Double? {
        let a = [q, p, v].compactMap { $0 }
        if !a.isEmpty { return a.reduce(0, +) / Double(a.count) }
        let b = [rq, rd].compactMap { $0 }
        return b.isEmpty ? nil : b.reduce(0, +) / Double(b.count)
    }
}

struct Sector: Identifiable {
    var id: String
    var name: String
    var family: String
    var n: Int
    var perf: [String: Double]
    var index: [(date: Date, v: Double)]
    var tickers: [String]
}

struct SectorData {
    var sectors: [Sector] = []
    var perf: [String: [String: Double]] = [:]
    var note: String = ""

    init() {}

    init(_ j: JSON) {
        note = j["note"].str ?? ""
        sectors = j["secteurs"].arr.map { s in
            var p: [String: Double] = [:]
            for (k, v) in s["perf"].obj { if let d = v.dbl { p[k] = d } }
            let ix: [(date: Date, v: Double)] = s["idx"].arr.compactMap { r in
                guard let d = Fmt.parse(r[0].str), let v = r[1].dbl else { return nil }
                return (date: d, v: v)
            }
            return Sector(id: s["id"].str ?? "", name: s["name"].str ?? "", family: s["family"].str ?? "",
                          n: Int(s["n"].dbl ?? 0), perf: p, index: ix, tickers: s["tks"].strings)
        }
        for (tk, r) in j["t"].obj {
            var p: [String: Double] = [:]
            for (k, v) in r.obj { if let d = v.dbl { p[k] = d } }
            perf[tk] = p
        }
    }
}

enum Period: String, CaseIterable, Identifiable {
    case m1, m2, m3, m6, y1, y3, y5
    var id: String { rawValue }
    var label: String {
        switch self {
        case .m1: return "1M"
        case .m2: return "2M"
        case .m3: return "3M"
        case .m6: return "6M"
        case .y1: return "1A"
        case .y3: return "3A"
        case .y5: return "5A"
        }
    }
}

enum Route: Hashable {
    case value(String)
    case sector(String)
    case product(String)
}
