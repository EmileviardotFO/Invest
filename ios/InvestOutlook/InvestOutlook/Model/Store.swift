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
        didSet {
            saveLists()
            if !applyingRemote {
                listsUpdated = ISO.now()
                schedulePush()
            }
        }
    }
    @Published var syncStatus = ""
    private var applyingRemote = false
    private var listsSha: String?
    private var pushTask: Task<Void, Never>?

    var listsUpdated: String {
        get { UserDefaults.standard.string(forKey: "io-lists-updated") ?? "" }
        set { UserDefaults.standard.set(newValue, forKey: "io-lists-updated") }
    }

    var syncToken: String? { Keychain.get("io-sync-token") }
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
        await syncLists()
        await syncTransactions()
        await refreshLive()
        await buildHistory()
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
        await resolveISINs()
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

    /// Cours en direct d'une valeur ouverte qui n'est ni détenue ni suivie (sociétés du fichier sans cours du soir).
    func ensureLive(_ tk: String) async {
        guard live[tk] == nil else { return }
        if let q = await LiveAPI.fetch(tk) { live[tk] = q }
    }

    /// Symboles Yahoo trouvés par ISIN pour les fonds sans cotation connue (fonds Amundi du PEA).
    @Published var isinTickers: [String: String] = YahooSearch.cache.filter { !$0.value.isEmpty }

    func resolveISINs() async {
        guard let p = portfolio else { return }
        let missing = PortfolioIO.positions(p.tx).filter { pos in
            core.instruments[pos.isin]?.ticker == nil && core.bonds[pos.isin] == nil && pos.cls != "BOND" && isinTickers[pos.isin] == nil
        }
        for pos in missing {
            if let s = await YahooSearch.symbol(isin: pos.isin) { isinTickers[pos.isin] = s }
        }
    }

    // MARK: Historique du portefeuille

    @Published var history = PortfolioHistoryResult()
    @Published var historyLoading = false
    private var historyAt: Date?

    /// Recalcule la valeur jour par jour depuis la première opération (au plus toutes les 30 minutes, sauf force).
    func buildHistory(force: Bool = false) async {
        guard let p = portfolio, !historyLoading else { return }
        if !force, let t = historyAt, Date().timeIntervalSince(t) < 1800 { return }
        historyLoading = true
        let base = PortfolioIO.lines(p.tx, core: core, extra: isinTickers)
        var unit: [String: Double] = [:]
        for l in base where l.q > 0 { unit[l.isin] = liveValue(l) / l.q }
        let res = await PortfolioHistory.build(tx: p.tx, core: core, extra: isinTickers, unit: unit)
        history = res
        historyAt = Date()
        historyLoading = false
    }

    /// Valeur en euros d'une ligne au cours en direct (sinon cours du soir ou estimation).
    func liveValue(_ l: Line) -> Double {
        guard let tk = l.ticker, let lq = live[tk] else { return l.value }
        switch lq.currency ?? "" {
        case "EUR": return l.q * lq.price
        case "USD": return l.q * lq.price / core.eurusd
        default: return l.value
        }
    }

    /// Variation du jour d'une ligne, en euros.
    func dayChangeEUR(_ l: Line) -> Double? {
        guard let tk = l.ticker, let ch = live[tk]?.change else { return nil }
        let v = liveValue(l)
        return v - v / (1 + ch / 100)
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
        return PortfolioIO.lines(p.tx, core: core, extra: isinTickers, transferCost: history.transferCost)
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
        Task { await refreshLive(); await buildHistory(force: true) }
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

    // MARK: Synchronisation des listes avec le site (dépôt privé invest-prive, fichier listes.json)

    func setToken(_ t: String) {
        Keychain.set("io-sync-token", t.trimmingCharacters(in: .whitespacesAndNewlines))
        Task { await syncLists() }
    }

    private func applyRemote(_ l: [FollowList], updated: String) {
        applyingRemote = true
        lists = l
        applyingRemote = false
        listsUpdated = updated
    }

    static func merge(_ a: [FollowList], _ b: [FollowList]) -> [FollowList] {
        var out = a
        for l in b {
            if let k = out.firstIndex(where: { $0.id == l.id || $0.name == l.name }) {
                for i in l.items where !out[k].items.contains(where: { $0.tk == i.tk }) { out[k].items.append(i) }
            } else {
                out.append(l)
            }
        }
        return out
    }

    func syncLists() async {
        guard let t = syncToken, !t.isEmpty else { syncStatus = "Pas de jeton : listes gardées dans le téléphone seulement"; return }
        do {
            let r = try await GitHubSync.get("listes.json", token: t)
            listsSha = r?.sha
            let doc = r.flatMap { try? JSONDecoder().decode(ListsDoc.self, from: $0.data) }
            let local = listsUpdated
            if let doc = doc, local.isEmpty {
                applyRemote(Self.merge(lists, doc.lists), updated: ISO.now())
                try await pushLists(t)
                syncStatus = "Listes fusionnées avec le site"
            } else if let doc = doc, doc.updated > local {
                applyRemote(doc.lists, updated: doc.updated)
                syncStatus = "Listes reçues du site"
            } else if doc == nil || (doc?.updated ?? "") < local {
                try await pushLists(t)
                syncStatus = "Listes envoyées"
            } else {
                syncStatus = "Listes à jour"
            }
        } catch {
            syncStatus = "Synchronisation impossible : \(error.localizedDescription)"
        }
    }

    /// Transactions de placement tenues dans le dépôt privé (transactions-placements.csv, même format que l'export
    /// Trade Republic, complété chaque jour par le relevé des mails). Remplace l'import manuel dès qu'il existe.
    func syncTransactions() async {
        guard let t = syncToken, !t.isEmpty else { return }
        guard let r = try? await GitHubSync.get("transactions-placements.csv", token: t),
              let text = String(data: r.data, encoding: .utf8),
              let p = try? PortfolioIO.importTR(text) else { return }
        // Une ligne complétée après coup (prix de revient d'un transfert repris d'un relevé officiel) ne change ni le
        // nombre de lignes ni la dernière date : on compare aussi la somme des montants et des quantités.
        func sig(_ f: PortfolioFile?) -> Double { (f?.tx ?? []).reduce(0) { $0 + $1.amt + $1.q } }
        if p.tx.count != portfolio?.tx.count || p.meta.to != portfolio?.meta.to || abs(sig(p) - sig(portfolio)) > 0.001 {
            PortfolioIO.save(p)
            portfolio = p
            await buildHistory(force: true)
        }
    }

    private func pushLists(_ t: String) async throws {
        if listsUpdated.isEmpty { listsUpdated = ISO.now() }
        let enc = JSONEncoder()
        enc.outputFormatting = [.prettyPrinted, .sortedKeys]
        let data = try enc.encode(ListsDoc(updated: listsUpdated, lists: lists))
        do {
            listsSha = try await GitHubSync.put("listes.json", data: data, sha: listsSha, token: t, message: "Listes (app)")
        } catch {
            listsSha = try await GitHubSync.get("listes.json", token: t)?.sha
            listsSha = try await GitHubSync.put("listes.json", data: data, sha: listsSha, token: t, message: "Listes (app)")
        }
    }

    private func schedulePush() {
        pushTask?.cancel()
        pushTask = Task {
            try? await Task.sleep(nanoseconds: 1_200_000_000)
            if Task.isCancelled { return }
            guard let t = syncToken, !t.isEmpty else { return }
            do {
                try await pushLists(t)
                syncStatus = "Listes envoyées"
            } catch {
                syncStatus = "Envoi impossible : \(error.localizedDescription)"
            }
        }
    }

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
        if let r = row(tk) {
            lines.append(contentsOf: classContext(r))
        }
        lines.append("Dans le projet « Investissement », suis methode/01-methode-analyse.md et methode/04-referentiel-15-piliers.md, avec la couche sectorielle de methode/secteurs/ si elle existe, et repars de la fiche de la valeur dans fiches/.")
        lines.append("Cherche les informations les plus récentes, chaque chiffre daté et sourcé ; jamais Wikipédia. Calcule toi-même les ratios à partir des comptes publiés. Sépare faits, hypothèses et points à vérifier.")
        lines.append("Termine par le bloc « === FICHE INVEST OUTLOOK === » au format exact de la méthode, terminé par « === FIN === ».")
        return lines.joined(separator: "\n")
    }

    /// Partie de la demande propre à la classe du fichier entreprises (pépite, émergente, leader, piège) et au secteur.
    func classContext(_ r: FRow) -> [String] {
        var out: [String] = []
        let sect = sectorName(r.sect)
        var shown: [String] = []
        if let s = r.score { shown.append("note globale \(Fmt.num(s, 0))/100") }
        if r.rq != nil || r.rd != nil { shown.append("radar : qualité \(Fmt.num(r.rq, 0))/100 et décote \(Fmt.num(r.rd, 0))/100 dans son maillon (\(r.maillon ?? "?"))") }
        let lab = ["pe": "PER", "ev_ebit": "VE/EBIT", "fcf_y": "rendement du cash-flow libre %", "mop": "marge opérationnelle %",
                   "roic": "ROIC %", "g3": "croissance du CA sur 3 ans %/an", "nd_ebitda": "dette nette/EBITDA", "pe_med10": "PER médian 10 ans"]
        let rat = lab.keys.sorted().compactMap { k in r.ratios[k].map { "\(lab[k]!) \(Fmt.num($0, 1))" } }
        if !rat.isEmpty { shown.append("nos ratios calculés sur les comptes SEC : " + rat.joined(separator: ", ")) }
        if let w = r.why { shown.append("motif du radar : \(w)") }
        if !shown.isEmpty { out.append("Le fichier entreprises affiche : " + shown.joined(separator: " ; ") + ".") }
        for c in r.classes {
            switch c {
            case "pepite":
                out.append("La plateforme la classe PÉPITE (critère provisoire : \(criteres["pepite"] ?? "")). Explique pourquoi elle sort comme une pépite : ce qui la rend de qualité, pourquoi le marché la paie peu, ce que le marché ne voit pas ou voit trop bien. Teste sérieusement l'hypothèse du piège de valeur (activité en déclin, bénéfices exceptionnels, dette, gouvernance). Conclus : vraie pépite, à surveiller, ou fausse piste.")
            case "emergent":
                out.append("La plateforme la classe ÉMERGENTE (critère provisoire : \(criteres["emergent"] ?? "")). Explique d'où vient la croissance (marché, parts de marché, prix, acquisitions), si elle est durable et rentable, la taille du marché adressable, le chemin vers les marges des leaders, et ce que le cours suppose déjà.")
            case "leader":
                out.append("La plateforme la classe LEADER de son secteur (\(criteres["leader"] ?? "")). Mesure son avance (parts de marché, coûts, marque, technologie, réseau), ce qui pourrait l'éroder, et si le prix payé laisse un rendement correct.")
            case "piege":
                out.append("Le radar la signale comme PIÈGE possible (\(criteres["piege"] ?? "")). Vérifie si les marges sont au plus haut du cycle ou si les bénéfices chutent, et ce que ça implique pour les deux prochaines années.")
            default:
                break
            }
        }
        out.append("Situe-la dans son secteur (\(sect)\(r.maillon.map { ", maillon \($0)" } ?? "")) : principaux concurrents cotés, taille relative, croissance, marges et valorisation comparées à la médiane du maillon, place dans la chaîne de valeur. Décris la stratégie de la direction (priorités, allocation du capital, acquisitions, retour à l'actionnaire, dividende) et ce qu'elle a tenu ou non de ses objectifs passés.")
        return out
    }

    /// Projet claude.ai « Investissement » : « Creuser » copie la demande puis ouvre ce projet.
    let claudeProjectURL = URL(string: "https://claude.ai/project/019fc842-d146-700b-8765-a4cfd46309fd")!

    func claudeURL(_ prompt: String) -> URL? {
        let allowed = CharacterSet(charactersIn: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._~")
        let q = prompt.addingPercentEncoding(withAllowedCharacters: allowed) ?? ""
        return URL(string: "https://claude.ai/new?q=\(q)")
    }
}
