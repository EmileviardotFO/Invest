import SwiftUI

@main
struct InvestOutlookApp: App {
    @StateObject private var store = Store()
    @Environment(\.scenePhase) private var phase

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(store)
                .tint(Color.deep)
                .dynamicTypeSize(.small)  // interface plus épurée : textes un cran plus petits partout
                .onOpenURL { store.handle($0) }
                .task { await store.load() }
                .onChange(of: phase) { _, p in
                    if p == .active && store.loaded { Task { await store.load() } }
                }
        }
    }
}

struct RootView: View {
    @EnvironmentObject var store: Store

    var body: some View {
        TabView(selection: $store.tab) {
            NewsView()
                .tabItem { Label("News", systemImage: "newspaper") }
                .tag(0)
            MesValeursView()
                .tabItem { Label("Mes valeurs", systemImage: "briefcase") }
                .tag(1)
            EntreprisesView()
                .tabItem { Label("Entreprises", systemImage: "building.2") }
                .tag(2)
            SecteursView()
                .tabItem { Label("Secteurs", systemImage: "chart.bar.xaxis") }
                .tag(3)
        }
    }
}
