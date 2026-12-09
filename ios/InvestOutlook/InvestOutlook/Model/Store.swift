import SwiftUI

/// Données de l'app. Données publiques lues sur GitHub Pages (gardées en cache pour le hors-ligne) ;
/// portefeuille et listes gardés dans le téléphone uniquement.
@MainActor
final class Store: ObservableObject {
    nonisolated static let base = URL(string: "https://emileviardotfo.github.io/Invest/")!

    @Published var core = Core()
    @Published var fichier: [FRow] = []
    @Published var criteres: [String: String] = [:]
    @Published var sectors = SectorData()
    @Published var catalogue: [String: Item] = [:]
    @Published var loaded = false
    @Published var loading = false
    @Published var offline = false

    @Published var tab = 0
    @Published var pathNews = NavigationPath()
    @Published var pathMine = NavigationPath()
    @Published var pathCos = NavigationPath()
    @Published var pathSect = NavigationPath()

    @Published var lists: [FollowList] = FollowList.defaults {
        didSet { saveLists() }
    }
    @Published var portfolio: PortfolioFile? = PortfolioIO.load()
    @Published var live: [String: LiveQuote] = [:]
    @Published var liveAt: Date?

    private var fichierIndex: [String: FRow] = [:]

    init() {
        if let d = UserDefaults.standard.data(forKey: "io-lists"),
           let l = try? JSONDecoder().decode([FollowList].self, from: d) {
            lists = l
        }
    }

    // MARK: Chargement

    func load(force: Bool = false) async {
        if loading { return }
        loading = true
        defer { loading = false }
        async let c = Self.fetchJSON("data/app/core.json", force: force)
        async let f = Self.fetchJSON("data/app/fichier.json", force: force)
        async let s = Self.fetchJSON("data/app/secteurs.json", force: force)
        async let q = Self.fetchJSON("data/app/search.json", force: force)
        let (cj, fj, sj, qj) = await (c, f, s, q)
        offline = cj?.fromCache ?? true
        if let cj = cj { core = Core(cj.json) }
        if let fj = fj {
            fichier = fj.json["rows"].arr.map(FRow.init)
            fichierIndex = Dictionary(fichier.map { ($0.tk, $0) }, uniquingKeysWith: { a, _ in a })
            var cr: [String: String] = [:]
            for (k, v) in fj.json["criteres"].obj { cr[k] = v.str ?? "" }
            criteres = cr
        }
        if let sj = sj { sectors = SectorData(sj.json) }
        if let qj = qj {
            var cat: [String: Item] = [:]
            for r in qj.json["items"].arr {
                guard let tk = r[0].str else { continue }
                cat[tk] = Item(tk: tk, name: r[1].str ?? tk, sym: r[2].str ?? tk, pays: r[3].str ?? "", sub: r[4].str ?? "",
                               etf: r[6].boolean, cat: r[5].str ?? "")
            }
            catalogue = cat
        }
        loaded = true
        await refreshLive()
    }

    struct Fetched: Sendable {
        var json: JSON
        var fromCache: Bool
    }

    /// Réseau d'abord, cache disque en secours. Décodage hors du fil principal.
    nonisolated static func fetchJSON(_ path: String, force: Bool = true) async -> Fetched? {
        let url = base.appendingPathComponent(path)
        let caches = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)[0]
        let file = caches.appendingPathComponent(path.replacingOccurrences(of: "/", with: "_"))
        var req = URLRequest(url: url)
        req.cachePolicy = .reloadIgnoringLocalCacheData
        req.timeoutInterval = 25
        if let res = try? await URLSession.shared.data(for: req),
           (res.1 as? HTTPURLResponse)?.statusCode == 200, let j = JSON.decode(res.0) {
            try? res.0.write(to: file, options: .atomic)
            return Fetched(json: j, fromCache: false)
        }
        if let data = try? Data(contentsOf: file), let j = JSON.decode(data) {
            return Fetched(json: j, fromCache: true)
        }
        return nil
    }

    // MARK: Cours en direct (portefeuille)

    func refreshLive() async {
        var symbols = Set(lines.compactMap { $0.ticker })
        followedSet.forEach { symbols.insert($0) }
        guard !symbols.isEmpty else { return }
        var out: [String: LiveQuote] = live
        await withTaskGroup(of: (String, LiveQuote?).self) { g in
            for s in symbols { g.addTask { (s, await LiveAPI.fetch(s)) } }
            for await (s, q) in g { if let q = q { out[s] = q } }
        }
        live = out
        liveAt = Date()
    }

    var livePortfolio: LivePortfolio {
        LivePortfolio.compute(lines: lines, live: live, eurusd: core.eurusd)
    }

    // MARK: Accès

    func item(_ tk: String) -> Item {
        if let i = core.items[tk] { return i }
        if let i = catalogue[tk] { return i }
        if let r = fichierIndex[tk] { return Item(tk: tk, name: r.name, sym: tk, pays: r.pays, sub: r.maillon ?? "", cat: r.sect) }
        return Item(tk: tk, name: tk, sym: tk)
    }

    func quote(_ tk: String) -> Quote? { core.quotes[tk] }
    func analysis(_ tk: String) -> Analysis? { core.analyses[tk]?.first }
    func row(_ tk: String) -> FRow? { fichierIndex[tk] }
    func sectorName(_ id: String) -> String { core.cats[id]?.name ?? (id == "telecoms-medias" ? "Télécoms et médias" : id.capitalized) }

    /// Variation du jour : cours en direct si disponible, sinon clôture.
    func dayChange(_ tk: String) -> Double? { live[tk]?.change ?? core.quotes[tk]?.perf["d1"] }
    func lastPrice(_ tk: String) -> (Double, String?)? {
        if let l = live[tk] { return (l.price, l.currency) }
        if let q = core.quotes[tk], let p = q.last { return (p, q.cur) }
        return nil
    }

    var lines: [Line] {
        guard let p = portfolio else { return [] }
        return PortfolioIO.lines(p.tx, core: core)
    }

    var heldSet: Set<String> { Set(lines.compactMap { $0.ticker }) }

    // MARK: Portefeuille

    func importPortfolio(from url: URL) throws {
        let ok = url.startAccessingSecurityScopedResource()
        defer { if ok { url.stopAccessingSecurityScopedResource() } }
        let data = try Data(contentsOf: url)
        let text = String(data: data, encoding: .utf8) ?? String(decoding: data, as: UTF8.self)
        let p = try PortfolioIO.importTR(text)
        PortfolioIO.save(p)
        portfolio = p
        Task { await refreshLive() }
    }

    func clearPortfolio() {
        PortfolioIO.save(nil)
        portfolio = nil
    }

    // MARK: Listes

    var followedSet: Set<String> { Set(lists.flatMap { $0.items.map(\.tk) }) }

    func isIn(_ listID: String, _ tk: String) -> Bool {
        lists.first { $0.id == listID }?.items.contains { $0.tk == tk } ?? false
    }

    func toggle(_ listID: String, _ tk: String) {
        guard let k = lists.firstIndex(where: { $0.id == listID }) else { return }
        if let j = lists[k].items.firstIndex(where: { $0.tk == tk }) {
            lists[k].items.remove(at: j)
        } else {
            lists[k].items.append(FollowItem(tk: tk, at: Fmt.isoDay.string(from: Date()), px: lastPrice(tk)?.0))
        }
    }

    func addList(_ name: String) -> String {
        let id = "l\(Int(Date().timeIntervalSince1970))"
        lists.append(FollowList(id: id, name: name, items: []))
        return id
    }

    func removeList(_ id: String) { lists.removeAll { $0.id == id } }

    private func saveLists() {
        if let d = try? JSONEncoder().encode(lists) { UserDefaults.standard.set(d, forKey: "io-lists") }
    }

    // MARK: Liens (notifications ntfy : investoutlook://v/SU.PA, investoutlook://news)

    func handle(_ url: URL) {
        guard url.scheme == "investoutlook" else { return }
        let host = url.host ?? ""
        let rest = url.pathComponents.filter { $0 != "/" }.joined(separator: "/")
        switch host {
        case "v":
            tab = 2
            pathCos = NavigationPath()
            pathCos.append(Route.value(rest))
        case "secteur":
            tab = 3
            pathSect = NavigationPath()
            pathSect.append(Route.sector(rest))
        case "valeurs":
            tab = 1
        default:
            tab = 0
        }
    }

    // MARK: Claude

    func digPrompt(_ tk: String) -> String {
        let it = item(tk)
        var faits = ""
        if let q = quote(tk) {
            faits = "La plateforme affiche : cours \(Fmt.money(q.last, q.cur)) au \(Fmt.date(q.date)), \(Fmt.pct(q.perf["d1"])) sur un jour, \(Fmt.pct(q.perf["m1"])) sur un mois, \(Fmt.pct(q.perf["y1"])) sur un an."
        }
        let a = analysis(tk)
        let date = Fmt.isoDay.string(from: Date())
        var lines = ["\(a != nil ? "Mise à jour" : "Analyse complète") pour ma plateforme Invest Outlook, au \(date). Sujet : \(it.name) (\(tk)\(it.pays.isEmpty ? "" : ", " + it.pays)). \(faits)"]
        if let a = a {
            lines.append("Dernière analyse (\(a.d)) : \(a.s)")
            lines.append("Dis d'abord ce qui a changé depuis, et si le mouvement récent est structurel ou passager.")
        } else {
            lines.append("Vérifie d'abord l'identité exacte de la société (symbole, place, pays).")
        }
        lines.append("Dans le projet « Investissement », suis methode/01-methode-analyse.md et methode/04-referentiel-15-piliers.md, avec la couche sectorielle de methode/secteurs/ si elle existe, et repars de la fiche de la valeur dans fiches/.")
        lines.append("Cherche les informations les plus récentes, chaque chiffre daté et sourcé ; jamais Wikipédia. Calcule toi-même les ratios à partir des comptes publiés. Sépare faits, hypothèses et points à vérifier.")
        lines.append("Termine par le bloc « === FICHE INVEST OUTLOOK === » au format exact de la méthode, terminé par « === FIN === ».")
        return lines.joined(separator: "\n")
    }

    func claudeURL(_ prompt: String) -> URL? {
        let allowed = CharacterSet(charactersIn: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._~")
        let q = prompt.addingPercentEncoding(withAllowedCharacters: allowed) ?? ""
        return URL(string: "https://claude.ai/new?q=\(q)")
    }
}
