import SwiftUI

/// Onglet News : ce qui bouge chez mes valeurs, les nouvelles à la une, puis le fil du jour.
struct NewsView: View {
    @EnvironmentObject var store: Store
    @State private var filter = "Tout"

    private let filters = ["Tout", "Mes valeurs", "Marché", "Résultats", "Analystes", "Acquisition"]

    var mine: Set<String> {
        store.followedSet.union(store.heldSet).union(store.core.watch)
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
        return out
    }

    var filtered: [NewsItem] {
        let m = mine
        return store.core.news.filter { n in
            switch filter {
            case "Mes valeurs": return m.contains(n.ticker)
            case "Marché": return n.isMarket
            case "Tout": return true
            default: return n.kind == filter
            }
        }
    }

    var headlines: [NewsItem] {
        let days = Array(Set(store.core.news.map(\.date))).sorted(by: >).prefix(2)
        let m = mine
        return store.core.news
            .filter { $0.top && days.contains($0.date) }
            .sorted { a, b in
                let ka = m.contains(a.ticker), kb = m.contains(b.ticker)
                return ka != kb ? ka : a.date > b.date
            }
            .prefix(6).map { $0 }
    }

    var byDay: [(day: String, items: [NewsItem])] {
        let g = Dictionary(grouping: filtered, by: \.date)
        return g.keys.sorted(by: >).prefix(10).map { (day: $0, items: g[$0] ?? []) }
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
                    if !headlines.isEmpty {
                        Card(tint: .tintCo) {
                            CardTitle(title: "À la une", note: Fmt.date(headlines.first?.date))
                            ForEach(headlines) { n in NewsRow(n: n, big: true) }
                        }
                    }
                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack(spacing: 6) {
                            ForEach(filters, id: \.self) { f in
                                Button { filter = f } label: { Chip(text: f, on: filter == f) }.buttonStyle(.plain)
                            }
                        }
                    }
                    if byDay.isEmpty {
                        Card { Text("Aucune nouvelle pour ce filtre.").font(.subheadline).foregroundStyle(Color.sec) }
                    }
                    let days = byDay
                    ForEach(days.indices, id: \.self) { k in
                        let d = days[k]
                        Card(tint: .tintNews) {
                            CardTitle(title: Fmt.date(d.day), note: "\(d.items.count) titre\(d.items.count > 1 ? "s" : "")")
                            ForEach(d.items) { n in NewsRow(n: n, big: false) }
                        }
                    }
                    Text("Nouvelles collectées chaque soir de bourse (Google Actualités) ; une notification ntfy récapitule les titres à la une. Pas un conseil en investissement.")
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

    var subject: String {
        if n.isMarket { return n.topic ?? "Marché" }
        return store.item(n.ticker).name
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
                        Text("\(subject) · \(n.kind) · \(n.source)").font(.caption).foregroundStyle(Color.sec).lineLimit(1)
                    }
                    Spacer(minLength: 0)
                }
                .padding(.vertical, 4)
            }
        }
    }
}
