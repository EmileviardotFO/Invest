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
