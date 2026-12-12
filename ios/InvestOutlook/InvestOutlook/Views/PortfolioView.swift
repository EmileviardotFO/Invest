import SwiftUI
import Charts
import UniformTypeIdentifiers

/// Portefeuille, mise en page reprise de Trade Republic (décision du 2026-12-12) aux couleurs de la charte :
/// nom du compte, valeur et variation de la période, périodes en texte (1J 1S 1M 6M YTD 1A Max), courbe seule avec la
/// ligne pointillée du point de départ, petites tuiles, puis sections « Investissements », « Fonds communs de placement »,
/// « Crypto » et « Obligations » (toujours en bas). Chaque ligne : logo, nom, valeur ; à droite le gain de la période.
/// Filtre discret en haut à droite (Tout ou une ou plusieurs catégories détenues).
struct PortfolioView: View {
    @EnvironmentObject var store: Store
    @State private var importing = false
    @State private var error: String?
    @State private var confirmWipe = false
    @State private var sel: Set<String> = []
    @State private var span = "Max"

    static let cats: [(id: String, label: String)] = [
        ("etf", "ETF"), ("actions", "Actions"), ("pea", "PEA"), ("crypto", "Crypto"), ("oblig", "Obligations"),
    ]

    /// Date de début d'une période (nil : depuis le départ).
    static func start(_ span: String, from end: Date = Date()) -> Date? {
        let cal = Calendar.current
        switch span {
        case "1J": return cal.startOfDay(for: end)
        case "1S": return cal.date(byAdding: .day, value: -7, to: end)
        case "1M": return cal.date(byAdding: .month, value: -1, to: end)
        case "6M": return cal.date(byAdding: .month, value: -6, to: end)
        case "YTD": return cal.date(from: cal.dateComponents([.year], from: end))
        case "1A": return cal.date(byAdding: .year, value: -1, to: end)
        default: return nil
        }
    }

    /// Gain d'une ligne sur la période : variation de valeur moins les achats et ventes de la période.
    func gain(_ l: Line) -> Double? {
        let v = store.liveValue(l)
        switch span {
        case "1J": return store.dayChangeEUR(l)
        case "Max": return l.cost.map { v - $0 }
        default:
            guard let s = Self.start(span) else { return nil }
            let pts = store.history.points
            guard let p0 = pts.first(where: { $0.d >= s }) ?? pts.last else { return l.cost.map { v - $0 } }
            let inv = l.cost ?? (pts.last?.partsInv[l.isin] ?? 0)
            return (v - (p0.parts[l.isin] ?? 0)) - (inv - (p0.partsInv[l.isin] ?? 0))
        }
    }

    var body: some View {
        let lines = store.lines
        let held = Set(lines.map(\.pocket))
        let cats = Self.cats.filter { held.contains($0.id) }
        let shown = lines.filter { sel.isEmpty || sel.contains($0.pocket) }
        let byValue: ([Line]) -> [Line] = { list in list.sorted { a, b in store.liveValue(a) > store.liveValue(b) } }
        let pea = byValue(shown.filter(\.isPEA))
        let crypto = byValue(shown.filter { $0.pocket == "crypto" && !$0.isPEA })
        let bonds = byValue(shown.filter { $0.isBond && !$0.isPEA })
        let invest = byValue(shown.filter { !$0.isBond && !$0.isPEA && $0.pocket != "crypto" })
        let title = sel.isEmpty ? "Portefeuille" : cats.filter { sel.contains($0.id) }.map(\.label).joined(separator: " · ")
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                if store.portfolio == nil {
                    importCard
                } else {
                    HStack(alignment: .firstTextBaseline) {
                        Text(title).font(.subheadline.weight(.semibold)).foregroundStyle(Color.sec)
                        Spacer()
                        filterMenu(cats)
                    }
                    PortfolioHeader(lines: shown, only: sel.isEmpty ? nil : Set(shown.map(\.isin)), span: $span)
                    tiles(shown)
                    section("Actions et ETF", invest)
                    section("PEA", pea)
                    section("Crypto", crypto)
                    section("Obligations", bonds)
                    footer(lines)
                }
            }
            .padding(.horizontal, 18).padding(.bottom, 24)
            .animation(.easeInOut(duration: 0.25), value: sel)
        }
        .refreshable {
            await store.syncTransactions()
            await store.refreshLive()
            await store.buildHistory(force: true)
        }
        .task {
            // Cours en direct toutes les minutes tant que l'écran est ouvert
            while !Task.isCancelled {
                await store.refreshLive()
                await store.buildHistory()
                try? await Task.sleep(nanoseconds: 60_000_000_000)
            }
        }
        .fileImporter(isPresented: $importing, allowedContentTypes: [.commaSeparatedText, .plainText, .text, .data]) { res in
            switch res {
            case .success(let url):
                do { try store.importPortfolio(from: url); error = nil } catch let e { error = e.localizedDescription }
            case .failure(let e):
                error = e.localizedDescription
            }
        }
        .confirmationDialog("Effacer le portefeuille de ce téléphone ?", isPresented: $confirmWipe, titleVisibility: .visible) {
            Button("Effacer", role: .destructive) { store.clearPortfolio() }
        }
    }

    func filterMenu(_ cats: [(id: String, label: String)]) -> some View {
        Menu {
            Button { sel = [] } label: {
                if sel.isEmpty { Label("Tout", systemImage: "checkmark") } else { Text("Tout") }
            }
            Divider()
            ForEach(cats, id: \.id) { c in
                Button {
                    if sel.contains(c.id) { sel.remove(c.id) } else { sel.insert(c.id) }
                    if sel.count == cats.count { sel = [] }
                } label: {
                    if sel.contains(c.id) { Label(c.label, systemImage: "checkmark") } else { Text(c.label) }
                }
            }
        } label: {
            HStack(spacing: 3) {
                Text(sel.isEmpty ? "Tout" : "\(sel.count) catégorie\(sel.count > 1 ? "s" : "")")
                Image(systemName: "chevron.down").font(.system(size: 9, weight: .semibold))
            }
            .font(.caption).foregroundStyle(Color.sec)
        }
        .menuActionDismissBehavior(.disabled)
    }

    func tiles(_ lines: [Line]) -> some View {
        let costed = lines.filter { $0.cost != nil }
        let inv = costed.reduce(0) { $0 + ($1.cost ?? 0) }
        let pl = costed.reduce(0) { $0 + store.liveValue($1) } - inv
        let income = lines.reduce(0) { $0 + $1.income }
        return HStack(spacing: 8) {
            tile("Investi", Fmt.money(inv, "EUR"), .ink)
            tile("Plus-value", Fmt.arrowEuros(pl), Fmt.color(pl))
            tile("Revenus", Fmt.money(income, "EUR"), .ink)
        }
    }

    func tile(_ label: String, _ value: String, _ color: Color) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(label).font(.caption2.weight(.medium)).foregroundStyle(Color.sec)
            Text(value).font(.system(size: 13, weight: .semibold).monospacedDigit()).foregroundStyle(color).lineLimit(1).minimumScaleFactor(0.8)
        }
        .padding(.horizontal, 10).padding(.vertical, 8)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(RoundedRectangle(cornerRadius: 10, style: .continuous).fill(Color.cardBg))
    }

    @ViewBuilder
    func section(_ title: String, _ lines: [Line]) -> some View {
        if !lines.isEmpty {
            VStack(alignment: .leading, spacing: 0) {
                HStack(alignment: .firstTextBaseline) {
                    Text(title).font(.system(size: 13, weight: .semibold)).foregroundStyle(Color.ink)
                    Spacer()
                    Text(Fmt.money(lines.reduce(0) { $0 + store.liveValue($1) }, "EUR"))
                        .font(.system(size: 11).monospacedDigit()).foregroundStyle(Color.sec)
                }
                .padding(.bottom, 2)
                ForEach(lines) { l in
                    NavigationLink(value: Route.product(l.isin)) { PositionRow(line: l, gain: gain(l)) }
                        .buttonStyle(.plain)
                        .transition(.opacity)
                }
            }
            .padding(.top, 6)
        }
    }

    var importCard: some View {
        Card {
            Text("Importe ton export Trade Republic").font(.headline)
            Text("Avec le jeton de synchronisation (Suivis), le portefeuille arrive seul depuis ton dépôt privé. Sinon : Trade Republic → Profil → Relevés de compte → Export des transactions, puis importe le CSV ici. Seules les opérations d'investissement sont gardées.")
                .font(.subheadline).foregroundStyle(Color.sec)
            Button { importing = true } label: { Label("Choisir le fichier CSV", systemImage: "square.and.arrow.down") }
                .buttonStyle(.borderedProminent)
            if let e = error { Text(e).font(.caption).foregroundStyle(Color.down) }
        }
    }

    func footer(_ lines: [Line]) -> some View {
        let transfers = lines.filter { $0.costFromTransfer }
        return VStack(alignment: .leading, spacing: 8) {
            if !transfers.isEmpty {
                Text("Lignes reçues par transfert (\(transfers.map(\.label).joined(separator: ", "))) : prix de revient = cours au jour du transfert, faute de prix d'achat.")
                    .font(.caption2).foregroundStyle(Color.sec)
            }
            if let m = store.portfolio?.meta {
                Text("Opérations du \(Fmt.date(m.from)) au \(Fmt.date(m.to)) · \(m.kept) gardées. Cours Yahoo en direct (Europe souvent différée de 15 min), obligations à l'estimation datée.")
                    .font(.caption2).foregroundStyle(Color.sec)
            }
            HStack {
                Button { importing = true } label: { Label("Réimporter", systemImage: "arrow.triangle.2.circlepath") }
                Spacer()
                Button(role: .destructive) { confirmWipe = true } label: { Label("Effacer", systemImage: "trash") }
            }
            .font(.caption)
            if let e = error { Text(e).font(.caption).foregroundStyle(Color.down) }
        }
        .padding(.top, 14)
    }
}

// MARK: - En-tête : valeur, variation de la période, périodes, courbe

struct PortfolioHeader: View {
    @EnvironmentObject var store: Store
    var lines: [Line]
    /// Lignes retenues par le filtre (nil : tout le portefeuille)
    var only: Set<String>? = nil
    @Binding var span: String
    @State private var selected: Date?
    @State private var appeared = false

    static let spans = ["1J", "1S", "1M", "6M", "YTD", "1A", "Max"]

    struct Pt: Identifiable {
        var id: Date { d }
        var d: Date
        var v: Double
        var inv: Double
    }

    /// Points de la période et valeur de départ (ligne pointillée).
    func series(value: Double, invested: Double) -> (pts: [Pt], base: Double, gain: Double, pct: Double?) {
        if span == "1J" {
            let lp = LivePortfolio.compute(lines: lines, live: store.live, eurusd: store.core.eurusd)
            let pts = lp.curve.map { Pt(d: $0.t, v: $0.v, inv: 0) }
            let base = lp.prevValue > 0 ? lp.prevValue : (pts.first?.v ?? value)
            let g = value - base
            return (pts, base, g, base > 0 ? g / base * 100 : nil)
        }
        var all = store.history.points.map { $0.only(only) }.map { Pt(d: $0.d, v: $0.v, inv: $0.inv) }
        if let last = all.last, Calendar.current.isDateInToday(last.d) { all.removeLast() }
        if !all.isEmpty { all.append(Pt(d: Date(), v: value, inv: invested)) }
        let pts: [Pt] = {
            guard let s = PortfolioView.start(span) else { return all }
            let c = all.filter { $0.d >= s }
            return c.count >= 2 ? c : all
        }()
        guard let a = pts.first, let b = pts.last else { return (pts, value, 0, nil) }
        let g = (b.v - a.v) - (b.inv - a.inv)
        let basis = a.v + max(0, b.inv - a.inv)
        return (pts, a.v, g, basis > 0 ? g / basis * 100 : nil)
    }

    var body: some View {
        let value = lines.reduce(0) { $0 + store.liveValue($1) }
        let invested = lines.reduce(0) { $0 + ($1.cost ?? $1.value) }
        let s = series(value: value, invested: invested)
        let point = selected.flatMap { t in s.pts.min { abs($0.d.timeIntervalSince(t)) < abs($1.d.timeIntervalSince(t)) } }
        let up = s.gain >= 0
        let col = up ? Color.up : Color.down
        let vals = s.pts.map(\.v) + [s.base]
        let lo = vals.min() ?? 0
        let hi = vals.max() ?? 1
        let shown = point?.v ?? value

        VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .firstTextBaseline, spacing: 8) {
                Text(Fmt.money(shown, "EUR"))
                    .font(.system(size: 22, weight: .bold).monospacedDigit())
                    .foregroundStyle(Color.ink)
                    .contentTransition(.numericText(value: shown))
                    .animation(.snappy, value: shown)
                if let p = point {
                    Text(Fmt.date(Fmt.isoDay.string(from: p.d))).font(.caption).foregroundStyle(Color.sec)
                } else if let pct = s.pct {
                    Text((up ? "▲ " : "▼ ") + Fmt.num(abs(pct), 2) + " %")
                        .font(.system(size: 12, weight: .semibold).monospacedDigit()).foregroundStyle(col)
                }
            }
            HStack(spacing: 0) {
                ForEach(Self.spans, id: \.self) { p in
                    Button {
                        withAnimation(.easeInOut(duration: 0.3)) { span = p; selected = nil }
                    } label: {
                        Text(p).font(.system(size: 12, weight: span == p ? .bold : .medium))
                            .foregroundStyle(span == p ? Color.ink : Color.sec)
                            .frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.plain)
                }
            }
            ZStack {
                if s.pts.count >= 2 {
                    Chart {
                        RuleMark(y: .value("Départ", s.base))
                            .foregroundStyle(Color.sec.opacity(0.45))
                            .lineStyle(StrokeStyle(lineWidth: 1, dash: [2, 3]))
                        ForEach(s.pts) { p in
                            LineMark(x: .value("Date", p.d), y: .value("Valeur", p.v))
                                .foregroundStyle(col)
                                .lineStyle(StrokeStyle(lineWidth: 1.8, lineCap: .round, lineJoin: .round))
                                .interpolationMethod(.linear)
                        }
                        if let p = point {
                            RuleMark(x: .value("Date", p.d)).foregroundStyle(Color.sec.opacity(0.4))
                            PointMark(x: .value("Date", p.d), y: .value("Valeur", p.v)).foregroundStyle(col).symbolSize(40)
                        }
                    }
                    .chartXAxis(.hidden)
                    .chartYAxis(.hidden)
                    .chartYScale(domain: lo...(hi > lo ? hi : lo + 1))
                    .chartXSelection(value: $selected)
                    .mask(alignment: .leading) {
                        GeometryReader { g in Rectangle().frame(width: appeared ? g.size.width : 0) }
                    }
                    .onAppear { withAnimation(.easeOut(duration: 0.9)) { appeared = true } }
                } else if store.historyLoading {
                    ProgressView().controlSize(.small)
                } else {
                    Text(span == "1J" ? "Pas encore de cotation aujourd'hui." : "L'historique se calcule dès que les cours sont chargés.")
                        .font(.caption).foregroundStyle(Color.sec)
                }
            }
            .frame(height: 160)
        }
    }
}

// MARK: - Ligne

/// Ligne fine : vignette (logo de la société, ou vignette noire « S&P 500 » pour un ETF ou un fonds), nom, valeur ;
/// à droite le gain de la période choisie (▲ vert / ▼ rouge).
struct PositionRow: View {
    @EnvironmentObject var store: Store
    var line: Line
    var gain: Double?

    var body: some View {
        let v = store.liveValue(line)
        HStack(spacing: 10) {
            LineIcon(line: line, size: 26)
            VStack(alignment: .leading, spacing: 0) {
                Text(line.label).font(.system(size: 13, weight: .medium)).foregroundStyle(Color.ink).lineLimit(1)
                Text(Fmt.money(v, "EUR")).font(.system(size: 11).monospacedDigit()).foregroundStyle(Color.sec)
                    .contentTransition(.numericText(value: v))
            }
            Spacer(minLength: 8)
            if let g = gain {
                Text(Fmt.arrowEuros(g))
                    .font(.system(size: 12, weight: .semibold).monospacedDigit())
                    .foregroundStyle(Fmt.color(g))
                    .contentTransition(.numericText(value: g))
            } else {
                Text("–").font(.caption2).foregroundStyle(Color.sec)
            }
        }
        .padding(.vertical, 6)
        .contentShape(Rectangle())
    }
}

/// Vignette d'une ligne du portefeuille : ETF et fonds harmonisés (carré noir, libellé court en blanc),
/// sinon logo vérifié de la société ou de l'émetteur.
struct LineIcon: View {
    var line: Line
    var size: CGFloat = 26
    @Environment(\.colorScheme) private var scheme

    var body: some View {
        if line.isFund {
            RoundedRectangle(cornerRadius: size * 0.22, style: .continuous)
                .fill(Color.fundTile)
                .overlay(RoundedRectangle(cornerRadius: size * 0.22, style: .continuous)
                    .stroke(Color.white.opacity(scheme == .dark ? 0.14 : 0), lineWidth: 0.6))
                .frame(width: size, height: size)
                .floating(scheme)
                .overlay(
                    Text(line.fundLabel)
                        .font(.system(size: size * 0.24, weight: .heavy))
                        .foregroundStyle(.white)
                        .multilineTextAlignment(.center)
                        .lineLimit(2)
                        .minimumScaleFactor(0.5)
                        .padding(size * 0.08)
                )
        } else {
            Logo(item: Item(tk: line.logoKey, name: line.label, sym: ""), size: size)
        }
    }
}
