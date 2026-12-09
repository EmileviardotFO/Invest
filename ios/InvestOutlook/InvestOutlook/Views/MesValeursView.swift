import SwiftUI
import Charts
import UniformTypeIdentifiers

/// Onglet Mes valeurs : Portefeuille (déplié par défaut, performance en direct) et Suivis.
struct MesValeursView: View {
    @EnvironmentObject var store: Store
    @State private var mode = 0

    var body: some View {
        NavigationStack(path: $store.pathMine) {
            VStack(spacing: 0) {
                Picker("", selection: $mode) {
                    Text("Portefeuille").tag(0)
                    Text("Suivis").tag(1)
                }
                .pickerStyle(.segmented)
                .padding(.horizontal, 14).padding(.bottom, 6)
                if mode == 0 { PortfolioView() } else { FollowView() }
            }
            .sandBackground()
            .navigationTitle("Mes valeurs")
            .navigationDestination(for: Route.self) { r in RouteView(route: r) }
        }
    }
}

// MARK: - Portefeuille

struct PortfolioView: View {
    @EnvironmentObject var store: Store
    @State private var importing = false
    @State private var error: String?
    @State private var confirmWipe = false
    @State private var openAll = true
    @State private var closed: Set<String> = []
    @State private var selected: Date?

    struct PGroup: Identifiable {
        var id: String
        var title: String
        var lines: [Line]
        var total: Double { lines.reduce(0) { $0 + $1.value } }
    }

    func groups(_ lines: [Line]) -> [PGroup] {
        let pea = lines.filter { $0.isPEA }
        let cto = lines.filter { !$0.isPEA }
        let g = [
            PGroup(id: "etf", title: "Mes ETF", lines: cto.filter { $0.kind == "ETF" || $0.kind == "Fonds" }),
            PGroup(id: "actions", title: "Mes actions", lines: cto.filter { $0.kind == "Action" }),
            PGroup(id: "pea", title: "Mon PEA", lines: pea),
            PGroup(id: "autres", title: "Crypto et obligations", lines: cto.filter { !["ETF", "Fonds", "Action"].contains($0.kind) }),
        ]
        return g.filter { !$0.lines.isEmpty }
    }

    func expanded(_ id: String) -> Binding<Bool> {
        Binding(get: { !closed.contains(id) }, set: { if $0 { closed.remove(id) } else { closed.insert(id) } })
    }

    var body: some View {
        let lines = store.lines
        List {
            if store.portfolio == nil {
                Section {
                    VStack(alignment: .leading, spacing: 10) {
                        Text("Importe ton export Trade Republic").font(.headline)
                        Text("Dans l'app Trade Republic : Profil → Relevés de compte (ou Service) → Export des transactions, période « depuis l'ouverture ». Enregistre le fichier CSV dans Fichiers, puis importe-le ici.\n\nLe fichier est lu dans le téléphone et n'est envoyé nulle part. Seules les opérations d'investissement sont gardées ; dépenses carte et virements sont ignorés.")
                            .font(.subheadline).foregroundStyle(Color.sec)
                        Button { importing = true } label: { Label("Choisir le fichier CSV", systemImage: "square.and.arrow.down") }
                            .buttonStyle(.borderedProminent)
                        if let e = error { Text(e).font(.caption).foregroundStyle(Color.down) }
                    }
                    .padding(.vertical, 6)
                }
            } else {
                Section { LiveSummary(lines: lines, selected: $selected) }
                Section {
                    DisclosureGroup(isExpanded: $openAll) {
                        ForEach(groups(lines)) { g in
                            DisclosureGroup(isExpanded: expanded(g.id)) {
                                ForEach(g.lines) { l in LineRow(line: l) }
                            } label: {
                                HStack {
                                    Text(g.title).font(.system(size: 16, weight: .semibold))
                                    Spacer()
                                    Text(Fmt.euros(g.total)).font(.system(size: 15, weight: .bold).monospacedDigit())
                                }
                            }
                        }
                    } label: {
                        Text("Mon portefeuille").font(.system(size: 19, weight: .bold))
                    }
                }
                Section {
                    if let m = store.portfolio?.meta {
                        Text("Export du \(Fmt.date(m.from)) au \(Fmt.date(m.to)), importé le \(Fmt.date(m.imported)) · \(m.kept) opérations gardées sur \(m.total). Les cours se mettent à jour seuls ; réimporte l'export après de nouveaux achats (une fois par mois suffit).")
                            .font(.caption).foregroundStyle(Color.sec)
                    }
                    Button { importing = true } label: { Label("Réimporter un export", systemImage: "arrow.triangle.2.circlepath") }
                    Button(role: .destructive) { confirmWipe = true } label: { Label("Effacer du téléphone", systemImage: "trash") }
                    if let e = error { Text(e).font(.caption).foregroundStyle(Color.down) }
                }
            }
        }
        .listStyle(.insetGrouped)
        .scrollContentBackground(.hidden)
        .refreshable { await store.syncTransactions(); await store.refreshLive() }
        .task {
            // Cours en direct toutes les minutes tant que l'écran est ouvert
            while !Task.isCancelled {
                await store.refreshLive()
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
}

/// Valeur en direct, variation du jour et courbe de la journée.
struct LiveSummary: View {
    @EnvironmentObject var store: Store
    var lines: [Line]
    @Binding var selected: Date?

    var body: some View {
        let live = LivePortfolio.compute(lines: lines, live: store.live, eurusd: store.core.eurusd)
        let cost = lines.compactMap { l in l.cost.map { (c: $0, v: l.value) } }
        let invested = cost.reduce(0) { $0 + $1.c }
        let latent = live.value - lines.filter { $0.cost == nil }.reduce(0) { $0 + $1.value } - invested
        let point = selected.flatMap { s in live.curve.min { abs($0.t.timeIntervalSince(s)) < abs($1.t.timeIntervalSince(s)) } }
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Eyebrow(text: "Valeur en direct")
                Spacer()
                if let t = live.lastTime {
                    Circle().fill(Date().timeIntervalSince(t) < 1800 ? Color.up : Color.flat).frame(width: 7, height: 7)
                    Text(t.formatted(date: .omitted, time: .shortened)).font(.caption).foregroundStyle(Color.sec)
                }
            }
            Text(Fmt.euros(point?.v ?? live.value)).font(.system(size: 34, weight: .heavy).monospacedDigit()).foregroundStyle(Color.ink)
            HStack(spacing: 8) {
                ChangeBadge(value: live.changePct)
                Text((live.change >= 0 ? "+" : "−") + Fmt.euros(abs(live.change)) + " aujourd'hui")
                    .font(.subheadline.weight(.semibold)).foregroundStyle(Fmt.color(live.change))
            }
            if live.curve.count > 2 {
                Chart {
                    ForEach(Array(live.curve.enumerated()), id: \.offset) { _, p in
                        LineMark(x: .value("Heure", p.t), y: .value("Valeur", p.v))
                            .foregroundStyle(live.change >= 0 ? Color.up : Color.down)
                            .interpolationMethod(.monotone)
                    }
                    RuleMark(y: .value("Clôture veille", live.prevValue))
                        .foregroundStyle(Color.rule).lineStyle(StrokeStyle(lineWidth: 1, dash: [4, 4]))
                    if let p = point {
                        RuleMark(x: .value("Heure", p.t)).foregroundStyle(Color.ink.opacity(0.4))
                    }
                }
                .chartYScale(domain: .automatic(includesZero: false))
                .chartXAxis { AxisMarks(values: .automatic(desiredCount: 4)) { _ in AxisValueLabel(format: .dateTime.hour()) } }
                .chartYAxis(.hidden)
                .chartXSelection(value: $selected)
                .frame(height: 120)
                if let p = point {
                    Text("\(p.t.formatted(date: .omitted, time: .shortened)) · \(Fmt.euros(p.v))").font(.caption.weight(.semibold))
                }
            }
            HStack {
                VStack(alignment: .leading) { Text("Investi*").font(.caption).foregroundStyle(Color.sec); Text(Fmt.euros(invested)).font(.subheadline.bold()) }
                Spacer()
                VStack(alignment: .leading) { Text("Plus-value latente").font(.caption).foregroundStyle(Color.sec)
                    Text((latent >= 0 ? "+" : "−") + Fmt.euros(abs(latent))).font(.subheadline.bold()).foregroundStyle(Fmt.color(latent)) }
                Spacer()
                VStack(alignment: .leading) { Text("Lignes").font(.caption).foregroundStyle(Color.sec); Text("\(lines.count)").font(.subheadline.bold()) }
            }
            Text("Cours Yahoo en direct (actions européennes souvent différées de 15 min). * Lignes au prix de revient connu ; lignes transférées sans prix de revient exclues.")
                .font(.caption2).foregroundStyle(Color.sec)
        }
        .padding(.vertical, 4)
    }
}

struct LineRow: View {
    @EnvironmentObject var store: Store
    var line: Line

    var body: some View {
        let lq = line.ticker.flatMap { store.live[$0] }
        let valueLive: Double = {
            guard let lq = lq else { return line.value }
            let c = lq.currency ?? ""
            if c == "EUR" { return line.q * lq.price }
            if c == "USD" { return line.q * lq.price / store.core.eurusd }
            return line.value
        }()
        let content = HStack(spacing: 10) {
            VStack(alignment: .leading, spacing: 2) {
                Text(line.label).font(.system(size: 15, weight: .semibold)).lineLimit(1)
                Text([line.isPEA ? "PEA" : "CTO", line.expo.isEmpty ? line.kind : line.expo, lq == nil ? line.src : "en direct"].joined(separator: " · "))
                    .font(.caption).foregroundStyle(line.estimated && lq == nil ? Color.down : Color.sec).lineLimit(1)
            }
            Spacer(minLength: 6)
            VStack(alignment: .trailing, spacing: 3) {
                Text(Fmt.euros(valueLive)).font(.system(size: 15, weight: .bold).monospacedDigit())
                HStack(spacing: 4) {
                    if let ch = lq?.change { Text(Fmt.pct(ch)).font(.caption.bold()).foregroundStyle(Fmt.color(ch)) }
                    if let c = line.cost, c > 0 {
                        Text("PRU " + Fmt.pct((valueLive - c) / c * 100, 0)).font(.caption2).foregroundStyle(Color.sec)
                    }
                }
            }
        }
        if let tk = line.ticker {
            NavigationLink(value: Route.value(tk)) { content }
        } else {
            content
        }
    }
}

// MARK: - Suivis

struct FollowView: View {
    @EnvironmentObject var store: Store
    @State private var adding: String?
    @State private var newList = false
    @State private var newName = ""
    @State private var token = ""

    var body: some View {
        List {
            ForEach(store.lists) { l in
                Section {
                    ForEach(l.items, id: \.tk) { it in
                        let since: Double? = {
                            guard let px = it.px, px > 0, let p = store.lastPrice(it.tk)?.0 else { return nil }
                            return (p / px - 1) * 100
                        }()
                        NavigationLink(value: Route.value(it.tk)) {
                            ValueRow(it.tk, sub: "\(store.item(it.tk).sym) · depuis l'ajout \(Fmt.pct(since))")
                        }
                    }
                    .onDelete { idx in
                        for i in idx { store.toggle(l.id, l.items[i].tk) }
                    }
                    Button { adding = l.id } label: { Label("Ajouter une valeur", systemImage: "plus") }
                } header: {
                    HStack {
                        Text(l.name)
                        Spacer()
                        if l.items.isEmpty {
                            Button("Supprimer") { store.removeList(l.id) }.font(.caption)
                        }
                    }
                }
            }
            Section {
                Button { newList = true } label: { Label("Nouvelle liste", systemImage: "folder.badge.plus") }
            }
            Section {
                SecureField("Jeton GitHub (github_pat_…)", text: $token)
                    .textInputAutocapitalization(.never).autocorrectionDisabled()
                Button {
                    store.setToken(token)
                    token = ""
                } label: { Label(store.syncToken == nil ? "Enregistrer et synchroniser" : "Remplacer le jeton", systemImage: "key") }
                Button { Task { await store.syncLists() } } label: { Label("Synchroniser maintenant", systemImage: "arrow.triangle.2.circlepath") }
                    .disabled(store.syncToken == nil)
                if !store.syncStatus.isEmpty { Text(store.syncStatus).font(.caption).foregroundStyle(Color.sec) }
            } header: {
                Text("Synchronisation avec le site")
            } footer: {
                Text("Mêmes listes que la page Suivi du site, via le dépôt privé invest-prive. Le jeton reste dans le trousseau du téléphone.")
            }
        }
        .listStyle(.insetGrouped)
        .scrollContentBackground(.hidden)
        .sheet(item: Binding(get: { adding.map { SheetID(id: $0) } }, set: { adding = $0?.id })) { s in
            AddToListSheet(listID: s.id)
        }
        .refreshable { await store.syncLists() }
        .alert("Nouvelle liste", isPresented: $newList) {
            TextField("Ex. Défense, À creuser", text: $newName)
            Button("Créer") { if !newName.trimmingCharacters(in: .whitespaces).isEmpty { _ = store.addList(newName) }; newName = "" }
            Button("Annuler", role: .cancel) { newName = "" }
        }
    }
}

struct SheetID: Identifiable {
    var id: String
}

struct AddToListSheet: View {
    @EnvironmentObject var store: Store
    @Environment(\.dismiss) var dismiss
    var listID: String
    @State private var q = ""

    var results: [Item] { SearchIndex.search(q, store: store, limit: 40) }

    var body: some View {
        NavigationStack {
            List(results) { it in
                Button { store.toggle(listID, it.tk) } label: {
                    HStack {
                        ValueRow(it.tk, sub: [it.sym, it.sub].filter { !$0.isEmpty }.joined(separator: " · ")) { EmptyView() }
                        Image(systemName: store.isIn(listID, it.tk) ? "checkmark.circle.fill" : "plus.circle")
                            .foregroundStyle(Color.deep).font(.title3)
                    }
                }
                .buttonStyle(.plain)
            }
            .searchable(text: $q, placement: .navigationBarDrawer(displayMode: .always), prompt: "Société, symbole, secteur…")
            .navigationTitle(store.lists.first { $0.id == listID }?.name ?? "Ajouter")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("OK") { dismiss() } } }
        }
    }
}

/// Recherche dans le fichier entreprises et le catalogue complet.
enum SearchIndex {
    static func norm(_ s: String) -> String {
        s.folding(options: [.diacriticInsensitive, .caseInsensitive], locale: Locale(identifier: "fr_FR"))
    }

    @MainActor
    static func search(_ q: String, store: Store, limit: Int) -> [Item] {
        let v = norm(q.trimmingCharacters(in: .whitespaces))
        guard !v.isEmpty else { return [] }
        let words = v.split(separator: " ").map(String.init)
        var seen = Set<String>()
        var all: [Item] = []
        for i in Array(store.core.items.values) + Array(store.catalogue.values) where !seen.contains(i.tk) {
            seen.insert(i.tk)
            all.append(i)
        }
        for r in store.fichier where !seen.contains(r.tk) {
            seen.insert(r.tk)
            all.append(Item(tk: r.tk, name: r.name, sym: r.tk, pays: r.pays, sub: r.maillon ?? "", cat: r.sect))
        }
        var scored: [(Double, Item)] = []
        for i in all {
            let hay = norm([i.name, i.tk, i.sym, i.pays, i.sub, store.sectorName(i.cat)].joined(separator: " "))
            guard words.allSatisfy({ hay.contains($0) }) else { continue }
            let sym = norm(i.sym)
            var s = 0.0
            if sym == v || norm(i.tk) == v { s += 100 }
            if sym.hasPrefix(v) { s += 30 }
            if norm(i.name).hasPrefix(v) { s += 40 }
            if store.analysis(i.tk) != nil { s += 10 }
            s += log10(store.quote(i.tk)?.mc ?? 1)
            scored.append((s, i))
        }
        return scored.sorted { $0.0 > $1.0 }.prefix(limit).map { $0.1 }
    }
}
