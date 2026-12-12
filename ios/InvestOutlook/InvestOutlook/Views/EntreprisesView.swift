import SwiftUI

/// Onglet Entreprises : fichier des sociétés classées par secteur, avec leurs notes, filtres et tri.
struct EntreprisesView: View {
    @EnvironmentObject var store: Store
    @State private var q = ""
    @State private var cls = "tous"
    @State private var sect = "tous"
    @State private var sort = "score"
    @State private var showCriteria = false

    private let classes: [(String, String)] = [("tous", "Toutes"), ("analyse", "Analysées"), ("leader", "Leaders"),
                                               ("emergent", "Émergentes"), ("pepite", "Pépites"), ("piege", "Pièges")]
    private let sorts: [(String, String)] = [("score", "Note globale"), ("q", "Qualité"), ("v", "Valorisation"),
                                             ("p", "Potentiel"), ("cap", "Capitalisation"), ("name", "Nom")]

    var rows: [FRow] {
        store.fichier.filter { r in
            (sect == "tous" || r.sect == sect) &&
                (cls == "tous" || (cls == "analyse" ? r.analysed : r.classes.contains(cls)))
        }
    }

    func key(_ r: FRow) -> Double {
        switch sort {
        case "q": return r.q ?? r.rq ?? -1
        case "v": return r.v ?? r.rd ?? -1
        case "p": return r.p ?? -1
        case "cap": return r.cap ?? -1
        default: return r.score ?? -1
        }
    }

    var sections: [(id: String, rows: [FRow])] {
        let g = Dictionary(grouping: rows, by: \.sect)
        return g.keys.sorted { store.sectorName($0) < store.sectorName($1) }.map { k in
            let L = g[k] ?? []
            let s = sort == "name" ? L.sorted { $0.name < $1.name } : L.sorted { key($0) > key($1) }
            return (id: k, rows: s)
        }
    }

    var sectorIDs: [String] {
        Array(Set(store.fichier.map(\.sect))).filter { !$0.isEmpty }.sorted { store.sectorName($0) < store.sectorName($1) }
    }

    var body: some View {
        NavigationStack(path: $store.pathCos) {
            Group {
            if !q.isEmpty {
                ScrollView {
                    SearchResults(items: SearchIndex.search(q, store: store, limit: 60), query: q) { it in
                        NavigationLink(value: Route.value(it.tk)) {
                            ValueRow(it.tk, sub: [it.sym, store.sectorName(it.cat), it.pays].filter { !$0.isEmpty }.joined(separator: " · "))
                        }
                        .buttonStyle(.plain)
                    }
                    .padding(.horizontal, 18)
                }
            } else {
            List {
                Group {
                    Section {
                        ScrollView(.horizontal, showsIndicators: false) {
                            HStack(spacing: 6) {
                                ForEach(classes.indices, id: \.self) { k in
                                    Button { cls = classes[k].0 } label: { Chip(text: classes[k].1, on: cls == classes[k].0) }.buttonStyle(.plain)
                                }
                            }
                        }
                        .listRowBackground(Color.clear)
                        .listRowInsets(EdgeInsets(top: 4, leading: 0, bottom: 4, trailing: 0))
                        if cls != "tous" && cls != "analyse", let c = store.criteres[cls] {
                            Text("Critère provisoire : \(c) À définir ensemble.").font(.caption).foregroundStyle(Color.sec)
                                .listRowBackground(Color.clear)
                        }
                    }
                    let secs = sections
                    ForEach(secs.indices, id: \.self) { k in
                        let s = secs[k]
                        Section {
                            ForEach(s.rows.prefix(sect == "tous" ? 25 : 400)) { r in
                                NavigationLink(value: Route.value(r.tk)) { FRowView(r: r) }
                            }
                            if sect == "tous" && s.rows.count > 25 {
                                Button("Voir les \(s.rows.count) sociétés") { sect = s.id }.font(.subheadline)
                            }
                        } header: {
                            HStack {
                                Text(store.sectorName(s.id))
                                Spacer()
                                Text("\(s.rows.count)")
                            }
                        }
                    }
                    Section {
                        Text("\(store.fichier.count) sociétés : \(store.fichier.filter(\.analysed).count) analysées selon la méthode (notes qualité · potentiel · valorisation sur 100), les autres notées par le radar à partir des comptes déposés à la SEC (qualité · décote dans leur maillon). Une passe rapide ne se compare pas à une analyse complète.")
                            .font(.caption).foregroundStyle(Color.sec)
                    }
                }
            }
            .listStyle(.insetGrouped)
            .scrollContentBackground(.hidden)
            }
            }
            .sandBackground()
            .searchable(text: $q, prompt: "Société, symbole, secteur, pays…")
            .navigationTitle("Entreprises")
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Menu {
                        Picker("Secteur", selection: $sect) {
                            Text("Tous les secteurs").tag("tous")
                            ForEach(sectorIDs, id: \.self) { s in Text(store.sectorName(s)).tag(s) }
                        }
                    } label: { Label(sect == "tous" ? "Secteurs" : store.sectorName(sect), systemImage: "line.3.horizontal.decrease.circle") }
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Menu {
                        Picker("Trier par", selection: $sort) {
                            ForEach(sorts.indices, id: \.self) { k in Text(sorts[k].1).tag(sorts[k].0) }
                        }
                    } label: { Label("Trier", systemImage: "arrow.up.arrow.down") }
                }
            }
            .navigationDestination(for: Route.self) { r in RouteView(route: r) }
            .refreshable { await store.load(force: true) }
        }
    }
}

struct FRowView: View {
    @EnvironmentObject var store: Store
    var r: FRow

    var tags: String {
        let names = ["leader": "Leader", "pepite": "Pépite", "emergent": "Émergente", "piege": "Piège"]
        return r.classes.compactMap { names[$0] }.joined(separator: " · ")
    }

    var body: some View {
        HStack(spacing: 10) {
            Logo(item: store.item(r.tk), domain: store.quote(r.tk)?.web, size: 32)
            VStack(alignment: .leading, spacing: 2) {
                Text(r.name).font(.system(size: 15, weight: .semibold)).lineLimit(1)
                Text([Fmt.cap(r.cap), r.analysed ? (r.verdict ?? "") : (r.maillon ?? ""), tags].filter { !$0.isEmpty }.joined(separator: " · "))
                    .font(.caption).foregroundStyle(r.piege ? Color.down : Color.sec).lineLimit(1)
            }
            Spacer(minLength: 4)
            if r.analysed {
                Notes3(q: r.q, p: r.p, v: r.v)
            } else {
                HStack(spacing: 3) { NotePill(value: r.rq); NotePill(value: r.rd) }
            }
        }
    }
}
