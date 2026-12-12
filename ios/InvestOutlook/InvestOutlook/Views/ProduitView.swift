import SwiftUI
import Charts

/// Fiche d'un produit détenu (action, ETF, fonds, crypto, obligation) : ma valeur, ma plus-value, mon prix moyen
/// d'entrée tracé sur la courbe, mes achats, mes revenus ; pour une obligation, rendement et prochain coupon.
struct ProduitView: View {
    @EnvironmentObject var store: Store
    var isin: String
    @State private var span = "6M"
    @State private var selected: Date?
    @State private var appeared = false
    @State private var chart: JSON?
    @State private var loadingChart = false
    @Namespace private var ns

    struct Pt: Identifiable {
        var id: Date { d }
        var d: Date
        var v: Double
    }

    struct Kpi: Identifiable {
        var id: String { label }
        var label: String
        var value: String
        var color: Color = .ink
        var note: String? = nil
    }

    var txs: [Tx] { (store.portfolio?.tx ?? []).filter { $0.isin == isin }.sorted { $0.t > $1.t } }

    /// Mêmes périodes que la fiche d'une valeur : 1M et 6M quotidiens, 3A hebdomadaire puis quotidien, Max mensuel.
    /// Cours convertis en euros (cotation en dollars) pour pouvoir tracer le prix moyen d'entrée.
    func series(_ l: Line, unitNow: Double) -> [Pt] {
        if l.isBond {
            // Pas d'historique gratuit pour une obligation : prix payé, puis estimation du jour
            let first = Fmt.parse(l.first) ?? Date()
            return [Pt(d: first, v: (l.cost ?? l.value) / l.q), Pt(d: Date(), v: unitNow)]
        }
        guard let c = chart, let fx = eurFactor(l) else { return [] }
        func ser(_ ds: [JSON], _ cs: [JSON]) -> [Pt] {
            var out: [Pt] = []
            for (k, d) in ds.enumerated() where k < cs.count {
                if let date = Fmt.parse(d.str), let v = cs[k].dbl { out.append(Pt(d: date, v: v / fx)) }
            }
            return out
        }
        let daily = ser(c["d"].arr, c["c"].arr)
        let weekly = ser(c["wd"].arr, c["wc"].arr)
        var pts: [Pt]
        switch span {
        case "1M":
            pts = Array(daily.suffix(22))
        case "6M":
            pts = Array(daily.suffix(126))
        case "3A":
            let all = weekly.filter { w in daily.first.map { w.d < $0.d } ?? true } + daily
            let cut = Calendar.current.date(byAdding: .year, value: -3, to: Date()) ?? Date()
            pts = all.filter { $0.d >= cut }
        default:
            let mx: [Pt] = c["mx"].arr.compactMap { r in
                guard let ym = r[0].str, let d = Fmt.parse(ym + "-01"), let v = r[1].dbl else { return nil }
                return Pt(d: d, v: v / fx)
            }
            if let last = mx.last?.d, mx.count > 12 {
                pts = mx + daily.filter { $0.d > last }
            } else {
                pts = weekly.filter { w in daily.first.map { w.d < $0.d } ?? true } + daily
            }
        }
        if let last = pts.last, Calendar.current.isDateInToday(last.d) { pts.removeLast() }
        if !pts.isEmpty { pts.append(Pt(d: Date(), v: unitNow)) }
        return pts
    }

    /// Diviseur pour passer la cotation en euros (nil : devise non gérée, courbe affichée sans conversion impossible).
    func eurFactor(_ l: Line) -> Double? {
        let cur = chart?["cur"].str ?? l.ticker.flatMap { store.live[$0]?.currency } ?? l.ticker.flatMap { store.quote($0)?.cur } ?? "EUR"
        switch cur {
        case "EUR": return 1
        case "USD": return store.core.eurusd
        default: return nil
        }
    }

    var body: some View {
        if let l = store.lines.first(where: { $0.isin == isin }) {
            content(l)
        } else {
            Text("Cette ligne n'est plus dans le portefeuille.").foregroundStyle(Color.sec).padding()
        }
    }

    func content(_ l: Line) -> some View {
        let value = store.liveValue(l)
        let unit = l.q > 0 ? value / l.q : 0
        let pru: Double? = l.cost.map { $0 / l.q }
        let pl = l.cost.map { value - $0 }
        let plPct: Double? = l.cost.flatMap { $0 > 0 ? (value - $0) / $0 * 100 : nil }
        let total = store.lines.reduce(0) { $0 + store.liveValue($1) }
        let pts = series(l, unitNow: unit)
        let point = selected.flatMap { s in pts.min { abs($0.d.timeIntervalSince(s)) < abs($1.d.timeIntervalSince(s)) } }
        // Échelle du cours seul, comme dans le reste de l'app ; prix moyen et achats affichés s'ils tombent dedans
        let lo0 = pts.map(\.v).min() ?? 0
        let hi0 = pts.map(\.v).max() ?? 1
        let pad = l.isBond ? (hi0 - lo0) * 0.5 + lo0 * 0.01 : 0
        let lo = lo0 - pad
        let hi = hi0 + pad
        let pruIn: Double? = pru.flatMap { (l.isBond || ($0 >= lo && $0 <= hi)) ? $0 : nil }
        let up = (pts.last?.v ?? 0) >= (pts.first?.v ?? 0)
        let buys = txs.filter { $0.type == "BUY" && $0.px > 0 }.compactMap { t in Fmt.parse(t.d).map { Pt(d: $0, v: t.px) } }
            .filter { b in (pts.first.map { b.d >= $0.d } ?? false) && b.v >= lo && b.v <= hi }
        // Achat le plus proche du doigt (à 3 jours près) : prix réellement payé, à comparer à la clôture du jour
        let buyNear: Tx? = point.flatMap { p in
            txs.filter { $0.type == "BUY" && $0.px > 0 }
                .compactMap { t in Fmt.parse(t.d).map { (t, abs($0.timeIntervalSince(p.d))) } }
                .filter { $0.1 < 3 * 86400 }.min { $0.1 < $1.1 }?.0
        }
        let B = store.core.bonds[isin]
        let unitLabel = l.isBond ? "€ / \(l.isin.hasPrefix("US") ? "$" : "€") de nominal" : "€"

        return ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                HStack(spacing: 12) {
                    LineIcon(line: l, size: 44)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(l.label).font(.system(size: 22, weight: .heavy)).foregroundStyle(Color.ink)
                            .fixedSize(horizontal: false, vertical: true)
                        Text([l.kind, l.expo, isin, l.isPEA ? "PEA" : "compte-titres"].filter { !$0.isEmpty }.joined(separator: " · "))
                            .font(.caption).foregroundStyle(Color.sec)
                    }
                }

                Card {
                    HStack(alignment: .firstTextBaseline, spacing: 10) {
                        if l.isBond, let pct = l.bondPct, point == nil {
                            Text(Fmt.num(pct, 1) + " %").font(.system(size: 32, weight: .heavy).monospacedDigit()).foregroundStyle(Color.deep)
                            Text("du nominal").font(.subheadline.bold()).foregroundStyle(Color.sec)
                        } else {
                            let shown = point?.v ?? unit
                            Text(Fmt.num(shown, shown >= 1000 ? 0 : (l.isBond ? 4 : 2)) + " " + (l.isBond ? unitLabel : "€"))
                                .font(.system(size: 30, weight: .heavy).monospacedDigit()).foregroundStyle(Color.deep)
                                .contentTransition(.numericText(value: shown))
                                .animation(.snappy, value: shown)
                            if point == nil, let tk = l.ticker, let ch = store.live[tk]?.change { ChangeBadge(value: ch) }
                        }
                        Spacer()
                    }
                    if let b = buyNear, let p = point {
                        Text("Achat du \(Fmt.date(b.d)) : \(Fmt.num(abs(b.q), abs(b.q) < 1 ? 6 : 3)) à \(Fmt.num(b.px, b.px < 10 ? 4 : 2)) € (prix payé) · clôture du \(Fmt.date(Fmt.isoDay.string(from: p.d))) : \(Fmt.num(p.v, p.v < 10 ? 4 : 2)) €")
                            .font(.caption).foregroundStyle(Color.deep)
                    } else {
                        Text(point.map { Fmt.date(Fmt.isoDay.string(from: $0.d)) } ?? (l.ticker.flatMap { store.live[$0] } != nil ? "en direct" : l.src))
                            .font(.caption).foregroundStyle(Color.sec)
                    }
                    if pts.count >= 3 || (l.isBond && pts.count >= 2) {
                        Chart {
                            ForEach(pts) { p in
                                AreaMark(x: .value("Date", p.d), yStart: .value("Bas", lo), yEnd: .value("Cours", p.v))
                                    .foregroundStyle(LinearGradient(colors: [(up ? Color.up : Color.down).opacity(0.2), .clear], startPoint: .top, endPoint: .bottom))
                                    .interpolationMethod(.monotone)
                                LineMark(x: .value("Date", p.d), y: .value("Cours", p.v))
                                    .foregroundStyle(up ? Color.up : Color.down)
                                    .lineStyle(StrokeStyle(lineWidth: 2.2, lineCap: .round))
                                    .interpolationMethod(.monotone)
                            }
                            if let pru = pruIn {
                                RuleMark(y: .value("Prix moyen", pru))
                                    .foregroundStyle(Color.down.opacity(0.8))
                                    .lineStyle(StrokeStyle(lineWidth: 1.2, dash: [5, 4]))
                                    .annotation(position: .top, alignment: .leading) {
                                        Text("mon prix moyen \(Fmt.num(pru, l.isBond ? 4 : 2))").font(.caption2.bold()).foregroundStyle(Color.down)
                                    }
                            }
                            ForEach(Array(buys.enumerated()), id: \.offset) { _, b in
                                PointMark(x: .value("Date", b.d), y: .value("Achat", b.v))
                                    .foregroundStyle(Color.deep).symbolSize(36)
                            }
                            if let p = point {
                                RuleMark(x: .value("Date", p.d)).foregroundStyle(Color.ink.opacity(0.3))
                            }
                        }
                        .chartYScale(domain: lo...(hi > lo ? hi : lo + 1))
                        .chartYAxis { AxisMarks(position: .trailing, values: .automatic(desiredCount: 4)) }
                        .chartXSelection(value: $selected)
                        .animation(.easeInOut(duration: 0.4), value: span)
                        .mask(alignment: .leading) { GeometryReader { g in Rectangle().frame(width: appeared ? g.size.width : 0) } }
                        .onAppear { withAnimation(.easeOut(duration: 0.9)) { appeared = true } }
                        .frame(height: 200)
                        if l.isBond {
                            Text("Pas d'historique de cours gratuit pour une obligation : prix payé, puis estimation du \(B?.refDate ?? "jour"). Les points s'ajouteront à chaque relevé.")
                                .font(.caption2).foregroundStyle(Color.sec)
                        } else {
                            HStack {
                                if let f = pts.first, let la = pts.last, f.v > 0 {
                                    Text("\(Fmt.pct((la.v / f.v - 1) * 100)) sur la période").font(.caption.bold()).foregroundStyle(Fmt.color(la.v - f.v))
                                }
                                Spacer()
                                Text(pruIn != nil ? "● mes achats  - - mon prix moyen" : (pru != nil ? "prix moyen hors de l'échelle" : ""))
                                    .font(.caption2).foregroundStyle(Color.sec)
                            }
                        }
                    } else if loadingChart {
                        ProgressView().frame(maxWidth: .infinity, minHeight: 120)
                    } else {
                        Text("Cours indisponible pour l'instant (pas de cotation trouvée chez Yahoo pour \(l.ticker ?? isin)).")
                            .font(.caption).foregroundStyle(Color.sec)
                    }
                    if !l.isBond {
                        HStack(spacing: 6) {
                            ForEach(["1M", "6M", "3A", "Max"], id: \.self) { s in
                                Button {
                                    withAnimation(.spring(response: 0.3, dampingFraction: 0.8)) { span = s; selected = nil }
                                } label: {
                                    Text(s)
                                        .font(.system(size: 13, weight: span == s ? .bold : .semibold))
                                        .foregroundStyle(span == s ? Color.white : Color.sec)
                                        .frame(maxWidth: .infinity).padding(.vertical, 7)
                                        .background { if span == s { Capsule().fill(Color.deep).matchedGeometryEffect(id: "span", in: ns) } }
                                }
                                .buttonStyle(.plain)
                            }
                        }
                    }
                }

                Card {
                    LazyVGrid(columns: [GridItem(.flexible(), alignment: .topLeading), GridItem(.flexible(), alignment: .topLeading)], spacing: 14) {
                        ForEach(kpis(l, value: value, unit: unit, pru: pru, pl: pl, plPct: plPct, total: total)) { k in
                            VStack(alignment: .leading, spacing: 2) {
                                Text(k.label).font(.caption).foregroundStyle(Color.sec)
                                Text(k.value).font(.system(size: 16, weight: .bold).monospacedDigit()).foregroundStyle(k.color)
                                    .fixedSize(horizontal: false, vertical: true)
                                if let n = k.note { Text(n).font(.caption2).foregroundStyle(Color.sec) }
                            }
                        }
                    }
                }

                Card {
                    CardTitle(title: "Mes opérations", note: "\(txs.count)")
                    ForEach(Array(txs.enumerated()), id: \.offset) { _, t in
                        HStack(alignment: .firstTextBaseline) {
                            VStack(alignment: .leading, spacing: 1) {
                                Text(Self.typeLabel(t)).font(.subheadline.weight(.semibold))
                                Text(Fmt.date(t.d) + (t.q != 0 ? " · " + Fmt.num(abs(t.q), abs(t.q) < 1 ? 5 : 2) + (t.px > 0 ? " à " + Fmt.num(t.px, t.px < 10 ? 4 : 2) + " €" : "") : ""))
                                    .font(.caption).foregroundStyle(Color.sec)
                            }
                            Spacer()
                            let net = t.amt + t.fee + (t.type == "INTEREST_PAYMENT" || t.type == "DIVIDEND" ? t.tax : 0)
                            Text(t.amt == 0 && t.type == "FREE_RECEIPT" ? "transfert" : Fmt.signedEuros(net))
                                .font(.subheadline.bold().monospacedDigit())
                                .foregroundStyle(net > 0 ? Color.up : Color.ink)
                        }
                    }
                }

                if let tk = l.ticker, !l.isBond { CompositionCard(tk: tk) }

                if let tk = l.ticker, !l.isBond {
                    NavigationLink(value: Route.value(tk)) {
                        Label("Fiche complète : cours long, chiffres, analyse, presse", systemImage: "arrow.right.circle")
                            .font(.subheadline.weight(.semibold))
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .padding(14)
                            .background(RoundedRectangle(cornerRadius: 16).fill(Color.tintCo))
                    }
                    .buttonStyle(.plain)
                }
            }
            .padding(.horizontal, 14).padding(.bottom, 24)
        }
        .sandBackground()
        .navigationBarTitleDisplayMode(.inline)
        .refreshable { await store.refreshLive() }
        .task(id: isin) { await loadChart(l) }
    }

    /// Même source que la fiche d'une valeur : fichier du dépôt, sinon historique lu chez Yahoo depuis le téléphone.
    func loadChart(_ l: Line) async {
        guard !l.isBond, chart == nil, let tk = l.ticker else { return }
        loadingChart = true
        let f = String(tk.map { $0.isLetter || $0.isNumber ? $0 : "_" })
        if store.core.charts.contains(f) {
            chart = await Store.fetchJSON("charts/\(f).json")?.json
        }
        if chart == nil || chart?["d"].arr.isEmpty == true {
            chart = await YahooHistory.chartJSON(tk)
        }
        loadingChart = false
    }

    static func typeLabel(_ t: Tx) -> String {
        switch t.type {
        case "BUY": return "Achat"
        case "SELL": return "Vente"
        case "FREE_RECEIPT": return "Transfert entrant"
        case "INTEREST_PAYMENT": return t.amt < 0 ? "Coupon (annulation)" : "Coupon"
        case "DIVIDEND": return "Dividende"
        default: return t.type.capitalized
        }
    }

    func kpis(_ l: Line, value: Double, unit: Double, pru: Double?, pl: Double?, plPct: Double?, total: Double) -> [Kpi] {
        let dig = l.isBond ? 4 : 2
        var k: [Kpi] = [
            Kpi(label: "Ma valeur", value: Fmt.money(value, "EUR")),
            Kpi(label: "Plus-value latente", value: pl.map { Fmt.signedEuros($0) + " · " + Fmt.pct(plPct) } ?? "prix de revient inconnu",
                color: Fmt.color(pl), note: l.costFromTransfer ? "base : cours au jour du transfert" : nil),
            Kpi(label: "Mon prix moyen", value: pru.map { Fmt.num($0, dig) + " €" } ?? "–", note: l.isBond ? "par unité de nominal" : nil),
            Kpi(label: l.isBond ? "Prix actuel" : "Cours actuel", value: Fmt.num(unit, dig) + " €"),
            Kpi(label: "Quantité", value: Fmt.quantity(l)),
            Kpi(label: "Investi", value: l.cost.map { Fmt.money($0, "EUR") } ?? "–"),
            Kpi(label: "Poids dans le portefeuille", value: total > 0 ? Fmt.pct(value / total * 100).replacingOccurrences(of: "+", with: "") : "–"),
            Kpi(label: l.isBond ? "Coupons reçus (nets)" : "Dividendes reçus (nets)", value: Fmt.signedEuros(l.income), color: Fmt.color(l.income)),
        ]
        if l.isBond, let B = store.core.bonds[isin] {
            let mat = Fmt.parse(B.maturity)
            if let pct = B.refPct, let c = B.coupon, let m = mat, let y = BondMath.ytm(price: pct, coupon: c, maturity: m) {
                k.append(Kpi(label: "Rendement à l'échéance", value: Fmt.num(y, 2) + " % / an", color: .deep, note: "au prix estimé de \(Fmt.num(pct, 1)) %"))
                k.append(Kpi(label: "Rendement courant", value: Fmt.num(c / pct * 100, 2) + " %", note: "coupon ÷ prix"))
            }
            if let c = B.coupon { k.append(Kpi(label: "Coupon", value: Fmt.num(c, 2) + " % / an", note: "versé tous les six mois")) }
            k.append(Kpi(label: "Échéance", value: Fmt.date(B.maturity)))
            if let m = mat, let next = BondMath.nextCoupon(maturity: m), let c = B.coupon {
                k.append(Kpi(label: "Prochain coupon", value: Fmt.date(Fmt.isoDay.string(from: next)),
                             note: "≈ " + Fmt.num(l.q * c / 200, 2) + " " + Fmt.symbol(B.ccy) + " brut"))
            }
        }
        return k
    }
}
