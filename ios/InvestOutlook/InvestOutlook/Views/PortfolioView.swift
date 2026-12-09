import SwiftUI
import Charts
import UniformTypeIdentifiers

/// Portefeuille (proposition B retenue le 2026-12-09) : carte de tête avec la valeur en direct et la courbe
/// depuis le départ (valeur et montant investi), puis une carte par poche, dépliable, avec logos et plus-values.
struct PortfolioView: View {
    @EnvironmentObject var store: Store
    @State private var importing = false
    @State private var error: String?
    @State private var confirmWipe = false
    @State private var closed: Set<String> = []

    struct Pocket: Identifiable {
        var id: String
        var title: String
        var icon: String
        var tint: Color
        var lines: [Line]
    }

    static let pocketDefs: [(id: String, title: String, icon: String, tint: Color)] = [
        ("oblig", "Obligations", "doc.text.fill", Color(hex: 0x6b5b95)),
        ("pea", "Mon PEA", "shield.lefthalf.filled", Color.deep),
        ("etf", "Mes ETF", "chart.bar.fill", Color(hex: 0x2f7d6d)),
        ("crypto", "Crypto", "bitcoinsign", Color(hex: 0xd4892a)),
        ("actions", "Mes actions", "chart.line.uptrend.xyaxis", Color(hex: 0x4a6fa5)),
    ]

    func pockets(_ lines: [Line]) -> [Pocket] {
        Self.pocketDefs.map { d in Pocket(id: d.id, title: d.title, icon: d.icon, tint: d.tint, lines: lines.filter { $0.pocket == d.id }) }
            .filter { !$0.lines.isEmpty }
            .sorted { a, b in
                a.lines.reduce(0) { $0 + store.liveValue($1) } > b.lines.reduce(0) { $0 + store.liveValue($1) }
            }
    }

    func binding(_ id: String) -> Binding<Bool> {
        Binding(get: { !closed.contains(id) }, set: { if $0 { closed.remove(id) } else { closed.insert(id) } })
    }

    var body: some View {
        let lines = store.lines
        ScrollView {
            VStack(spacing: 12) {
                if store.portfolio == nil {
                    importCard
                } else {
                    PortfolioHeader(lines: lines)
                    ForEach(pockets(lines)) { p in
                        PocketCard(pocket: p, open: binding(p.id))
                    }
                    footer(lines)
                }
            }
            .padding(.horizontal, 14).padding(.bottom, 24)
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
        return Card {
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text("Coupons et dividendes reçus").font(.caption).foregroundStyle(Color.sec)
                    Text(Fmt.signedEuros(income)).font(.system(size: 17, weight: .bold).monospacedDigit()).foregroundStyle(Fmt.color(income))
                }
                Spacer()
                Text("nets d'impôt retenu").font(.caption2).foregroundStyle(Color.sec)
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
            .font(.subheadline)
            if let e = error { Text(e).font(.caption).foregroundStyle(Color.down) }
        }
    }
}

// MARK: - Carte de tête

struct PortfolioHeader: View {
    @EnvironmentObject var store: Store
    var lines: [Line]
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
        var all = store.history.points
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

        Card {
            HStack {
                Eyebrow(text: "Mon portefeuille")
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
                            .frame(maxWidth: .infinity).padding(.vertical, 7)
                            .background {
                                if span == s { Capsule().fill(Color.deep).matchedGeometryEffect(id: "span", in: ns) }
                            }
                    }
                    .buttonStyle(.plain)
                    .frame(maxWidth: s == "Départ" ? .infinity : nil)
                    .layoutPriority(s == "Départ" ? 1 : 0)
                }
            }
        }
    }
}

// MARK: - Poches

struct PocketCard: View {
    @EnvironmentObject var store: Store
    var pocket: PortfolioView.Pocket
    @Binding var open: Bool

    var body: some View {
        let total = pocket.lines.reduce(0) { $0 + store.liveValue($1) }
        let costed = pocket.lines.filter { $0.cost != nil }
        let inv = costed.reduce(0) { $0 + ($1.cost ?? 0) }
        let pl = costed.reduce(0) { $0 + store.liveValue($1) } - inv
        VStack(spacing: 0) {
            Button {
                withAnimation(.spring(response: 0.35, dampingFraction: 0.85)) { open.toggle() }
            } label: {
                HStack(spacing: 11) {
                    RoundedRectangle(cornerRadius: 9, style: .continuous).fill(pocket.tint)
                        .frame(width: 32, height: 32)
                        .overlay(Image(systemName: pocket.icon).font(.system(size: 15, weight: .bold)).foregroundStyle(.white))
                    VStack(alignment: .leading, spacing: 1) {
                        Text(pocket.title).font(.system(size: 17, weight: .bold)).foregroundStyle(Color.ink)
                        Text("\(pocket.lines.count) ligne\(pocket.lines.count > 1 ? "s" : "")").font(.caption).foregroundStyle(Color.sec)
                    }
                    Spacer()
                    VStack(alignment: .trailing, spacing: 1) {
                        Text(Fmt.euros(total)).font(.system(size: 16, weight: .bold).monospacedDigit()).foregroundStyle(Color.ink)
                            .contentTransition(.numericText(value: total))
                        if inv > 0 {
                            Text(Fmt.signedEuros(pl, 0) + " · " + Fmt.pct(pl / inv * 100))
                                .font(.caption.bold().monospacedDigit()).foregroundStyle(Fmt.color(pl))
                        }
                    }
                    Image(systemName: "chevron.down").font(.caption.bold()).foregroundStyle(Color.sec)
                        .rotationEffect(.degrees(open ? 0 : -90))
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            if open {
                VStack(spacing: 0) {
                    ForEach(pocket.lines) { l in
                        Divider().overlay(Color.rule).padding(.leading, 43)
                        NavigationLink(value: Route.product(l.isin)) { PositionRow(line: l) }
                            .buttonStyle(.plain)
                    }
                }
                .padding(.top, 6)
                .transition(.opacity.combined(with: .move(edge: .top)))
            }
        }
        .padding(14)
        .background(RoundedRectangle(cornerRadius: 22, style: .continuous).fill(Color.cardBg))
        .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(Color.rule, lineWidth: 1))
        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
    }
}

struct PositionRow: View {
    @EnvironmentObject var store: Store
    var line: Line

    var body: some View {
        let v = store.liveValue(line)
        let pl = line.cost.map { v - $0 }
        let plPct: Double? = line.cost.flatMap { $0 > 0 ? (v - $0) / $0 * 100 : nil }
        let day = line.ticker.flatMap { store.live[$0]?.change }
        HStack(spacing: 11) {
            Logo(item: Item(tk: line.logoKey, name: line.label, sym: ""), size: 36)
            VStack(alignment: .leading, spacing: 2) {
                Text(line.label).font(.system(size: 15, weight: .semibold)).foregroundStyle(Color.ink)
                    .lineLimit(2).multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
                Text(Fmt.quantity(line) + (line.isPEA ? " · PEA" : ""))
                    .font(.caption).foregroundStyle(Color.sec).lineLimit(1)
            }
            Spacer(minLength: 6)
            VStack(alignment: .trailing, spacing: 2) {
                Text(Fmt.money(v, "EUR")).font(.system(size: 15, weight: .bold).monospacedDigit()).foregroundStyle(Color.ink)
                    .contentTransition(.numericText(value: v))
                    .animation(.snappy, value: v)
                if let pl = pl {
                    Text(Fmt.signedEuros(pl) + " · " + Fmt.pct(plPct) + (line.costFromTransfer ? "*" : ""))
                        .font(.caption.bold().monospacedDigit()).foregroundStyle(Fmt.color(pl))
                } else {
                    Text("prix de revient inconnu").font(.caption2).foregroundStyle(Color.sec)
                }
                if let d = day {
                    Text("aujourd'hui " + Fmt.pct(d)).font(.caption2.monospacedDigit()).foregroundStyle(Fmt.color(d))
                }
            }
            Image(systemName: "chevron.right").font(.caption2.bold()).foregroundStyle(Color.rule)
        }
        .padding(.vertical, 9)
        .contentShape(Rectangle())
    }
}
