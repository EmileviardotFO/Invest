import SwiftUI

/// Onglet News : ce qui bouge chez mes valeurs, la une (toutes catégories), puis le fil par jour ou par catégorie.
struct NewsView: View {
    @EnvironmentObject var store: Store
    @State private var filter = "tout"
    @State private var kind = "Tout"
    @State private var byCategory = false

    private let kinds = ["Tout", "Résultats", "Analystes", "Acquisition", "Dividende"]

    var mine: Set<String> {
        store.followedSet.union(store.heldSet).union(store.core.watch)
    }

    var catName: [String: String] {
        Dictionary(store.core.newsCats.map { ($0.id, $0.name) }, uniquingKeysWith: { a, _ in a })
    }

    var alerts: [(tk: String, text: String)] {
        var out: [(tk: String, text: String)] = []
        for tk in mine.sorted() {
            let thr = store.core.seuils[tk] ?? store.core.seuil
            if let ch = store.dayChange(tk), abs(ch) >= thr {
                out.append((tk: tk, text: "\(Fmt.pct(ch)) aujourd'hui, au-delà de ton seuil de \(Fmt.num(thr, 0)) %"))
            }
        }
        for (tk, r) in store.core.valo.sorted(by: { $0.key < $1.key }) {
            guard let q = store.quote(tk) else { continue }
            if let m = r["fpe_max"], let f = q.fpe, f <= m { out.append((tk: tk, text: "PER prévu \(Fmt.num(f, 1)) sous ton seuil de \(Fmt.num(m, 0))")) }
            if let m = r["pe_max"], let f = q.pe, f <= m { out.append((tk: tk, text: "PER \(Fmt.num(f, 1)) sous ton seuil de \(Fmt.num(m, 0))")) }
        }
        for v in store.core.veille {
            guard let last = store.quote(v.tk)?.last else { continue }
            if let b = v.below, last < b { out.append((tk: v.tk, text: v.label)) }
            if let a = v.above, last > a { out.append((tk: v.tk, text: v.label)) }
        }
        return out
    }

    var filtered: [NewsItem] {
        let m = mine
        return store.core.news.filter { n in
            let okCat: Bool
            switch filter {
            case "tout": okCat = true
            case "mine": okCat = m.contains(n.ticker)
            default: okCat = n.cat == filter
            }
            return okCat && (kind == "Tout" || n.kind == kind)
        }
    }

    /// À la une : titres marqués « top » des deux derniers jours, une catégorie après l'autre pour varier les sujets.
    var headlines: [NewsItem] {
        let days = Set(Array(Set(store.core.news.map(\.date))).sorted(by: >).prefix(2))
        let m = mine
        let tops = store.core.news.filter { $0.top && days.contains($0.date) }
        let sorted = tops.sorted { a, b in
            let ka = m.contains(a.ticker), kb = m.contains(b.ticker)
            return ka != kb ? ka : a.date > b.date
        }
        var groups: [String: [NewsItem]] = [:]
        var order: [String] = []
        for n in sorted {
            let k = m.contains(n.ticker) ? "_mine" : n.cat
            if groups[k] == nil { order.append(k) }
            groups[k, default: []].append(n)
        }
        var out: [NewsItem] = []
        var round = 0
        while out.count < 8 {
            var added = false
            for k in order {
                if let g = groups[k], round < g.count, out.count < 8 {
                    out.append(g[round])
                    added = true
                }
            }
            if !added { break }
            round += 1
        }
        return out
    }

    struct Bucket {
        var key: String
        var title: String
        var items: [NewsItem]
    }

    var byDay: [Bucket] {
        let g = Dictionary(grouping: filtered, by: \.date)
        return g.keys.sorted(by: >).prefix(10).map { Bucket(key: $0, title: Fmt.date($0), items: g[$0] ?? []) }
    }

    var byCat: [Bucket] {
        let g = Dictionary(grouping: filtered, by: \.cat)
        let names = catName
        return g.keys.sorted { (g[$0]?.count ?? 0) > (g[$1]?.count ?? 0) }.map { k in
            Bucket(key: k, title: k.isEmpty ? "Autres" : (names[k] ?? store.sectorName(k)), items: Array((g[k] ?? []).prefix(12)))
        }
    }

    var body: some View {
        NavigationStack(path: $store.pathNews) {
            ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    Eyebrow(text: Date().formatted(.dateTime.weekday(.wide).day().month(.wide).locale(Locale(identifier: "fr_FR"))))
                    if store.offline && store.loaded {
                        Text("Hors ligne : dernières données enregistrées.").font(.caption).foregroundStyle(Color.down)
                    }
                    if !alerts.isEmpty {
                        Card(tint: .tintCal) {
                            CardTitle(title: "À regarder", note: "seuils de veille")
                            ForEach(Array(alerts.enumerated()), id: \.offset) { _, a in
                                NavigationLink(value: Route.value(a.tk)) { ValueRow(a.tk, sub: a.text, dot: .down) }.buttonStyle(.plain)
                            }
                        }
                    }
                    let heads = headlines
                    if !heads.isEmpty {
                        Card(tint: .tintCo) {
                            CardTitle(title: "À la une", note: Fmt.date(heads.first?.date))
                            ForEach(heads) { n in NewsRow(n: n, big: true, label: catName[n.cat]) }
                        }
                    }
                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack(spacing: 6) {
                            Button { filter = "tout" } label: { Chip(text: "Tout", on: filter == "tout") }.buttonStyle(.plain)
                            Button { filter = "mine" } label: { Chip(text: "Mes valeurs", on: filter == "mine") }.buttonStyle(.plain)
                            ForEach(store.core.newsCats.indices, id: \.self) { k in
                                let c = store.core.newsCats[k]
                                Button { filter = c.id } label: { Chip(text: c.name, on: filter == c.id) }.buttonStyle(.plain)
                            }
                        }
                    }
                    HStack {
                        Picker("Classement", selection: $byCategory) {
                            Text("Par jour").tag(false)
                            Text("Par catégorie").tag(true)
                        }
                        .pickerStyle(.segmented)
                        .frame(maxWidth: 240)
                        Spacer()
                        Menu {
                            Picker("Type", selection: $kind) { ForEach(kinds, id: \.self) { Text($0).tag($0) } }
                        } label: { Label(kind == "Tout" ? "Type" : kind, systemImage: "line.3.horizontal.decrease.circle") }
                    }
                    let groups = byCategory ? byCat : byDay
                    if groups.isEmpty {
                        Card { Text("Aucune nouvelle pour ce filtre.").font(.subheadline).foregroundStyle(Color.sec) }
                    }
                    ForEach(groups.indices, id: \.self) { k in
                        let d = groups[k]
                        Card(tint: .tintNews) {
                            CardTitle(title: d.title, note: "\(d.items.count) titre\(d.items.count > 1 ? "s" : "")")
                            ForEach(d.items) { n in NewsRow(n: n, big: false, label: byCategory ? nil : catName[n.cat]) }
                        }
                    }
                    Text("Presse mondiale (Google Actualités, éditions anglaise et française), collectée chaque soir de bourse ; une notification récapitule les titres à la une. Pas un conseil en investissement.")
                        .font(.caption).foregroundStyle(Color.sec).frame(maxWidth: .infinity)
                }
                .padding(.horizontal, 14).padding(.bottom, 20)
            }
            .refreshable { await store.load(force: true) }
            .sandBackground()
            .navigationTitle("News")
            .navigationDestination(for: Route.self) { r in RouteView(route: r) }
            .overlay { if !store.loaded { ProgressView("Chargement…") } }
        }
    }
}

struct NewsRow: View {
    @EnvironmentObject var store: Store
    var n: NewsItem
    var big: Bool
    var label: String? = nil

    var subject: String {
        if n.isMarket { return label ?? "Marché" }
        return store.item(n.ticker).name
    }

    var meta: String {
        var parts: [String] = [subject]
        if !n.isMarket, let l = label { parts.append(l) }
        if n.kind != "Presse" { parts.append(n.kind) }
        parts.append(n.source)
        return parts.filter { !$0.isEmpty }.joined(separator: " · ")
    }

    var body: some View {
        if let url = URL(string: n.url) {
            Link(destination: url) {
                HStack(alignment: .top, spacing: 10) {
                    RoundedRectangle(cornerRadius: 2)
                        .fill(n.tone == "up" ? Color.up : (n.tone == "down" ? Color.down : Color.flat))
                        .frame(width: 8, height: 8).padding(.top, 6)
                    VStack(alignment: .leading, spacing: 3) {
                        Text(n.title).font(.system(size: big ? 15 : 14, weight: big ? .semibold : .regular))
                            .foregroundStyle(Color.ink).multilineTextAlignment(.leading)
                            .fixedSize(horizontal: false, vertical: true)
                        Text(meta).font(.caption).foregroundStyle(Color.sec).lineLimit(1)
                    }
                    Spacer(minLength: 0)
                }
                .padding(.vertical, 4)
            }
        }
    }
}
