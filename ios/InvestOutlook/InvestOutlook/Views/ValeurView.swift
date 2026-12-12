import SwiftUI
import Charts
import UIKit

/// Fiche d'une valeur : cours, dernière analyse, analyse complète, performances, ratios, présentation, presse.
struct ValeurView: View {
    @EnvironmentObject var store: Store
    @Environment(\.openURL) private var openURL
    var tk: String

    @State private var chart: JSON?
    @State private var fiche: JSON?
    @State private var span = "6M"
    @State private var selected: Date?
    @State private var copied = false
    @State private var loadingChart = false
    @State private var noteSheet: NoteKind?
    @State private var fullSheet = false

    struct Pt {
        var d: Date
        var v: Double
    }

    func series(_ ds: [JSON], _ cs: [JSON]) -> [Pt] {
        var out: [Pt] = []
        for (k, d) in ds.enumerated() {
            if let date = Fmt.parse(d.str), k < cs.count, let v = cs[k].dbl { out.append(Pt(d: date, v: v)) }
        }
        return out
    }

    /// 1M et 6M : clôtures quotidiennes ; 3A : hebdomadaires puis quotidiennes ; Max : mensuelles depuis la cotation.
    var points: [Pt] {
        guard let c = chart else { return [] }
        let daily = series(c["d"].arr, c["c"].arr)
        let weekly = series(c["wd"].arr, c["wc"].arr)
        switch span {
        case "1M":
            return Array(daily.suffix(22))
        case "6M":
            return Array(daily.suffix(126))
        case "3A":
            let all = weekly + daily
            guard let end = all.last?.d, let cut = Calendar.current.date(byAdding: .year, value: -3, to: end) else { return all }
            return all.filter { $0.d >= cut }
        default:
            let mx: [Pt] = c["mx"].arr.compactMap { r in
                guard let ym = r[0].str, let d = Fmt.parse(ym + "-01"), let v = r[1].dbl else { return nil }
                return Pt(d: d, v: v)
            }
            guard let last = mx.last?.d, mx.count > 12 else { return weekly + daily }
            return mx + daily.filter { $0.d > last }
        }
    }

    var body: some View {
        let it = store.item(tk)
        let q = store.quote(tk)
        let a = store.analysis(tk)
        let row = store.row(tk)
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                HStack(spacing: 12) {
                    Logo(item: it, domain: q?.web, size: 52)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(it.name).font(.system(size: 24, weight: .heavy)).foregroundStyle(Color.ink)
                        Text([it.sym, it.pays, it.etf ? "ETF" : (it.sub.isEmpty ? store.sectorName(it.cat) : it.sub)].filter { !$0.isEmpty }.joined(separator: " · "))
                            .font(.caption).foregroundStyle(Color.sec)
                    }
                    Spacer()
                    FollowMenu(tk: tk)
                }
                priceCard(q)
                CompositionCard(tk: tk)
                if let a = a { analysisCard(a) }
                if let all = store.core.analyses[tk], all.count > 1 { historyCard(all) }
                if let f = fiche, !f["notes"].isNull || !f["series10"].isNull { FullAnalysis(f: f) }
                if let q = q { perfCard(q) }
                dividendCard(q)
                if let r = row, !r.ratios.isEmpty { ratiosCard(r) }
                keyFactsCard(q)
                analystsCard(q)
                accountsCard()
                aboutCard(it)
                holdersCard()
                newsCard()
                Card {
                    CardTitle(title: "Aller plus loin")
                    Text("« Creuser avec Claude » copie la demande\(a != nil ? ", qui repart de la dernière analyse," : "") et ouvre le projet Investissement : démarre une nouvelle conversation et colle-la.")
                        .font(.caption).foregroundStyle(Color.sec)
                    HStack {
                        Button {
                            UIPasteboard.general.string = store.digPrompt(tk)
                            copied = true
                            openURL(store.claudeProjectURL)
                        } label: { Label("Creuser avec Claude", systemImage: "sparkles") }
                            .buttonStyle(.borderedProminent)
                        Button {
                            UIPasteboard.general.string = store.digPrompt(tk)
                            copied = true
                        } label: { Label(copied ? "Copiée" : "Copier la demande", systemImage: copied ? "checkmark" : "doc.on.doc") }
                            .buttonStyle(.bordered)
                    }
                }
            }
            .padding(.horizontal, 14).padding(.bottom, 24)
        }
        .sandBackground()
        .navigationBarTitleDisplayMode(.inline)
        .task(id: tk) {
            loadingChart = true
            if store.core.charts.contains(fileName(tk)) {
                chart = await Store.fetchJSON("charts/\(fileName(tk)).json")?.json
            }
            // Pas de fichier dans le dépôt (sociétés du fichier, fonds…) : historique lu chez Yahoo depuis le téléphone
            if chart == nil || chart?["d"].arr.isEmpty == true {
                chart = await YahooHistory.chartJSON(tk)
            }
            loadingChart = false
            await store.ensureLive(tk)
            if let f = store.core.fiches[tk] {
                fiche = await Store.fetchJSON("fiches/\(f).json")?.json
            }
        }
    }

    func fileName(_ tk: String) -> String {
        String(tk.map { $0.isLetter || $0.isNumber ? $0 : "_" })
    }

    // MARK: Cours

    @ViewBuilder
    func priceCard(_ q: Quote?) -> some View {
        let pts = points
        let point = selected.flatMap { s in pts.min { abs($0.d.timeIntervalSince(s)) < abs($1.d.timeIntervalSince(s)) } }
        let up = (pts.last?.v ?? 0) >= (pts.first?.v ?? 0)
        let lp = store.lastPrice(tk)
        Card {
            HStack(alignment: .firstTextBaseline, spacing: 10) {
                Text(point.map { Fmt.money($0.v, q?.cur) } ?? (lp.map { Fmt.money($0.0, $0.1) } ?? "–"))
                    .font(.system(size: 32, weight: .heavy).monospacedDigit()).foregroundStyle(Color.ink)
                if point == nil { ChangeBadge(value: store.dayChange(tk)) }
                Spacer()
            }
            Text(point.map { Fmt.date(Fmt.isoDay.string(from: $0.d)) } ?? (store.live[tk] != nil ? "en direct" : "clôture du \(Fmt.date(q?.date))"))
                .font(.caption).foregroundStyle(Color.sec)
            if pts.count > 2 {
                let lo = pts.map(\.v).min() ?? 0
                let hi = pts.map(\.v).max() ?? 1
                Chart {
                    ForEach(Array(pts.enumerated()), id: \.offset) { _, p in
                        AreaMark(x: .value("Date", p.d), yStart: .value("Bas", lo), yEnd: .value("Cours", p.v))
                            .foregroundStyle(LinearGradient(colors: [(up ? Color.up : Color.down).opacity(0.22), .clear], startPoint: .top, endPoint: .bottom))
                        LineMark(x: .value("Date", p.d), y: .value("Cours", p.v)).foregroundStyle(up ? Color.up : Color.down)
                    }
                    if let p = point { RuleMark(x: .value("Date", p.d)).foregroundStyle(Color.ink.opacity(0.4)) }
                }
                .chartYScale(domain: lo...(hi > lo ? hi : lo + 1))
                .chartYAxis { AxisMarks(position: .trailing, values: .automatic(desiredCount: 4)) }
                .chartXSelection(value: $selected)
                .frame(height: 200)
                if let f = pts.first, let l = pts.last, f.v > 0 {
                    Text("\(Fmt.pct((l.v / f.v - 1) * 100)) sur la période").font(.caption.bold()).foregroundStyle(Fmt.color(l.v - f.v))
                }
            } else if loadingChart {
                ProgressView().frame(maxWidth: .infinity, minHeight: 120)
            } else {
                Text("Pas d'historique de cours disponible pour cette valeur.").font(.caption).foregroundStyle(Color.sec)
            }
            Picker("Période", selection: $span) {
                ForEach(["1M", "6M", "3A", "Max"], id: \.self) { Text($0).tag($0) }
            }
            .pickerStyle(.segmented)
        }
    }

    // MARK: Analyse

    func analysisCard(_ a: Analysis) -> some View {
        Card(tint: .tintCo) {
            CardTitle(title: "Dernière analyse", note: Fmt.date(a.d))
            if a.hasNotes {
                HStack(spacing: 8) {
                    ForEach(NoteKind.allCases) { k in
                        Button { noteSheet = k } label: { NoteBox(label: k.label, value: k.value(a)) }
                            .buttonStyle(.plain)
                    }
                }
                Text("Touchez une note pour voir comment elle se construit.").font(.caption2).foregroundStyle(Color.sec)
            }
            if !a.verdict.isEmpty { Text(a.verdict).font(.system(size: 16, weight: .bold)) }
            Text(a.s).font(.subheadline).fixedSize(horizontal: false, vertical: true)
            Text([a.by, a.conf.map { "confiance \($0)" } ?? ""].filter { !$0.isEmpty }.joined(separator: " · "))
                .font(.caption).foregroundStyle(Color.sec)
            if fiche?["notes"].isNull == false {
                Button { fullSheet = true } label: {
                    HStack {
                        Text("Lire l'analyse complète").font(.subheadline.bold())
                        Spacer()
                        Image(systemName: "chevron.right")
                    }
                    .foregroundStyle(Color.deep)
                    .padding(.vertical, 10).padding(.horizontal, 12)
                    .background(RoundedRectangle(cornerRadius: 12).fill(Color.white.opacity(0.5)))
                }
                .buttonStyle(.plain)
            }
        }
        .sheet(item: $noteSheet) { k in
            NavigationStack { NoteDetailView(kind: k, a: a, f: fiche) }
        }
        .sheet(isPresented: $fullSheet) {
            if let f = fiche {
                NavigationStack { FullAnalysisSheet(title: "Analyse complète · " + Fmt.date(f["date"].str), f: f) }
            }
        }
    }

    /// Historique : toutes les analyses gardées, la plus récente en haut, avec l'écart de notes et ce qui a changé.
    func historyCard(_ all: [Analysis]) -> some View {
        Card {
            CardTitle(title: "Historique des analyses", note: "\(all.count) analyses")
            ForEach(all.indices, id: \.self) { k in
                let a = all[k]
                let prev: Analysis? = k + 1 < all.count ? all[k + 1] : nil
                let prevNoted: Analysis? = all.dropFirst(k + 1).first { $0.hasNotes }
                VStack(alignment: .leading, spacing: 5) {
                    Text(historyHead(a, prev)).font(.caption).foregroundStyle(Color.sec)
                    if !a.verdict.isEmpty {
                        Text(a.verdict).font(.subheadline.bold()).fixedSize(horizontal: false, vertical: true)
                    }
                    if a.hasNotes {
                        Text(historyNotes(a, prevNoted)).font(.subheadline.monospacedDigit()).foregroundStyle(Color.deep)
                            .fixedSize(horizontal: false, vertical: true)
                    } else {
                        Text("Analyse sans notes sur 100.").font(.caption).foregroundStyle(Color.sec)
                    }
                    if prev == nil {
                        Text("Première analyse de la valeur.").font(.caption).foregroundStyle(Color.sec)
                    } else {
                        Text("Ce qui a changé").font(.caption.bold()).foregroundStyle(Color.sec)
                        Text(a.chg.isEmpty ? "Non renseigné pour cette analyse." : a.chg)
                            .font(.subheadline).fixedSize(horizontal: false, vertical: true)
                        let pc = historyPillars(a, prevNoted)
                        if !pc.isEmpty { Text("Piliers : " + pc).font(.caption).foregroundStyle(Color.sec).fixedSize(horizontal: false, vertical: true) }
                    }
                    Drawer(title: "Résumé de cette analyse") {
                        Text(a.s).font(.subheadline).fixedSize(horizontal: false, vertical: true)
                    }
                }
                .padding(.vertical, 4)
                if k < all.count - 1 { Divider() }
            }
        }
    }

    func historyType(_ a: Analysis) -> String {
        if !a.type.isEmpty { return a.type }
        if a.by.contains("rapide") { return "rapide" }
        if a.by.contains("complète") { return "complète" }
        return "analyse"
    }

    func historyHead(_ a: Analysis, _ prev: Analysis?) -> String {
        var parts = [Fmt.date(a.d), historyType(a)]
        if let c = a.cours {
            var t = "cours " + Fmt.num(c, 2)
            if let pc = prev?.cours, pc > 0 { t += " (" + Fmt.pct((c / pc - 1) * 100) + ")" }
            parts.append(t)
        }
        return parts.joined(separator: " · ")
    }

    func historyNotes(_ a: Analysis, _ prev: Analysis?) -> String {
        func one(_ label: String, _ v: Double?, _ p: Double?) -> String? {
            guard let v = v else { return nil }
            var t = label + " " + String(Int(v.rounded()))
            if let p = p, Int(p.rounded()) != Int(v.rounded()) {
                let d = Int(v.rounded()) - Int(p.rounded())
                t += " (" + (d > 0 ? "+" : "−") + String(abs(d)) + ")"
            }
            return t
        }
        var line = [one("Qualité", a.q, prev?.q), one("Potentiel", a.p, prev?.p), one("Valorisation", a.v, prev?.v)]
            .compactMap { $0 }.joined(separator: " · ")
        if let p = prev, (historyType(p) == "rapide") != (historyType(a) == "rapide") {
            line += "\nÉcarts à lire avec prudence : une passe rapide ne se compare pas directement à une analyse complète."
        }
        return line
    }

    func historyPillars(_ a: Analysis, _ prev: Analysis?) -> String {
        guard let p = prev, !a.pil.isEmpty, !p.pil.isEmpty else { return "" }
        func f(_ x: Double) -> String { Fmt.num(x, x == x.rounded() ? 0 : 1) }
        var out: [String] = []
        for k in a.pil.keys.sorted() {
            guard let x = a.pil[k] else { continue }
            if let y = p.pil[k] {
                if x != y { out.append(k + " : " + f(y) + " → " + f(x)) }
            } else {
                out.append(k + " noté " + f(x))
            }
        }
        return out.joined(separator: " · ")
    }

    func perfCard(_ q: Quote) -> some View {
        let per = [("1 J", "d1"), ("1 S", "w1"), ("1 M", "m1"), ("Janv.", "ytd"), ("1 A", "y1"), ("5 A", "y5")]
        let mx = max(10, per.compactMap { q.perf[$0.1].map { abs($0) } }.max() ?? 10)
        return Card {
            CardTitle(title: "Performances")
            ForEach(per.indices, id: \.self) { k in
                SignedBar(label: per[k].0, value: q.perf[per[k].1], maxAbs: mx, text: Fmt.pct(q.perf[per[k].1]))
            }
            Divider()
            HStack {
                KV(label: "Capitalisation", value: Fmt.big(q.mc, q.mcur))
                KV(label: "PER 12 mois", value: Fmt.num(q.pe, 1))
                KV(label: "PER prévu", value: Fmt.num(q.fpe, 1))
            }
            if let lo = q.lo, let hi = q.hi, hi > lo, let l = q.last {
                GeometryReader { g in
                    ZStack(alignment: .leading) {
                        Capsule().fill(LinearGradient(colors: [Color.down.opacity(0.35), Color.flat.opacity(0.3), Color.up.opacity(0.4)], startPoint: .leading, endPoint: .trailing)).frame(height: 6)
                        RoundedRectangle(cornerRadius: 2).fill(Color.ink).frame(width: 4, height: 16)
                            .offset(x: CGFloat(max(0, min(1, (l - lo) / (hi - lo)))) * (g.size.width - 4))
                    }
                }
                .frame(height: 16)
                HStack {
                    Text("Bas 52 sem. \(Fmt.money(lo, q.cur))")
                    Spacer()
                    Text("Haut \(Fmt.money(hi, q.cur))")
                }
                .font(.caption2).foregroundStyle(Color.sec)
            }
            Text("Cours et PER : Yahoo, à recouper avec nos calculs.").font(.caption2).foregroundStyle(Color.sec)
        }
    }

    func ratiosCard(_ r: FRow) -> some View {
        let labels: [(String, String, String)] = [("pe", "PER", "x"), ("ev_ebit", "VE / EBIT", "x"), ("fcf_y", "Rendement FCF", "%"),
                                                  ("nd_ebitda", "Dette nette / EBITDA", "x"), ("mb", "Marge brute", "%"), ("mop", "Marge opé.", "%"),
                                                  ("roic", "ROIC", "%"), ("g1", "Croissance 1 an", "%"), ("g3", "Croissance 3 ans/an", "%"),
                                                  ("pe_med10", "PER médian 10 ans", "x"), ("dd", "Écart au plus haut", "%")]
        let shown = labels.filter { r.ratios[$0.0] != nil }
        return Card(tint: .tintFx) {
            CardTitle(title: "Nos ratios", note: "comptes déposés à la SEC")
            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 8) {
                ForEach(shown.indices, id: \.self) { k in
                    let x = r.ratios[shown[k].0]
                    KV(label: shown[k].1, value: shown[k].2 == "%" ? Fmt.num(x, 1) + " %" : Fmt.num(x, 1))
                }
            }
            if let w = r.why { Text("Radar : \(w)").font(.caption).foregroundStyle(Color.sec) }
            if !r.classes.isEmpty {
                Text("Classes provisoires : " + r.classes.joined(separator: ", ")).font(.caption2).foregroundStyle(Color.sec)
            }
        }
    }

    // MARK: Présentation et presse

    var info: JSON { chart?["info"] ?? .null }

    static func tsDate(_ x: Double?, ms: Bool = false) -> String? {
        guard let x = x, x > 0 else { return nil }
        let d = Date(timeIntervalSince1970: ms ? x / 1000 : x)
        return Fmt.date(Fmt.isoDay.string(from: d))
    }

    // MARK: Dividendes (calculés par nous sur les versements relevés ; part du bénéfice : Yahoo)

    struct DivStats {
        var dv: [(ym: String, v: Double)] = []
        var ttm: Double = 0
        var yld: Double?
        var byYear: [Int: Double] = [:]
        var years: [Int] = []
        var cagr: Double?
        var thisYear = 0
    }

    func divStats(_ q: Quote?) -> DivStats {
        var st = DivStats()
        st.dv = (chart?["dv"].arr ?? []).compactMap { r in
            guard let ym = r[0].str, let v = r[1].dbl, v > 0 else { return nil }
            return (ym: ym, v: v)
        }
        let now = Date()
        let cut = String(Fmt.isoDay.string(from: Calendar.current.date(byAdding: .month, value: -12, to: now) ?? now).prefix(7))
        st.ttm = st.dv.filter { $0.ym > cut }.reduce(0) { $0 + $1.v }
        let price = q?.last ?? store.lastPrice(tk)?.0
        if st.ttm > 0, let p = price, p > 0 { st.yld = st.ttm / p * 100 }
        st.thisYear = Calendar.current.component(.year, from: now)
        for d in st.dv {
            if let y = Int(d.ym.prefix(4)) { st.byYear[y, default: 0] += d.v }
        }
        st.years = st.byYear.keys.sorted().filter { $0 >= st.thisYear - 10 }
        let full = st.years.filter { $0 < st.thisYear }
        if let l = full.last, full.contains(l - 5), let a = st.byYear[l - 5], let b = st.byYear[l], a > 0, b > 0 {
            st.cagr = (pow(b / a, 1.0 / 5.0) - 1) * 100
        }
        return st
    }

    @ViewBuilder
    func dividendCard(_ q: Quote?) -> some View {
        let st = divStats(q)
        let dv = st.dv
        let ttm = st.ttm
        let yld = st.yld
        let byYear = st.byYear
        let years = st.years
        let cagr = st.cagr
        let thisYear = st.thisYear
        let collected = chart?["lat"].str != nil
        let payout = info["payout"].dbl
        let exdiv = Self.tsDate(info["exdiv"].dbl)
        if chart != nil && (!dv.isEmpty || collected || payout != nil) {
            let cur = q?.cur
            Card(tint: .tintFx) {
                CardTitle(title: "Dividende", note: "calculé sur les versements")
                if dv.isEmpty {
                    Text(collected ? "Aucun dividende versé dans l'historique de cotation." : "Historique des versements en cours de collecte (prochains passages du soir).")
                        .font(.subheadline).foregroundStyle(Color.sec)
                } else {
                    LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 8) {
                        KV(label: "Rendement sur 12 mois", value: yld.map { Fmt.num($0, 2) + " %" } ?? "–")
                        KV(label: "Versé sur 12 mois", value: Fmt.money(ttm, cur))
                        KV(label: "Dernier versement", value: "\(Fmt.money(dv.last?.v, cur)) · \(Fmt.date(dv.last?.ym))")
                        KV(label: "Croissance sur 5 ans", value: cagr.map { Fmt.pct($0) + "/an" } ?? "–")
                        if let p = payout { KV(label: "Part du bénéfice (Yahoo)", value: Fmt.num(p * 100, 0) + " %") }
                        if let e = exdiv { KV(label: "Détachement (Yahoo)", value: e) }
                    }
                    if years.count > 1 {
                        Chart {
                            ForEach(years, id: \.self) { y in
                                BarMark(x: .value("Année", String(y)), y: .value("Dividende", byYear[y] ?? 0))
                                    .foregroundStyle(y == thisYear ? Color.deep2.opacity(0.45) : Color.deep2)
                                    .annotation(position: .top) {
                                        Text(Fmt.num(byYear[y], (byYear[y] ?? 0) >= 10 ? 0 : 2)).font(.system(size: 9, weight: .semibold))
                                    }
                            }
                        }
                        .chartYAxis(.hidden)
                        .frame(height: 130)
                        Text("Dividende par action et par année, en \(Fmt.symbol(cur)) ; \(thisYear) en cours.").font(.caption2).foregroundStyle(Color.sec)
                    }
                }
            }
        }
    }

    // MARK: Chiffres de la société (Yahoo, d'après les comptes publiés ; à recouper avec nos calculs)

    @ViewBuilder
    func keyFactsCard(_ q: Quote?) -> some View {
        let fc = info["fcur"].str ?? q?.cur
        let pctv: (String) -> String? = { k in self.info[k].dbl.map { Fmt.num($0 * 100, 1) + " %" } }
        let rows: [(String, String?)] = [
            ("Chiffre d'affaires 12 mois", info["rev"].dbl.map { Fmt.big($0, fc) }),
            ("Croissance du CA", pctv("revg")),
            ("Marge opérationnelle", pctv("opm")),
            ("Marge nette", pctv("margin")),
            ("Rentabilité des fonds propres", pctv("roe")),
            ("Cash-flow libre", info["fcf"].dbl.map { Fmt.big($0, fc) }),
            ("Dette totale", info["debt"].dbl.map { Fmt.big($0, fc) }),
            ("Trésorerie", info["cash"].dbl.map { Fmt.big($0, fc) }),
            ("BPA 12 mois", info["eps"].dbl.map { Fmt.num($0, 2) }),
            ("BPA prévu", info["feps"].dbl.map { Fmt.num($0, 2) }),
            ("Cours / fonds propres", info["pb"].dbl.map { Fmt.num($0, 1) }),
            ("Bêta (volatilité vs marché)", info["beta"].dbl.map { Fmt.num($0, 2) }),
        ]
        let shown = rows.filter { $0.1 != nil }
        if !shown.isEmpty {
            Card {
                CardTitle(title: "Chiffres de la société", note: "Yahoo · à recouper")
                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 8) {
                    ForEach(shown.indices, id: \.self) { k in KV(label: shown[k].0, value: shown[k].1 ?? "–") }
                }
                if let n = Self.tsDate(info["nextres"].dbl) {
                    Text("Prochaine publication de résultats : \(n)").font(.subheadline.weight(.semibold)).foregroundStyle(Color.deep)
                }
            }
        }
    }

    @ViewBuilder
    func analystsCard(_ q: Quote?) -> some View {
        if let t = info["target"].dbl, t > 0 {
            let last = q?.last ?? store.lastPrice(tk)?.0
            let up: Double? = last.flatMap { $0 > 0 ? (t / $0 - 1) * 100 : nil }
            let reco = ["strong_buy": "achat fort", "buy": "achat", "hold": "conserver", "underperform": "sous-pondérer", "sell": "vente", "strong_sell": "vente forte"]
            Card(tint: .tintCal) {
                CardTitle(title: "Objectifs des analystes", note: info["nan"].dbl.map { "\(Int($0)) analystes" })
                HStack(alignment: .firstTextBaseline) {
                    Text(Fmt.money(t, q?.cur)).font(.system(size: 24, weight: .heavy).monospacedDigit())
                    if let u = up { Text(Fmt.pct(u) + " vs cours").font(.subheadline.bold()).foregroundStyle(Fmt.color(u)) }
                }
                HStack {
                    KV(label: "Le plus bas", value: Fmt.money(info["tlow"].dbl, q?.cur))
                    KV(label: "Le plus haut", value: Fmt.money(info["thigh"].dbl, q?.cur))
                    KV(label: "Consensus", value: reco[info["reco"].str ?? ""] ?? (info["reco"].str ?? "–"))
                }
                Text("Moyenne des objectifs à 12 mois publiés (Yahoo). Un repère de sentiment, pas une valorisation : à confronter à nos calculs.")
                    .font(.caption2).foregroundStyle(Color.sec)
            }
        }
    }

    @ViewBuilder
    func accountsCard() -> some View {
        let fin: [(y: Int, rev: Double, ni: Double?)] = info["fin"].arr.compactMap { r in
            guard let y = r["y"].dbl, let rev = r["rev"].dbl else { return nil }
            return (y: Int(y), rev: rev, ni: r["ni"].dbl)
        }
        if fin.count >= 2 && chart?.isNull == false {
            let fc = info["fcur"].str
            Card {
                CardTitle(title: "Comptes annuels", note: "CA en barres · résultat net au-dessus")
                Chart {
                    ForEach(fin.indices, id: \.self) { k in
                        BarMark(x: .value("Exercice", String(fin[k].y)), y: .value("CA", fin[k].rev / 1e9))
                            .foregroundStyle(Color.deep2)
                            .annotation(position: .top) {
                                Text(fin[k].ni.map { Fmt.num($0 / 1e9, 1) } ?? "").font(.system(size: 9, weight: .semibold))
                                    .foregroundStyle((fin[k].ni ?? 0) < 0 ? Color.down : Color.ink)
                            }
                    }
                }
                .chartYAxis { AxisMarks(position: .trailing) }
                .frame(height: 150)
                Text("En milliards de \(Fmt.symbol(fc)), exercices publiés (Yahoo).").font(.caption2).foregroundStyle(Color.sec)
            }
        }
    }

    @ViewBuilder
    func holdersCard() -> some View {
        let h: [(n: String, p: Double)] = info["holders"].arr.compactMap { r in
            guard let n = r["n"].str, let p = r["p"].dbl else { return nil }
            return (n: n, p: p)
        }
        let ins = info["ins"].dbl
        let inst = info["inst"].dbl
        if !h.isEmpty || ins != nil || inst != nil {
            Card {
                CardTitle(title: "Qui détient la société", note: "Yahoo")
                HStack {
                    if let i = inst { KV(label: "Institutionnels", value: Fmt.num(i * 100, 1) + " %") }
                    if let i = ins { KV(label: "Dirigeants et initiés", value: Fmt.num(i * 100, 1) + " %") }
                }
                let mx = h.map(\.p).max() ?? 1
                ForEach(h.indices, id: \.self) { k in
                    HStack(spacing: 8) {
                        Text(h[k].n).font(.caption).lineLimit(1).frame(maxWidth: .infinity, alignment: .leading)
                        GeometryReader { g in
                            RoundedRectangle(cornerRadius: 3).fill(Color.deep2).frame(width: g.size.width * CGFloat(h[k].p / mx))
                        }
                        .frame(width: 80, height: 8)
                        Text(Fmt.num(h[k].p * 100, 1) + " %").font(.caption.bold().monospacedDigit()).frame(width: 50, alignment: .trailing)
                    }
                }
                if !h.isEmpty { Text("Principaux détenteurs institutionnels déclarés (13F pour les valeurs américaines).").font(.caption2).foregroundStyle(Color.sec) }
            }
        }
    }

    func aboutCard(_ it: Item) -> some View {
        let inf = info
        var facts: [(String, String)] = [
            ("Secteur", inf["industry"].str ?? inf["sector"].str ?? ""),
            ("Siège", [inf["city"].str, inf["country"].str].compactMap { $0 }.joined(separator: ", ")),
            ("Salariés", inf["employees"].dbl.map { Fmt.num($0, 0) } ?? ""),
            ("Fondée en", inf["founded"].dbl.map { String(Int($0)) } ?? ""),
            ("Cotée depuis", Self.tsDate(inf["ipo"].dbl, ms: true) ?? ""),
            ("Direction", inf["ceo"].str ?? ""),
            ("Immatriculation", inf["inc"].str ?? ""),
            ("Site", (inf["web"].str ?? "").replacingOccurrences(of: "https://", with: "").replacingOccurrences(of: "www.", with: "")),
        ]
        if let r = inf["renamed"]["from"].str, let y = inf["renamed"]["y"].dbl {
            facts.append(("Ancien nom", "\(r) (jusqu'en \(Int(y)))"))
        }
        let former = inf["former"].arr.compactMap { f in f["n"].str.map { "\($0) (\(f["from"].str ?? "")–\(f["to"].str ?? ""))" } }
        if !former.isEmpty { facts.append(("Anciens noms (SEC)", former.prefix(3).joined(separator: " ; "))) }
        let shown = facts.filter { !$0.1.isEmpty }
        return Card {
            CardTitle(title: "En bref")
            if let d = it.desc {
                Text(d).font(.subheadline)
            } else if let s = inf["sum"].str {
                Text(s.count > 700 ? String(s.prefix(700)) + "…" : s).font(.subheadline)
                Text("Présentation en anglais d'après les documents de la société.").font(.caption2).foregroundStyle(Color.sec)
            } else {
                Text("Pas de description disponible.").font(.caption).foregroundStyle(Color.sec)
            }
            if !shown.isEmpty {
                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 8) {
                    ForEach(shown.indices, id: \.self) { k in KV(label: shown[k].0, value: shown[k].1) }
                }
            }
        }
    }

    @ViewBuilder
    func newsCard() -> some View {
        let fromChart: [NewsItem] = (chart?["news"].arr ?? []).prefix(8).compactMap { n in
            guard let u = n["u"].str, let t = n["t"].str else { return nil }
            return NewsItem(ticker: tk, date: n["d"].str ?? "", kind: "Presse", title: t, source: n["s"].str ?? "", url: u, tone: "flat", top: false)
        }
        let own = store.core.news.filter { $0.ticker == tk }
        let all = Array((own + fromChart).prefix(10))
        if !all.isEmpty {
            Card(tint: .tintNews) {
                CardTitle(title: "Dans la presse")
                ForEach(all.indices, id: \.self) { k in NewsRow(n: all[k], big: false) }
            }
        }
    }
}

struct KV: View {
    var label: String
    var value: String
    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(label).font(.caption2).foregroundStyle(Color.sec).lineLimit(1)
            Text(value).font(.system(size: 15, weight: .bold).monospacedDigit()).foregroundStyle(Color.ink).lineLimit(1)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(9)
        .background(RoundedRectangle(cornerRadius: 12).fill(Color.cardBg))
    }
}

struct NoteBox: View {
    var label: String
    var value: Double?
    var body: some View {
        let c = Fmt.noteColor(value)
        VStack(spacing: 2) {
            Text(value.map { String(Int($0.rounded())) } ?? "–").font(.system(size: 26, weight: .heavy).monospacedDigit())
            Text(label.uppercased()).font(.system(size: 10, weight: .semibold)).kerning(0.5)
        }
        .foregroundStyle(c.1)
        .frame(maxWidth: .infinity).padding(.vertical, 10)
        .background(RoundedRectangle(cornerRadius: 16).fill(c.0))
    }
}

/// Bouton étoile : ajouter la valeur à une ou plusieurs listes.
struct FollowMenu: View {
    @EnvironmentObject var store: Store
    var tk: String
    @State private var newList = false
    @State private var name = ""

    var body: some View {
        let on = store.followedSet.contains(tk)
        Menu {
            ForEach(store.lists) { l in
                Button { store.toggle(l.id, tk) } label: {
                    Label(l.name, systemImage: store.isIn(l.id, tk) ? "checkmark.circle.fill" : "circle")
                }
            }
            Divider()
            Button { newList = true } label: { Label("Nouvelle liste…", systemImage: "plus") }
        } label: {
            Image(systemName: on ? "star.fill" : "star")
                .font(.title3).foregroundStyle(on ? Color.deep : Color.sec)
                .frame(width: 44, height: 44)
                .background(Circle().fill(Color.cardBg))
                .overlay(Circle().stroke(Color.rule))
        }
        .alert("Nouvelle liste", isPresented: $newList) {
            TextField("Nom de la liste", text: $name)
            Button("Créer") {
                let n = name.trimmingCharacters(in: .whitespaces)
                if !n.isEmpty { store.toggle(store.addList(n), tk) }
                name = ""
            }
            Button("Annuler", role: .cancel) { name = "" }
        }
    }
}

/// Analyse complète (docs/fiches/<valeur>.json) rangée en tiroirs.
struct FullAnalysis: View {
    var f: JSON
    /// Plein écran : tous les tiroirs ouverts.
    var openAll: Bool = false

    var body: some View {
        Card {
            CardTitle(title: "Analyse complète", note: [f["type"].str ?? "", Fmt.date(f["date"].str)].filter { !$0.isEmpty }.joined(separator: " · "))
            if let n = f["note_methode"].str { Text(n).font(.caption).foregroundStyle(Color.sec) }
            if let n = f["complement"].str { Text(n).font(.caption).foregroundStyle(Color.sec).fixedSize(horizontal: false, vertical: true) }
            Drawer(title: "Structurel ou passager ?", open: true) { para(f["structurel"].str) }
            Drawer(title: "Thèse", open: openAll) { para(f["these"].str) }
            if !f["piliers"].arr.isEmpty {
                Drawer(title: "Les 15 piliers", open: openAll) {
                    ForEach(f["piliers"].arr.indices, id: \.self) { k in PillarRow(p: f["piliers"][k]) }
                }
            }
            if !f["scen12"].arr.isEmpty { Drawer(title: "Scénarios à 12 mois", open: openAll) { Scenarios(a: f["scen12"].arr) } }
            if !f["scen5"].arr.isEmpty { Drawer(title: "Scénarios à 5 ans", open: openAll) { Scenarios(a: f["scen5"].arr) } }
            if !f["calculs"].arr.isEmpty {
                Drawer(title: "Calculs faits maison", open: openAll) {
                    ForEach(f["calculs"].arr.indices, id: \.self) { k in
                        let c = f["calculs"][k]
                        VStack(alignment: .leading, spacing: 2) {
                            HStack(alignment: .firstTextBaseline) {
                                Text(c[0].str ?? "").font(.subheadline.bold())
                                Spacer()
                                Text(c[1].str ?? "").font(.subheadline.bold().monospacedDigit()).foregroundStyle(Color.deep)
                            }
                            if let d = c[2].str { Text(d).font(.caption).foregroundStyle(Color.sec) }
                        }
                        .padding(.vertical, 3)
                    }
                }
            }
            if !f["series10"]["rows"].arr.isEmpty { Drawer(title: "Dix ans de comptes", open: openAll) { TenYears(s: f["series10"]) } }
            if !f["risques"].arr.isEmpty { Drawer(title: "Risques", open: openAll) { Bullets(items: f["risques"].strings, color: .down) } }
            Drawer(title: "Ce qui ferait changer d'avis", open: openAll) { para(f["changer"].str) }
            if !f["dates"].arr.isEmpty { Drawer(title: "Agenda", open: openAll) { Bullets(items: dated(f["dates"])) } }
            if !f["faits"].arr.isEmpty { Drawer(title: "Faits récents", open: openAll) { Bullets(items: dated(f["faits"])) } }
            Drawer(title: "Niveaux de cours", open: openAll) { para(f["niveaux"].str) }
            Drawer(title: "Dividende et accès", open: openAll) { para([f["dividende"].str, f["acces"].str].compactMap { $0 }.joined(separator: "\n\n")) }
            if !f["sensibilites"].obj.isEmpty {
                Drawer(title: "Sensibilités", open: openAll) {
                    let s = f["sensibilites"].obj.sorted { ($0.value.dbl ?? 0) > ($1.value.dbl ?? 0) }
                    ForEach(s.indices, id: \.self) { k in
                        let v = s[k].value.dbl
                        SignedBar(label: s[k].key, value: v, maxAbs: 2, text: v.map { ($0 > 0 ? "+" : "") + Fmt.num($0, 0) } ?? "–", labelWidth: 130)
                    }
                }
            }
            Drawer(title: "Histoire", open: openAll) { para(f["histoire"].str) }
            if !f["averifier"].arr.isEmpty { Drawer(title: "À vérifier", open: openAll) { Bullets(items: f["averifier"].strings) } }
            if !f["sources"].arr.isEmpty { Drawer(title: "Sources", open: openAll) { Bullets(items: f["sources"].strings) } }
        }
    }

    func dated(_ j: JSON) -> [String] {
        j.arr.map { "\(Fmt.date($0["d"].str)) · \($0["t"].str ?? "")" }
    }

    @ViewBuilder
    func para(_ s: String?) -> some View {
        if let s = s, !s.isEmpty {
            Text(s).font(.subheadline).fixedSize(horizontal: false, vertical: true)
        } else {
            Text("Non renseigné.").font(.caption).foregroundStyle(Color.sec)
        }
    }
}

struct Drawer<Content: View>: View {
    var title: String
    @State var open: Bool
    let content: Content

    init(title: String, open: Bool = false, @ViewBuilder content: () -> Content) {
        self.title = title
        self._open = State(initialValue: open)
        self.content = content()
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Divider()
            Button {
                withAnimation(.easeInOut(duration: 0.2)) { open.toggle() }
            } label: {
                HStack {
                    Text(title).font(.system(size: 15, weight: .semibold)).foregroundStyle(Color.ink)
                    Spacer()
                    Image(systemName: "chevron.down").rotationEffect(.degrees(open ? 180 : 0)).foregroundStyle(Color.sec)
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            if open { VStack(alignment: .leading, spacing: 8) { content } }
        }
    }
}

struct PillarRow: View {
    var p: JSON
    @State private var open = false

    var body: some View {
        let note = p["note"].dbl
        VStack(alignment: .leading, spacing: 6) {
            Button { open.toggle() } label: {
                HStack {
                    Text(p["nom"].str ?? "").font(.subheadline).foregroundStyle(Color.ink).multilineTextAlignment(.leading)
                    Spacer()
                    NoteDots(note: note)
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            if open {
                if !p["pour"].arr.isEmpty { Text("Pour").font(.caption.bold()).foregroundStyle(Color.up); Bullets(items: p["pour"].strings, color: .up) }
                if !p["contre"].arr.isEmpty { Text("Contre").font(.caption.bold()).foregroundStyle(Color.down); Bullets(items: p["contre"].strings, color: .down) }
                Text("Note \(Fmt.note5(note))\(note == nil ? "" : "/5") · confiance \(p["conf"].str ?? "–")").font(.caption2).foregroundStyle(Color.sec)
            }
        }
        .padding(.vertical, 2)
    }
}

struct Scenarios: View {
    var a: [JSON]
    var body: some View {
        ForEach(a.indices, id: \.self) { k in
            let s = a[k]
            let name = s["n"].str ?? ""
            let p = s["p"].dbl ?? 0
            let low = name.lowercased()
            let col: Color = low.contains("favor") && !low.contains("défav") ? .up : (low.contains("défav") || low.contains("baiss") ? .down : .deep2)
            VStack(alignment: .leading, spacing: 4) {
                HStack {
                    Text(name).font(.subheadline.bold())
                    Spacer()
                    Text(Fmt.num(p, 0) + " %").font(.subheadline.bold().monospacedDigit())
                }
                GeometryReader { g in
                    ZStack(alignment: .leading) {
                        Capsule().fill(Color.deep.opacity(0.08))
                        Capsule().fill(col).frame(width: g.size.width * min(1, p / 100))
                    }
                }
                .frame(height: 7)
                Text(s["t"].str ?? "").font(.caption).fixedSize(horizontal: false, vertical: true)
            }
            .padding(.vertical, 3)
        }
    }
}

/// Dix ans de comptes : chiffre d'affaires en barres, marge opérationnelle au-dessus.
struct TenYears: View {
    var s: JSON
    var body: some View {
        let rows = s["rows"].arr
        let unit = s["unit"].str ?? ""
        VStack(alignment: .leading, spacing: 6) {
            Text("Chiffre d'affaires (\(unit)) · marge opérationnelle en %").font(.caption).foregroundStyle(Color.sec)
            Chart {
                ForEach(rows.indices, id: \.self) { k in
                    let r = rows[k]
                    if let ca = r["ca"].dbl {
                        BarMark(x: .value("Année", r["y"].str ?? ""), y: .value("CA", ca))
                            .foregroundStyle(Color.deep2)
                            .annotation(position: .top) {
                                Text(r["mop"].dbl.map { Fmt.num($0, 0) } ?? "").font(.system(size: 9, weight: .semibold)).foregroundStyle(Color.ink)
                            }
                    }
                }
            }
            .chartYAxis(.hidden)
            .frame(height: 150)
            if let n = s["note"].str { Text(n).font(.caption2).foregroundStyle(Color.sec) }
        }
    }
}
