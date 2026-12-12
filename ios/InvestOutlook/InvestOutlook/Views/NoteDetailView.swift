import SwiftUI

/// Les trois notes sur 100 et leur construction (méthode Invest Outlook, référentiel des 15 piliers).
enum NoteKind: String, Identifiable, CaseIterable {
    case q, p, v
    var id: String { rawValue }

    var label: String {
        switch self {
        case .q: return "Qualité"
        case .p: return "Potentiel"
        case .v: return "Valorisation"
        }
    }

    /// Ce que la note mesure, en une phrase.
    var question: String {
        switch self {
        case .q: return "La société est-elle solide et bien gérée, indépendamment du prix ?"
        case .p: return "Que peut-elle devenir à 1 an et à 5 ans ?"
        case .v: return "Le prix d'aujourd'hui rémunère-t-il les risques ?"
        }
    }

    /// Pondérations sur 100 (methode/04-referentiel-15-piliers.md).
    var weights: [(String, Double)] {
        switch self {
        case .q: return [("02", 12), ("04", 16), ("05", 16), ("06", 8), ("07", 10), ("08", 12), ("09", 12), ("10", 8), ("12", 6)]
        case .p: return [("03", 30), ("11", 25), ("13", 15), ("15", 30)]
        case .v: return [("14", 70), ("13", 30)]
        }
    }

    func value(_ a: Analysis) -> Double? {
        switch self {
        case .q: return a.q
        case .p: return a.p
        case .v: return a.v
        }
    }

    static let pillarNames: [String: String] = [
        "02": "Positionnement stratégique", "03": "Marchés et expositions", "04": "Avantage concurrentiel",
        "05": "Modèle économique", "06": "Management et gouvernance", "07": "Qualité de la croissance",
        "08": "Performance opérationnelle", "09": "Santé financière et comptable", "10": "Allocation du capital",
        "11": "Innovation et technologie", "12": "Risques et résilience", "13": "Marché financier",
        "14": "Valorisation", "15": "Scénarios et décision",
    ]
}

extension Fmt {
    /// Note d'un pilier sur 5 : « 4 » ou « 4,5 ».
    static func note5(_ x: Double?) -> String {
        guard let x = x else { return "non notée" }
        return num(x, x == x.rounded() ? 0 : 1)
    }
}

/// Cinq cases, demi-case comprise (4,5 = quatre pleines et une à moitié).
struct NoteDots: View {
    var note: Double?
    var body: some View {
        HStack(spacing: 3) {
            ForEach(1...5, id: \.self) { k in
                let fill = max(0, min(1, (note ?? 0) - Double(k - 1)))
                GeometryReader { g in
                    ZStack(alignment: .leading) {
                        RoundedRectangle(cornerRadius: 3).fill(Color.deep.opacity(0.12))
                        RoundedRectangle(cornerRadius: 3).fill(Color.deep).frame(width: g.size.width * fill)
                    }
                }
                .frame(width: 14, height: 8)
            }
        }
    }
}

/// Détail d'une note : pilier par pilier, ce qu'il apporte, pourquoi, et ce qui limite la confiance.
struct NoteDetailView: View {
    @Environment(\.dismiss) private var dismiss
    var kind: NoteKind
    var a: Analysis
    var f: JSON?

    struct Line: Identifiable {
        var id: String
        var name: String
        var note: Double?
        var weight: Double
        var pts: Double?
        var max: Double
        var conf: String?
        var pour: [String]
        var contre: [String]
    }

    func pillar(_ id: String) -> JSON? {
        f?["piliers"].arr.first { $0["id"].str == id }
    }

    /// Points par pilier. Un pilier non noté sort du calcul : les poids des autres sont ramenés sur 100 (comme une passe rapide).
    var lines: [Line] {
        let raw: [(String, Double, Double?)] = kind.weights.map { pair in
            let n = pillar(pair.0)?["note"].dbl ?? a.pil[pair.0]
            return (pair.0, pair.1, n)
        }
        let avail = raw.filter { $0.2 != nil }.reduce(0) { $0 + $1.1 }
        let scale = avail > 0 ? 100 / avail : 0
        return raw.map { r in
            let (id, w, n) = r
            let p = pillar(id)
            let eff = w * scale
            return Line(id: id,
                        name: p?["nom"].str ?? NoteKind.pillarNames[id] ?? id,
                        note: n, weight: w,
                        pts: n.map { $0 * eff * 0.2 },
                        max: eff,
                        conf: p?["conf"].str,
                        pour: p?["pour"].strings ?? [],
                        contre: p?["contre"].strings ?? [])
        }
    }

    var computed: Double? {
        let l = lines.compactMap { $0.pts }
        return l.isEmpty ? nil : l.reduce(0, +)
    }

    var body: some View {
        let stored = kind.value(a)
        let L = lines
        let missing = L.filter { $0.note == nil }
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                Card(tint: .tintCo) {
                    HStack(alignment: .center, spacing: 14) {
                        NoteBox(label: kind.label, value: stored).frame(width: 120)
                        VStack(alignment: .leading, spacing: 4) {
                            Text(kind.question).font(.subheadline.bold()).foregroundStyle(Color.ink)
                                .fixedSize(horizontal: false, vertical: true)
                            Text("Somme des piliers : note sur 5 × poids × 0,2. Une note de 3 sur 5 partout donne 60.")
                                .font(.caption).foregroundStyle(Color.sec).fixedSize(horizontal: false, vertical: true)
                        }
                    }
                    if let s = stored, let c = computed, abs(s - c) >= 1 {
                        Text("Recalcul à partir des piliers : \(Fmt.num(c, 0)) (note enregistrée \(Fmt.num(s, 0))). Écart à signaler au contrôle du matin.")
                            .font(.caption).foregroundStyle(Color.down)
                    }
                    if !missing.isEmpty {
                        Text("Non noté\(missing.count > 1 ? "s" : "") : \(missing.map { $0.name }.joined(separator: ", ")). Les poids des autres piliers sont ramenés sur 100.")
                            .font(.caption).foregroundStyle(Color.sec).fixedSize(horizontal: false, vertical: true)
                    }
                    if let m = f?["note_methode"].str {
                        Text(m).font(.caption).foregroundStyle(Color.sec).fixedSize(horizontal: false, vertical: true)
                    }
                }

                Card {
                    CardTitle(title: "Pilier par pilier", note: "points gagnés / possibles")
                    ForEach(L) { l in ContributionRow(l: l) }
                    if f == nil {
                        Text("Arguments détaillés indisponibles : pas d'analyse complète enregistrée pour cette valeur.")
                            .font(.caption).foregroundStyle(Color.sec)
                    } else {
                        Text("Touchez un pilier pour lire les arguments pour et contre.").font(.caption).foregroundStyle(Color.sec)
                    }
                }

                extra()
                confidence(L)
            }
            .padding(.horizontal, 14).padding(.vertical, 12)
        }
        .sandBackground()
        .navigationTitle("\(kind.label) · \(stored.map { Fmt.num($0, 0) } ?? "–")/100")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Fermer") { dismiss() } } }
    }

    /// Ce qui éclaire chaque note au-delà des piliers.
    @ViewBuilder
    func extra() -> some View {
        if let f = f {
            switch kind {
            case .q:
                if let e = f["eliminatoires"].str, !e.isEmpty {
                    Card {
                        CardTitle(title: "Critères éliminatoires")
                        Text(e).font(.subheadline).fixedSize(horizontal: false, vertical: true)
                    }
                }
            case .p:
                if !f["scen12"].arr.isEmpty || !f["scen5"].arr.isEmpty {
                    Card {
                        CardTitle(title: "Scénarios")
                        if !f["scen12"].arr.isEmpty {
                            Text("À 12 mois").font(.caption.bold()).foregroundStyle(Color.sec)
                            Scenarios(a: f["scen12"].arr)
                        }
                        if !f["scen5"].arr.isEmpty {
                            Text("À 5 ans").font(.caption.bold()).foregroundStyle(Color.sec)
                            Scenarios(a: f["scen5"].arr)
                        }
                    }
                }
            case .v:
                let keys = ["per", "valeur d'entreprise", "rendement du cash", "croissance que le cours", "écart au plus haut", "asymétrie", "rendement attendu"]
                let c = f["calculs"].arr.filter { j in
                    let t = (j[0].str ?? "").lowercased()
                    return keys.contains { t.contains($0) }
                }
                if !c.isEmpty {
                    Card {
                        CardTitle(title: "Les multiples, calculés par nous")
                        ForEach(c.indices, id: \.self) { k in
                            VStack(alignment: .leading, spacing: 2) {
                                HStack(alignment: .firstTextBaseline) {
                                    Text(c[k][0].str ?? "").font(.subheadline.bold())
                                    Spacer()
                                    Text(c[k][1].str ?? "").font(.subheadline.bold().monospacedDigit()).foregroundStyle(Color.deep)
                                }
                                if let d = c[k][2].str { Text(d).font(.caption).foregroundStyle(Color.sec).fixedSize(horizontal: false, vertical: true) }
                            }
                            .padding(.vertical, 3)
                        }
                    }
                }
                if let n = f["niveaux"].str, !n.isEmpty {
                    Card {
                        CardTitle(title: "Niveaux de cours repères")
                        Text(n).font(.subheadline).fixedSize(horizontal: false, vertical: true)
                    }
                }
            }
        }
    }

    /// Pourquoi la confiance n'est pas plus haute : piliers à confiance moyenne ou faible, points à vérifier.
    @ViewBuilder
    func confidence(_ L: [Line]) -> some View {
        let weak = L.filter { $0.conf != nil && $0.conf != "élevée" }
        let todo = f?["averifier"].strings ?? []
        if a.conf != nil || !weak.isEmpty || !todo.isEmpty {
            Card {
                CardTitle(title: "Confiance \(a.conf ?? "–")", note: "de l'analyse entière")
                if weak.isEmpty {
                    Text("Tous les piliers de cette note sont à confiance élevée.").font(.caption).foregroundStyle(Color.sec)
                } else {
                    Text("Piliers de cette note à confiance moyenne ou faible").font(.caption.bold()).foregroundStyle(Color.sec)
                    Bullets(items: weak.map { "\($0.name) : confiance \($0.conf ?? "–")" }, color: .flat)
                }
                if !todo.isEmpty {
                    Text("Points encore à vérifier").font(.caption.bold()).foregroundStyle(Color.sec)
                    Bullets(items: todo, color: .down)
                }
            }
        }
    }
}

/// Un pilier : barre des points gagnés sur les points possibles, arguments au toucher.
struct ContributionRow: View {
    var l: NoteDetailView.Line
    @State private var open = false

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Button { withAnimation(.easeInOut(duration: 0.2)) { open.toggle() } } label: {
                VStack(alignment: .leading, spacing: 5) {
                    HStack(alignment: .firstTextBaseline) {
                        Text(l.name).font(.subheadline).foregroundStyle(Color.ink).multilineTextAlignment(.leading)
                        Spacer()
                        NoteDots(note: l.note)
                        Text(Fmt.note5(l.note) + (l.note == nil ? "" : "/5")).font(.caption.monospacedDigit()).foregroundStyle(Color.sec)
                            .frame(minWidth: 34, alignment: .trailing)
                    }
                    GeometryReader { g in
                        ZStack(alignment: .leading) {
                            RoundedRectangle(cornerRadius: 3).fill(Color.deep.opacity(0.08))
                            RoundedRectangle(cornerRadius: 3).fill(Color.deep2)
                                .frame(width: g.size.width * min(1, (l.pts ?? 0) / max(l.max, 0.01)))
                        }
                    }
                    .frame(height: 9)
                    Text(l.pts.map { "\(Fmt.num($0, 1)) pts sur \(Fmt.num(l.max, l.max == l.max.rounded() ? 0 : 1)) · poids \(Fmt.num(l.weight, 0))" } ?? "non noté · sorti du calcul")
                        .font(.caption2.monospacedDigit()).foregroundStyle(Color.sec)
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            if open {
                if !l.pour.isEmpty { Text("Pour").font(.caption.bold()).foregroundStyle(Color.up); Bullets(items: l.pour, color: .up) }
                if !l.contre.isEmpty { Text("Contre").font(.caption.bold()).foregroundStyle(Color.down); Bullets(items: l.contre, color: .down) }
                if l.pour.isEmpty && l.contre.isEmpty {
                    Text("Pas d'arguments enregistrés pour ce pilier.").font(.caption).foregroundStyle(Color.sec)
                }
                if let c = l.conf { Text("Confiance \(c)").font(.caption2).foregroundStyle(Color.sec) }
            }
        }
        .padding(.vertical, 4)
    }
}

/// Analyse complète en plein écran, tous les tiroirs ouverts.
struct FullAnalysisSheet: View {
    @Environment(\.dismiss) private var dismiss
    var title: String
    var f: JSON
    var body: some View {
        ScrollView {
            FullAnalysis(f: f, openAll: true).padding(.horizontal, 14).padding(.vertical, 12)
        }
        .sandBackground()
        .navigationTitle(title)
        .navigationBarTitleDisplayMode(.inline)
        .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Fermer") { dismiss() } } }
    }
}
