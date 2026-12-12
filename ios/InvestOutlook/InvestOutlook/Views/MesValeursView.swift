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

/// Suivis, style « plateforme » (2026-12-12) : listes en pastilles, lignes flottantes resserrées, écart au choix.
struct FollowView: View {
    @EnvironmentObject var store: Store
    @State private var current: String?
    @State private var period = "d1"
    @State private var adding: String?
    @State private var newList = false
    @State private var newName = ""
    @State private var token = ""
    @State private var showSync = false

    static let periods: [(String, String)] = [("d1", "Aujourd'hui"), ("w1", "1 semaine"), ("m1", "1 mois"), ("ytd", "Depuis le 1er janvier"), ("y1", "1 an")]

    var body: some View {
        let list = store.lists.first { $0.id == current } ?? store.lists.first
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: 8) {
                        ForEach(store.lists) { l in
                            Button {
                                withAnimation(.spring(response: 0.35, dampingFraction: 0.85)) { current = l.id }
                            } label: { Chip(text: "\(l.name)  \(l.items.count)", on: l.id == list?.id) }
                            .contextMenu {
                                Button(role: .destructive) { store.removeList(l.id); if current == l.id { current = nil } } label: {
                                    Label("Supprimer la liste", systemImage: "trash")
                                }
                            }
                        }
                        Button { newList = true } label: {
                            Image(systemName: "plus").font(.system(size: 13, weight: .bold)).foregroundStyle(Color.deep)
                                .frame(width: 32, height: 32).background(Circle().fill(Color.deep.opacity(0.09)))
                        }
                        .accessibilityLabel("Nouvelle liste")
                    }
                    .buttonStyle(.plain)
                }
                if let l = list {
                    HStack(alignment: .firstTextBaseline) {
                        Text(l.name).font(.system(size: 22, weight: .heavy)).foregroundStyle(Color.ink)
                        Spacer()
                        Menu {
                            Picker("Période", selection: $period) {
                                ForEach(Self.periods, id: \.0) { p in Text(p.1).tag(p.0) }
                            }
                        } label: {
                            HStack(spacing: 4) {
                                Text(Self.periods.first { $0.0 == period }?.1 ?? "")
                                Image(systemName: "chevron.down").font(.caption.bold())
                            }
                            .font(.subheadline.bold()).foregroundStyle(Color.deep)
                        }
                    }
                    LazyVStack(alignment: .leading, spacing: 0) {
                        ForEach(l.items, id: \.tk) { it in
                            NavigationLink(value: Route.value(it.tk)) { FollowRow(item: it, period: period) }
                                .buttonStyle(.plain)
                                .contextMenu {
                                    Button(role: .destructive) {
                                        withAnimation { store.toggle(l.id, it.tk) }
                                    } label: { Label("Retirer de « \(l.name) »", systemImage: "minus.circle") }
                                }
                                .transition(.opacity.combined(with: .offset(y: 10)))
                        }
                    }
                    Button { adding = l.id } label: {
                        Label("Ajouter une valeur", systemImage: "plus").font(.subheadline.bold()).foregroundStyle(Color.deep)
                    }
                    .padding(.top, 2)
                    if l.items.isEmpty {
                        Text("Liste vide. Appui long sur la pastille pour la supprimer.").font(.caption).foregroundStyle(Color.sec)
                    }
                }
                DisclosureGroup(isExpanded: $showSync) {
                    VStack(alignment: .leading, spacing: 10) {
                        SecureField("Jeton GitHub (github_pat_…)", text: $token)
                            .textInputAutocapitalization(.never).autocorrectionDisabled()
                            .padding(10).background(RoundedRectangle(cornerRadius: 10).fill(Color.cardBg))
                        HStack {
                            Button(store.syncToken == nil ? "Enregistrer et synchroniser" : "Remplacer le jeton") {
                                store.setToken(token)
                                token = ""
                            }
                            Spacer()
                            Button("Synchroniser") { Task { await store.syncLists() } }.disabled(store.syncToken == nil)
                        }
                        .font(.subheadline.bold())
                        if !store.syncStatus.isEmpty { Text(store.syncStatus).font(.caption).foregroundStyle(Color.sec) }
                        Text("Mêmes listes que la page Suivi du site, via le dépôt privé invest-prive. Le jeton reste dans le trousseau du téléphone.")
                            .font(.caption2).foregroundStyle(Color.sec)
                    }
                    .padding(.top, 8)
                } label: {
                    Label(store.syncToken == nil ? "Synchronisation avec le site : à configurer" : "Synchronisé avec le site", systemImage: "arrow.triangle.2.circlepath")
                        .font(.footnote).foregroundStyle(Color.sec)
                }
                .tint(Color.sec)
                .padding(.top, 12)
            }
            .padding(.horizontal, 18).padding(.bottom, 24)
        }
        .sheet(item: Binding(get: { adding.map { SheetID(id: $0) } }, set: { adding = $0?.id })) { s in
            AddToListSheet(listID: s.id)
        }
        .refreshable { await store.syncLists() }
        .alert("Nouvelle liste", isPresented: $newList) {
            TextField("Ex. Défense, À creuser", text: $newName)
            Button("Créer") {
                if !newName.trimmingCharacters(in: .whitespaces).isEmpty { current = store.addList(newName) }
                newName = ""
            }
            Button("Annuler", role: .cancel) { newName = "" }
        }
    }
}

/// Ligne de suivi resserrée : logo, nom, symbole en étiquette, écart depuis l'ajout ; cours et variation à droite.
struct FollowRow: View {
    @EnvironmentObject var store: Store
    var item: FollowItem
    var period: String

    var body: some View {
        let it = store.item(item.tk)
        let p = store.lastPrice(item.tk)
        let since: Double? = {
            guard let px = item.px, px > 0, let last = p?.0 else { return nil }
            return (last / px - 1) * 100
        }()
        let ch: Double? = period == "d1" ? store.dayChange(item.tk) : store.quote(item.tk)?.perf[period]
        HStack(spacing: 14) {
            Logo(item: it, size: 42)
            VStack(alignment: .leading, spacing: 5) {
                Text(it.name).font(.system(size: 15, weight: .bold)).foregroundStyle(Color.ink).lineLimit(1)
                HStack(spacing: 6) {
                    Text(it.sym.isEmpty ? it.tk : it.sym)
                        .font(.system(size: 12, weight: .semibold)).foregroundStyle(Color.sec)
                        .padding(.horizontal, 6).padding(.vertical, 2)
                        .background(RoundedRectangle(cornerRadius: 5).fill(Color.deep.opacity(0.07)))
                    if let s = since {
                        Text(Fmt.pct(s) + " depuis l'ajout").font(.system(size: 12, weight: .semibold)).foregroundStyle(Fmt.color(s)).lineLimit(1)
                    }
                }
            }
            Spacer(minLength: 8)
            VStack(alignment: .trailing, spacing: 3) {
                Text(p.map { Fmt.money($0.0, $0.1) } ?? "–").font(.system(size: 15, weight: .bold).monospacedDigit()).foregroundStyle(Color.ink)
                if let c = ch {
                    Text((c >= 0 ? "▲ " : "▼ ") + Fmt.num(abs(c), 1) + " %")
                        .font(.system(size: 13, weight: .bold).monospacedDigit()).foregroundStyle(Fmt.color(c))
                        .contentTransition(.numericText(value: c))
                } else {
                    Text("–").font(.caption).foregroundStyle(Color.sec)
                }
            }
        }
        .padding(.vertical, 9)
        .contentShape(Rectangle())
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
            ScrollView {
                SearchResults(items: results, query: q) { it in
                    Button { store.toggle(listID, it.tk) } label: {
                        HStack {
                            ValueRow(it.tk, sub: [it.sym, it.sub].filter { !$0.isEmpty }.joined(separator: " · ")) { EmptyView() }
                            Image(systemName: store.isIn(listID, it.tk) ? "checkmark.circle.fill" : "plus.circle")
                                .foregroundStyle(Color.deep).font(.title3)
                                .contentTransition(.symbolEffect(.replace))
                        }
                    }
                    .buttonStyle(.plain)
                }
                .padding(.horizontal, 18)
            }
            .sandBackground()
            .searchable(text: $q, placement: .navigationBarDrawer(displayMode: .always), prompt: "Société, symbole, secteur…")
            .navigationTitle(store.lists.first { $0.id == listID }?.name ?? "Ajouter")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("OK") { dismiss() } } }
        }
    }
}

/// Résultats de recherche qui apparaissent en fondu, avec un léger glissement, au fil de la frappe.
/// Regroupés : mes valeurs (détenues ou suivies) d'abord, puis le reste.
struct SearchResults<Row: View>: View {
    @EnvironmentObject var store: Store
    var items: [Item]
    var query: String
    @ViewBuilder var row: (Item) -> Row

    var body: some View {
        let mine = store.heldSet.union(store.followedSet)
        let a = items.filter { mine.contains($0.tk) }
        let b = items.filter { !mine.contains($0.tk) }
        LazyVStack(alignment: .leading, spacing: 0) {
            if query.trimmingCharacters(in: .whitespaces).isEmpty {
                Text("Tape quelques lettres : société, symbole, secteur, pays.").font(.caption).foregroundStyle(Color.sec).padding(.top, 12)
            } else if items.isEmpty {
                Text("Aucun résultat").font(.caption).foregroundStyle(Color.sec).padding(.top, 12)
            }
            if !a.isEmpty { header("Mes valeurs") }
            ForEach(Array(a.enumerated()), id: \.element.tk) { k, it in
                row(it).transition(.opacity.combined(with: .offset(y: 10)))
                    .animation(.easeOut(duration: 0.25).delay(Double(min(k, 8)) * 0.03), value: query)
            }
            if !b.isEmpty { header(a.isEmpty ? "\(b.count) résultat\(b.count > 1 ? "s" : "")" : "Autres résultats") }
            ForEach(Array(b.enumerated()), id: \.element.tk) { k, it in
                row(it).transition(.opacity.combined(with: .offset(y: 10)))
                    .animation(.easeOut(duration: 0.25).delay(Double(min(k, 8)) * 0.03), value: query)
            }
        }
        .animation(.easeOut(duration: 0.25), value: items.map(\.tk))
    }

    func header(_ t: String) -> some View {
        Text(t).font(.caption.bold()).textCase(.uppercase).tracking(0.8).foregroundStyle(Color.sec)
            .padding(.top, 14).padding(.bottom, 4)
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
