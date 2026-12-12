import SwiftUI

/// Composition d'un ETF : lignes et poids (docs/etf/<valeur>.json, écrit par scripts/fetch_holdings.py).
/// Une ligne suivie par la plateforme ouvre sa fiche.
struct CompositionCard: View {
    @EnvironmentObject var store: Store
    var tk: String

    @State private var comp: JSON?
    @State private var showAll = false

    struct Line {
        var name: String
        var w: Double
        var tk: String?
    }

    var lines: [Line] {
        (comp?["rows"].arr ?? []).compactMap { r in
            guard let n = r[0].str, let w = r[1].dbl else { return nil }
            return Line(name: n, w: w, tk: r[2].str)
        }
    }

    var headNote: String {
        var parts: [String] = []
        if let n = comp?["n"].dbl { parts.append(Fmt.num(n, 0) + " lignes") }
        if let d = comp?["asof"].str { parts.append("au " + Fmt.date(d)) }
        return parts.joined(separator: " · ")
    }

    /// Une ligne ouvre une fiche seulement si la plateforme connaît la valeur.
    func linkable(_ t: String?) -> String? {
        guard let t = t else { return nil }
        if store.core.items[t] != nil || store.core.quotes[t] != nil || store.core.fiches[t] != nil { return t }
        return nil
    }

    var body: some View {
        Group {
            if store.core.etf[tk] != nil {
                Card {
                    let ls = lines
                    CardTitle(title: "Composition du panier", note: headNote)
                    if comp == nil {
                        ProgressView().frame(maxWidth: .infinity)
                    } else if ls.isEmpty {
                        Text("Composition indisponible pour ce fonds.").font(.caption).foregroundStyle(Color.sec)
                    } else {
                        let mx = ls.map(\.w).max() ?? 1
                        let shown = showAll ? ls : Array(ls.prefix(10))
                        ForEach(shown.indices, id: \.self) { k in
                            let l = shown[k]
                            if let t = linkable(l.tk) {
                                NavigationLink(value: Route.value(t)) { row(l, mx, link: true) }.buttonStyle(.plain)
                            } else {
                                row(l, mx, link: false)
                            }
                        }
                        if ls.count > 10 {
                            Button(showAll ? "Afficher moins" : "Afficher les \(ls.count) lignes") { showAll.toggle() }
                                .font(.caption.weight(.semibold))
                        }
                        if let o = comp?["other"].dbl, o > 0.05, !showAll || ls.count <= 10 {
                            HStack {
                                Text(ls.count > 10 && !showAll ? "Lignes suivantes" : "Autres lignes").font(.caption).foregroundStyle(Color.sec)
                                Spacer()
                                Text(Fmt.num(ls.count > 10 && !showAll ? (100 - shown.map(\.w).reduce(0, +)) : o, 1) + " %")
                                    .font(.caption.monospacedDigit()).foregroundStyle(Color.sec)
                            }
                        }
                        let sectors: [(String, Double)] = (comp?["sectors"].arr ?? []).compactMap { s in
                            guard let n = s[0].str, let v = s[1].dbl else { return nil }
                            return (n, v)
                        }
                        if !sectors.isEmpty {
                            Divider()
                            Text("Par secteur").font(.caption.weight(.semibold)).foregroundStyle(Color.sec)
                            let smx = sectors.map(\.1).max() ?? 1
                            ForEach(sectors.prefix(8).indices, id: \.self) { k in
                                bar(sectors[k].0, sectors[k].1, smx)
                            }
                        }
                        Text("Source : " + (comp?["src"].str ?? "") + ". Poids en % de l'actif du fonds.")
                            .font(.caption2).foregroundStyle(Color.sec)
                    }
                }
                .task(id: tk) {
                    if let f = store.core.etf[tk] {
                        comp = await Store.fetchJSON("etf/\(f).json")?.json
                    }
                }
            }
        }
    }

    func row(_ l: Line, _ mx: Double, link: Bool) -> some View {
        HStack(spacing: 8) {
            Text(l.name).font(.caption.weight(link ? .semibold : .regular)).foregroundStyle(Color.ink)
                .lineLimit(1).frame(maxWidth: .infinity, alignment: .leading)
            GeometryReader { g in
                RoundedRectangle(cornerRadius: 3).fill(Color.deep).frame(width: g.size.width * CGFloat(l.w / max(mx, 0.0001)))
            }
            .frame(width: 80, height: 8)
            Text(Fmt.num(l.w, 2) + " %").font(.caption.bold().monospacedDigit()).frame(width: 56, alignment: .trailing)
            Image(systemName: "chevron.right").font(.caption2).foregroundStyle(link ? Color.sec : Color.clear)
        }
        .contentShape(Rectangle())
    }

    func bar(_ name: String, _ v: Double, _ mx: Double) -> some View {
        HStack(spacing: 8) {
            Text(name).font(.caption).lineLimit(1).frame(maxWidth: .infinity, alignment: .leading)
            GeometryReader { g in
                RoundedRectangle(cornerRadius: 3).fill(Color.deep2).frame(width: g.size.width * CGFloat(v / max(mx, 0.0001)))
            }
            .frame(width: 80, height: 8)
            Text(Fmt.num(v, 1) + " %").font(.caption.monospacedDigit()).frame(width: 56, alignment: .trailing)
            Image(systemName: "chevron.right").font(.caption2).foregroundStyle(Color.clear)
        }
    }
}
