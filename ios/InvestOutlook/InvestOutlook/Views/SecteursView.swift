import SwiftUI
import Charts

/// Onglet Secteurs : évolution des grands secteurs sur une période choisie, puis détail par secteur.
struct SecteursView: View {
    @EnvironmentObject var store: Store
    @AppStorage("io-sect-period") private var periodRaw = Period.m3.rawValue

    var period: Period { Period(rawValue: periodRaw) ?? .m3 }

    var ranked: [(s: Sector, v: Double)] {
        store.sectors.sectors.compactMap { s in s.perf[period.rawValue].map { (s: s, v: $0) } }.sorted { $0.v > $1.v }
    }

    var body: some View {
        NavigationStack(path: $store.pathSect) {
            ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    PeriodPicker(periodRaw: $periodRaw)
                    Card {
                        CardTitle(title: "Évolution sur \(period.label)", note: "médiane des sociétés")
                        if ranked.isEmpty {
                            Text("Pas de données pour cette période.").font(.subheadline).foregroundStyle(Color.sec)
                        } else {
                            let mx = ranked.map { abs($0.v) }.max() ?? 1
                            ForEach(ranked.indices, id: \.self) { k in
                                let r = ranked[k]
                                NavigationLink(value: Route.sector(r.s.id)) {
                                    VStack(alignment: .leading, spacing: 4) {
                                        HStack {
                                            Text(r.s.name).font(.system(size: 14, weight: .semibold)).foregroundStyle(Color.ink).lineLimit(1)
                                            Spacer()
                                            let held = r.s.tickers.filter { store.heldSet.contains($0) }.count
                                            if held > 0 { Text("\(held) détenue\(held > 1 ? "s" : "")").font(.caption2.bold()).foregroundStyle(Color.deep) }
                                        }
                                        SignedBar(label: "", value: r.v, maxAbs: mx, text: Fmt.pct(r.v), labelWidth: 0)
                                    }
                                    .padding(.vertical, 3)
                                }
                                .buttonStyle(.plain)
                            }
                        }
                    }
                    Text(store.sectors.note).font(.caption).foregroundStyle(Color.sec)
                }
                .padding(.horizontal, 14).padding(.bottom, 20)
            }
            .sandBackground()
            .navigationTitle("Secteurs")
            .navigationDestination(for: Route.self) { r in RouteView(route: r) }
            .refreshable { await store.load(force: true) }
        }
    }
}

struct PeriodPicker: View {
    @Binding var periodRaw: String
    var body: some View {
        Picker("Période", selection: $periodRaw) {
            ForEach(Period.allCases) { p in Text(p.label).tag(p.rawValue) }
        }
        .pickerStyle(.segmented)
    }
}

struct SectorDetailView: View {
    @EnvironmentObject var store: Store
    var id: String
    @AppStorage("io-sect-period") private var periodRaw = Period.m3.rawValue
    @State private var selected: Date?

    var body: some View {
        let period = Period(rawValue: periodRaw) ?? .m3
        if let s = store.sectors.sectors.first(where: { $0.id == id }) {
            let rows: [(tk: String, v: Double?)] = s.tickers.map { (tk: $0, v: store.sectors.perf[$0]?[period.rawValue]) }
                .sorted { ($0.v ?? -999) > ($1.v ?? -999) }
            let mx = rows.compactMap { r in r.v.map { abs($0) } }.max() ?? 1
            let held = store.heldSet
            let followed = store.followedSet
            ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    PeriodPicker(periodRaw: $periodRaw)
                    Card(tint: .tintCo) {
                        Eyebrow(text: s.family)
                        HStack(alignment: .firstTextBaseline) {
                            Text(Fmt.pct(s.perf[period.rawValue])).font(.system(size: 30, weight: .heavy)).foregroundStyle(Fmt.color(s.perf[period.rawValue]))
                            Text("sur \(period.label), médiane de \(s.n) sociétés").font(.subheadline).foregroundStyle(Color.sec)
                        }
                        HStack(spacing: 6) {
                            ForEach(Period.allCases) { p in
                                VStack(spacing: 2) {
                                    Text(p.label).font(.caption2).foregroundStyle(Color.sec)
                                    Text(Fmt.pct(s.perf[p.rawValue], 0)).font(.caption.bold()).foregroundStyle(Fmt.color(s.perf[p.rawValue]))
                                }
                                .frame(maxWidth: .infinity)
                            }
                        }
                        if let c = store.core.cats[id], let h = c.headline {
                            Text(h).font(.system(size: 15, weight: .bold)).padding(.top, 4)
                            Bullets(items: c.points.map(\.text))
                        }
                    }
                    if s.index.count > 2 {
                        let point = selected.flatMap { d in s.index.min { abs($0.date.timeIntervalSince(d)) < abs($1.date.timeIntervalSince(d)) } }
                        Card {
                            CardTitle(title: "Indice du secteur sur 3 ans", note: point.map { "\(Fmt.date(Fmt.isoDay.string(from: $0.date))) · \(Fmt.num($0.v, 1))" } ?? "base 100")
                            Chart {
                                ForEach(Array(s.index.enumerated()), id: \.offset) { _, p in
                                    LineMark(x: .value("Date", p.date), y: .value("Indice", p.v)).foregroundStyle(Color.deep)
                                }
                                RuleMark(y: .value("Base", 100)).foregroundStyle(Color.rule).lineStyle(StrokeStyle(lineWidth: 1, dash: [4, 4]))
                                if let p = point { RuleMark(x: .value("Date", p.date)).foregroundStyle(Color.ink.opacity(0.4)) }
                            }
                            .chartYScale(domain: .automatic(includesZero: false))
                            .chartXSelection(value: $selected)
                            .frame(height: 180)
                            Text("Moyenne équipondérée des cours hebdomadaires, sociétés cotées sur toute la période.").font(.caption2).foregroundStyle(Color.sec)
                        }
                    }
                    Card {
                        CardTitle(title: "Sociétés du secteur", note: period.label)
                        ForEach(rows.indices, id: \.self) { k in
                            let r = rows[k]
                            NavigationLink(value: Route.value(r.tk)) {
                                VStack(alignment: .leading, spacing: 3) {
                                    HStack(spacing: 6) {
                                        Text(store.item(r.tk).name).font(.system(size: 14, weight: .semibold)).foregroundStyle(Color.ink).lineLimit(1)
                                        if held.contains(r.tk) { Text("détenue").font(.caption2.bold()).padding(.horizontal, 6).padding(.vertical, 2).background(Capsule().fill(Color.deep)).foregroundStyle(.white) }
                                        if followed.contains(r.tk) { Image(systemName: "star.fill").font(.caption2).foregroundStyle(Color.deep) }
                                        Spacer()
                                        if let a = store.analysis(r.tk) { Notes3(q: a.q, p: a.p, v: a.v).scaleEffect(0.85) }
                                    }
                                    SignedBar(label: "", value: r.v, maxAbs: mx, text: Fmt.pct(r.v), labelWidth: 0)
                                }
                                .padding(.vertical, 3)
                            }
                            .buttonStyle(.plain)
                        }
                    }
                }
                .padding(.horizontal, 14).padding(.bottom, 20)
            }
            .sandBackground()
            .navigationTitle(s.name)
            .navigationBarTitleDisplayMode(.inline)
        } else {
            Text("Secteur introuvable.").foregroundStyle(Color.sec)
        }
    }
}

/// Destination commune des liens de navigation.
struct RouteView: View {
    var route: Route
    var body: some View {
        switch route {
        case .value(let tk): ValeurView(tk: tk)
        case .sector(let id): SectorDetailView(id: id)
        case .product(let isin): ProduitView(isin: isin)
        }
    }
}
