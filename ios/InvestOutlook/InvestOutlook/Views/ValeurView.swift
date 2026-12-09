import SwiftUI
import Charts
import UIKit

/// Fiche d'une valeur : cours, dernière analyse, analyse complète, performances, ratios, présentation, presse.
struct ValeurView: View {
    @EnvironmentObject var store: Store
    var tk: String

    @State private var chart: JSON?
    @State private var fiche: JSON?
    @State private var span = "1A"
    @State private var selected: Date?
    @State private var copied = false

    struct Pt {
        var d: Date
        var v: Double
    }

    var points: [Pt] {
        guard let c = chart else { return [] }
        let (ds, cs): ([JSON], [JSON]) = span == "3A" ? (c["wd"].arr, c["wc"].arr) : (c["d"].arr, c["c"].arr)
        let n = ["1M": 22, "6M": 126, "1A": 252, "3A": 100_000][span] ?? 252
        var out: [Pt] = []
        for (k, d) in ds.enumerated() {
            if let date = Fmt.parse(d.str), k < cs.count, let v = cs[k].dbl { out.append(Pt(d: date, v: v)) }
        }
        return Array(out.suffix(n))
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
                if let a = a { analysisCard(a) }
                if let f = fiche, !f["notes"].isNull || !f["series10"].isNull { FullAnalysis(f: f) }
                if let q = q { perfCard(q) }
                if let r = row, !r.ratios.isEmpty { ratiosCard(r) }
                aboutCard(it)
                newsCard()
                Card {
                    CardTitle(title: "Aller plus loin")
                    Text("« Creuser avec Claude » ouvre une conversation avec la demande prête\(a != nil ? ", qui repart de la dernière analyse" : ""). Pour suivre la méthode, colle la demande dans le projet Investissement.")
                        .font(.caption).foregroundStyle(Color.sec)
                    HStack {
                        if let url = store.claudeURL(store.digPrompt(tk)) {
                            Link(destination: url) { Label("Creuser avec Claude", systemImage: "sparkles") }.buttonStyle(.borderedProminent)
                        }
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
            if store.core.charts.contains(fileName(tk)) {
                chart = await Store.fetchJSON("charts/\(fileName(tk)).json")?.json
            }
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
            } else if chart == nil && store.core.charts.contains(fileName(tk)) {
                ProgressView().frame(maxWidth: .infinity, minHeight: 120)
            }
            Picker("Période", selection: $span) {
                ForEach(["1M", "6M", "1A", "3A"], id: \.self) { Text($0).tag($0) }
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
                    NoteBox(label: "Qualité", value: a.q)
                    NoteBox(label: "Potentiel", value: a.p)
                    NoteBox(label: "Valorisation", value: a.v)
                }
            }
            if !a.verdict.isEmpty { Text(a.verdict).font(.system(size: 16, weight: .bold)) }
            Text(a.s).font(.subheadline).fixedSize(horizontal: false, vertical: true)
            Text([a.by, a.conf.map { "confiance \($0)" } ?? ""].filter { !$0.isEmpty }.joined(separator: " · "))
                .font(.caption).foregroundStyle(Color.sec)
        }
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

    func aboutCard(_ it: Item) -> some View {
        let inf = chart?["info"] ?? .null
        let facts: [(String, String)] = [
            ("Secteur", inf["industry"].str ?? inf["sector"].str ?? ""),
            ("Siège", [inf["city"].str, inf["country"].str].compactMap { $0 }.joined(separator: ", ")),
            ("Salariés", inf["employees"].dbl.map { Fmt.num($0, 0) } ?? ""),
            ("Site", (inf["web"].str ?? "").replacingOccurrences(of: "https://", with: "").replacingOccurrences(of: "www.", with: "")),
        ].filter { !$0.1.isEmpty }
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
            if !facts.isEmpty {
                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 8) {
                    ForEach(facts.indices, id: \.self) { k in KV(label: facts[k].0, value: facts[k].1) }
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
        .background(RoundedRectangle(cornerRadius: 12).fill(Color.white.opacity(0.45)))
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

    var body: some View {
        Card {
            CardTitle(title: "Analyse complète", note: [f["type"].str ?? "", Fmt.date(f["date"].str)].filter { !$0.isEmpty }.joined(separator: " · "))
            if let n = f["note_methode"].str { Text(n).font(.caption).foregroundStyle(Color.sec) }
            Drawer(title: "Structurel ou passager ?", open: true) { para(f["structurel"].str) }
            Drawer(title: "Thèse") { para(f["these"].str) }
            if !f["piliers"].arr.isEmpty {
                Drawer(title: "Les 15 piliers") {
                    ForEach(f["piliers"].arr.indices, id: \.self) { k in PillarRow(p: f["piliers"][k]) }
                }
            }
            if !f["scen12"].arr.isEmpty { Drawer(title: "Scénarios à 12 mois") { Scenarios(a: f["scen12"].arr) } }
            if !f["scen5"].arr.isEmpty { Drawer(title: "Scénarios à 5 ans") { Scenarios(a: f["scen5"].arr) } }
            if !f["calculs"].arr.isEmpty {
                Drawer(title: "Calculs faits maison") {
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
            if !f["series10"]["rows"].arr.isEmpty { Drawer(title: "Dix ans de comptes") { TenYears(s: f["series10"]) } }
            if !f["risques"].arr.isEmpty { Drawer(title: "Risques") { Bullets(items: f["risques"].strings, color: .down) } }
            Drawer(title: "Ce qui ferait changer d'avis") { para(f["changer"].str) }
            if !f["dates"].arr.isEmpty { Drawer(title: "Agenda") { Bullets(items: dated(f["dates"])) } }
            if !f["faits"].arr.isEmpty { Drawer(title: "Faits récents") { Bullets(items: dated(f["faits"])) } }
            Drawer(title: "Niveaux de cours") { para(f["niveaux"].str) }
            Drawer(title: "Dividende et accès") { para([f["dividende"].str, f["acces"].str].compactMap { $0 }.joined(separator: "\n\n")) }
            if !f["sensibilites"].obj.isEmpty {
                Drawer(title: "Sensibilités") {
                    let s = f["sensibilites"].obj.sorted { ($0.value.dbl ?? 0) > ($1.value.dbl ?? 0) }
                    ForEach(s.indices, id: \.self) { k in
                        let v = s[k].value.dbl
                        SignedBar(label: s[k].key, value: v, maxAbs: 2, text: v.map { ($0 > 0 ? "+" : "") + Fmt.num($0, 0) } ?? "–", labelWidth: 130)
                    }
                }
            }
            Drawer(title: "Histoire") { para(f["histoire"].str) }
            if !f["averifier"].arr.isEmpty { Drawer(title: "À vérifier") { Bullets(items: f["averifier"].strings) } }
            if !f["sources"].arr.isEmpty { Drawer(title: "Sources") { Bullets(items: f["sources"].strings) } }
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
                    HStack(spacing: 3) {
                        ForEach(1...5, id: \.self) { k in
                            RoundedRectangle(cornerRadius: 3).fill(note.map { Double(k) <= $0 } ?? false ? Color.deep : Color.deep.opacity(0.12))
                                .frame(width: 14, height: 8)
                        }
                    }
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            if open {
                if !p["pour"].arr.isEmpty { Text("Pour").font(.caption.bold()).foregroundStyle(Color.up); Bullets(items: p["pour"].strings, color: .up) }
                if !p["contre"].arr.isEmpty { Text("Contre").font(.caption.bold()).foregroundStyle(Color.down); Bullets(items: p["contre"].strings, color: .down) }
                Text("Note \(note.map { Fmt.num($0, 0) } ?? "non notée")/5 · confiance \(p["conf"].str ?? "–")").font(.caption2).foregroundStyle(Color.sec)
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
