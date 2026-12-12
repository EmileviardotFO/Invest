import SwiftUI
import Charts
import UniformTypeIdentifiers

/// Portefeuille, style « plateforme » retenu le 2026-12-12 (couleurs de la charte) : en-tête flottant avec la valeur
/// et la courbe, pastilles de filtre (Tout par défaut, une ou plusieurs catégories détenues), liste « Investissements »
/// en lignes flottantes, obligations toujours en bas, écart depuis l'achat ou du jour au choix.
struct PortfolioView: View {
    @EnvironmentObject var store: Store
    @State private var importing = false
    @State private var error: String?
    @State private var confirmWipe = false
    @State private var sel: Set<String> = []
    @State private var mode = "achat"

    static let cats: [(id: String, label: String)] = [
        ("etf", "ETF"), ("actions", "Actions"), ("pea", "PEA"), ("crypto", "Crypto"), ("oblig", "Obligations"),
    ]

    var body: some View {
        let lines = store.lines
        let held = Set(lines.map(\.pocket))
        let cats = Self.cats.filter { held.contains($0.id) }
        let shown = lines.filter { sel.isEmpty || sel.contains($0.pocket) }
        let main = shown.filter { !$0.isBond }.sorted { store.liveValue($0) > store.liveValue($1) }
        let bonds = shown.filter(\.isBond).sorted { store.liveValue($0) > store.liveValue($1) }
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                if store.portfolio == nil {
                    importCard
                } else {
                    PortfolioHeader(lines: shown, only: sel.isEmpty ? nil : Set(shown.map(\.isin)),
                                    title: sel.isEmpty ? "Mon portefeuille" : cats.filter { sel.contains($0.id) }.map(\.label).joined(separator: " · "))
                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack(spacing: 8) {
                            Button { withAnimation(.spring(response: 0.35, dampingFraction: 0.85)) { sel = [] } } label: { Chip(text: "Tout", on: sel.isEmpty) }
                            ForEach(cats, id: \.id) { c in
                                Button {
                                    withAnimation(.spring(response: 0.35, dampingFraction: 0.85)) {
                                        if sel.contains(c.id) { sel.remove(c.id) } else { sel.insert(c.id) }
                                    }
                                } label: { Chip(text: c.label, on: sel.contains(c.id)) }
                            }
                        }
                        .buttonStyle(.plain)
                    }
                    HStack(alignment: .firstTextBaseline) {
                        Text("Investissements").font(.system(size: 22, weight: .heavy)).foregroundStyle(Color.ink)
                        Spacer()
                        Menu {
                            Picker("Écart", selection: $mode) {
                                Text("Depuis l'achat").tag("achat")
                                Text("Aujourd'hui").tag("jour")
                            }
                        } label: {
                            HStack(spacing: 4) {
                                Text(mode == "achat" ? "Depuis l'achat" : "Aujourd'hui")
                                Image(systemName: "chevron.down").font(.caption.bold())
                            }
                            .font(.subheadline.bold()).foregroundStyle(Color.deep)
                        }
                    }
                    LazyVStack(alignment: .leading, spacing: 0) {
                        ForEach(main) { l in
                            NavigationLink(value: Route.product(l.isin)) { PositionRow(line: l, mode: mode) }
                                .buttonStyle(.plain)
                                .transition(.opacity.combined(with: .offset(y: 10)))
                        }
                        if !bonds.isEmpty {
                            if !main.isEmpty {
                                Text("Obligations").font(.caption.bold()).textCase(.uppercase).tracking(0.8)
                                    .foregroundStyle(Color.sec).padding(.top, 14).padding(.bottom, 2)
                            }
                            ForEach(bonds) { l in
                                NavigationLink(value: Route.product(l.isin)) { PositionRow(line: l, mode: mode) }
                                    .buttonStyle(.plain)
                                    .transition(.opacity.combined(with: .offset(y: 10)))
                            }
                        }
                    }
                    footer(lines)
                }
            }
            .padding(.horizontal, 18).padding(.bottom, 24)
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
        let income = lines.reduce(0) { $0 + $1.income }
        let transfers = lines.filter { $0.costFromTransfer }
        return VStack(alignment: .leading, spacing: 8) {
            Divider().overlay(Color.rule)
            HStack {
                Text("Coupons et dividendes reçus (nets)").font(.caption).foregroundStyle(Color.sec)
                Spacer()
                Text(Fmt.signedEuros(income)).font(.subheadline.bold().monospacedDigit()).foregroundStyle(Fmt.color(income))
            }
            if !transfers.isEmpty {
                Text("* Lignes reçues par transfert (\(transfers.map(\.label).joined(separator: ", "))) : Trade Republic ne donne pas leur prix d'achat, le prix de revient retenu est le cours au jour du transfert.")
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
            .font(.footnote)
            if let e = error { Text(e).font(.caption).foregroundStyle(Color.down) }
        }
        .padding(.top, 8)
    }
}

// MARK: - Carte de tête

struct PortfolioHeader: View {
    @EnvironmentObject var store: Store
    var lines: [Line]
    /// Lignes retenues par le filtre (nil : tout le portefeuille)
    var only: Set<String>? = nil
    var title = "Mon portefeuille"
    @State private var span = "Départ"
    @State private var selected: Date?
    @State private var appeared = false
    @Namespace private var ns

    static let spans = ["1M", "3M", "6M", "1A", "Départ"]

    func cut(_ pts: [PHPoint]) -> [PHPoint] {
        guard let end = pts.last?.d else { return pts }
        let cal = Calendar.current
        let from: Date? = {
            switch span {
            case "1M": return cal.date(byAdding: .month, value: -1, to: end)
            case "3M": return cal.date(byAdding: .month, value: -3, to: end)
            case "6M": return cal.date(byAdding: .month, value: -6, to: end)
            case "1A": return cal.date(byAdding: .year, value: -1, to: end)
            default: return nil
            }
        }()
        guard let f = from else { return pts }
        return pts.filter { $0.d >= f }
    }

    /// Historique, dont le dernier point est remplacé par la valeur en direct.
    func withNow(value: Double, invested: Double) -> [PHPoint] {
        var all = store.history.points.map { $0.only(only) }
        if let last = all.last, Calendar.current.isDateInToday(last.d) { all.removeLast() }
        if !all.isEmpty { all.append(PHPoint(d: Date(), v: value, inv: invested)) }
        return all
    }

    var body: some View {
        let value = lines.reduce(0) { $0 + store.liveValue($1) }
        let costed = lines.filter { $0.cost != nil }
        let invested = costed.reduce(0) { $0 + ($1.cost ?? 0) }
        let pl = costed.reduce(0) { $0 + store.liveValue($1) } - invested
        let plPct: Double? = invested > 0 ? pl / invested * 100 : nil
        let day = lines.compactMap { store.dayChangeEUR($0) }.reduce(0, +)
        let pts = cut(withNow(value: value, invested: invested + lines.filter { $0.cost == nil }.reduce(0) { $0 + $1.value }))
        let point = selected.flatMap { s in pts.min { abs($0.d.timeIntervalSince(s)) < abs($1.d.timeIntervalSince(s)) } }
        let gain: Double? = {
            guard let a = pts.first, let b = pts.last else { return nil }
            return (b.v - a.v) - (b.inv - a.inv)
        }()
        let gainPct: Double? = {
            guard let a = pts.first, let b = pts.last, let g = gain else { return nil }
            let base = a.v + max(0, b.inv - a.inv)
            return base > 0 ? g / base * 100 : nil
        }()
        let up = (gain ?? pl) >= 0
        let lo = pts.map { min($0.v, $0.inv) }.min() ?? 0
        let hi = pts.map { max($0.v, $0.inv) }.max() ?? 1
        let shown = point?.v ?? value

        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Eyebrow(text: title)
                Spacer()
                if let t = store.liveAt {
                    Circle().fill(Color.up).frame(width: 7, height: 7)
                    Text("en direct · " + t.formatted(date: .omitted, time: .shortened)).font(.caption).foregroundStyle(Color.sec)
                }
            }
            HStack(alignment: .firstTextBaseline, spacing: 10) {
                Text(Fmt.euros(shown))
                    .font(.system(size: 36, weight: .heavy).monospacedDigit())
                    .foregroundStyle(Color.deep)
                    .contentTransition(.numericText(value: shown))
                    .animation(.snappy, value: shown)
                if let p = point {
                    Text(Fmt.signedEuros(p.pl)).font(.subheadline.bold().monospacedDigit()).foregroundStyle(Fmt.color(p.pl))
                } else {
                    Text(Fmt.signedEuros(pl, 0) + " · " + Fmt.pct(plPct))
                        .font(.subheadline.bold().monospacedDigit()).foregroundStyle(Fmt.color(pl))
                }
            }
            Group {
                if let p = point {
                    Text("\(Fmt.date(Fmt.isoDay.string(from: p.d))) · investi \(Fmt.euros(p.inv))")
                } else {
                    Text("Plus-value latente depuis le départ · aujourd'hui ") + Text(Fmt.signedEuros(day)).foregroundColor(Fmt.color(day)).bold()
                }
            }
            .font(.caption).foregroundStyle(Color.sec)

            ZStack {
                if pts.count > 2 {
                    Chart {
                        ForEach(pts) { p in
                            AreaMark(x: .value("Date", p.d), yStart: .value("Bas", lo), yEnd: .value("Valeur", p.v))
                                .foregroundStyle(LinearGradient(colors: [(up ? Color.up : Color.down).opacity(0.20), .clear], startPoint: .top, endPoint: .bottom))
                                .interpolationMethod(.monotone)
                            LineMark(x: .value("Date", p.d), y: .value("Valeur", p.v), series: .value("Série", "Valeur"))
                                .foregroundStyle(up ? Color.up : Color.down)
                                .lineStyle(StrokeStyle(lineWidth: 2.2, lineCap: .round, lineJoin: .round))
                                .interpolationMethod(.monotone)
                            LineMark(x: .value("Date", p.d), y: .value("Investi", p.inv), series: .value("Série", "Investi"))
                                .foregroundStyle(Color.sec.opacity(0.75))
                                .lineStyle(StrokeStyle(lineWidth: 1.3, dash: [4, 4]))
                        }
                        if let p = point {
                            RuleMark(x: .value("Date", p.d)).foregroundStyle(Color.ink.opacity(0.3))
                            PointMark(x: .value("Date", p.d), y: .value("Valeur", p.v)).foregroundStyle(Color.deep).symbolSize(60)
                        }
                    }
                    .chartYScale(domain: lo...(hi > lo ? hi : lo + 1))
                    .chartYAxis(.hidden)
                    .chartXAxis { AxisMarks(values: .automatic(desiredCount: 4)) { _ in AxisValueLabel(format: .dateTime.month(.abbreviated).year(.twoDigits)) } }
                    .chartXSelection(value: $selected)
                    .animation(.easeInOut(duration: 0.45), value: span)
                    .mask(alignment: .leading) {
                        GeometryReader { g in Rectangle().frame(width: appeared ? g.size.width : 0) }
                    }
                    .onAppear { withAnimation(.easeOut(duration: 1.0)) { appeared = true } }
                } else if store.historyLoading {
                    ProgressView("Calcul de l'historique…").font(.caption)
                } else {
                    Text("L'historique se calcule dès que les cours sont chargés.").font(.caption).foregroundStyle(Color.sec)
                }
            }
            .frame(height: 170)

            HStack(spacing: 14) {
                Label("valeur", systemImage: "minus").foregroundStyle(up ? Color.up : Color.down)
                Label("investi", systemImage: "ellipsis").foregroundStyle(Color.sec)
                Spacer()
                if let g = gain, span != "Départ" {
                    Text("\(Fmt.signedEuros(g, 0)) · \(Fmt.pct(gainPct)) sur \(span)").bold().foregroundStyle(Fmt.color(g))
                }
            }
            .font(.caption2)

            HStack(spacing: 6) {
                ForEach(Self.spans, id: \.self) { s in
                    Button {
                        withAnimation(.spring(response: 0.3, dampingFraction: 0.8)) { span = s; selected = nil }
                    } label: {
                        Text(s).font(.system(size: 13, weight: span == s ? .bold : .semibold))
                            .foregroundStyle(span == s ? Color.white : Color.sec)
                            .lineLimit(1).fixedSize()
                            .frame(maxWidth: .infinity).padding(.vertical, 7)
                            .background {
                                if span == s { Capsule().fill(Color.deep).matchedGeometryEffect(id: "span", in: ns) }
                            }
                    }
                    .buttonStyle(.plain)
                    .frame(maxWidth: .infinity)
                }
            }
        }
    }
}

// MARK: - Ligne flottante

/// Ligne « plateforme » : logo carré, nom, quantité en étiquette puis valeur ; écart à droite (▲ ▼).
struct PositionRow: View {
    @EnvironmentObject var store: Store
    var line: Line
    var mode: String = "achat"

    var body: some View {
        let v = store.liveValue(line)
        let delta: Double? = mode == "achat" ? line.cost.map { v - $0 } : store.dayChangeEUR(line)
        let pct: Double? = mode == "achat"
            ? line.cost.flatMap { $0 > 0 ? (v - $0) / $0 * 100 : nil }
            : line.ticker.flatMap { store.live[$0]?.change }
        HStack(spacing: 14) {
            Logo(item: Item(tk: line.logoKey, name: line.label, sym: ""), size: 42)
            VStack(alignment: .leading, spacing: 5) {
                Text(line.label).font(.system(size: 15, weight: .bold)).foregroundStyle(Color.ink).lineLimit(1)
                HStack(spacing: 8) {
                    Text("×" + Fmt.qtyShort(line))
                        .font(.system(size: 12, weight: .semibold).monospacedDigit()).foregroundStyle(Color.sec)
                        .padding(.horizontal, 6).padding(.vertical, 2)
                        .background(RoundedRectangle(cornerRadius: 5).fill(Color.deep.opacity(0.07)))
                    Text(Fmt.money(v, "EUR")).font(.system(size: 14, weight: .bold).monospacedDigit()).foregroundStyle(Color.ink)
                        .contentTransition(.numericText(value: v))
                        .animation(.snappy, value: v)
                }
            }
            Spacer(minLength: 8)
            VStack(alignment: .trailing, spacing: 3) {
                if let d = delta {
                    Text((d > 0.004 ? "▲ " : d < -0.004 ? "▼ " : "") + Fmt.num(abs(d), 2) + " €" + (line.costFromTransfer && mode == "achat" ? "*" : ""))
                        .font(.system(size: 15, weight: .bold).monospacedDigit())
                        .foregroundStyle(d > 0.004 ? Color.up : d < -0.004 ? Color.down : Color.sec)
                        .contentTransition(.numericText(value: d))
                    if let p = pct {
                        Text(Fmt.pct(p)).font(.caption.monospacedDigit()).foregroundStyle(Color.sec)
                    }
                } else {
                    Text(mode == "achat" ? "prix d'achat inconnu" : "–").font(.caption).foregroundStyle(Color.sec)
                }
            }
        }
        .padding(.vertical, 10)
        .contentShape(Rectangle())
    }
}
