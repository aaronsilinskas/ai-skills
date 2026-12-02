import SwiftUI

struct SettingsView: View {
    var body: some View {
        NavigationStack {
            List {
                NavigationLink("Appearance") { AppearanceView() }
                NavigationLink("Notifications") { NotificationsView() }
                NavigationLink("Sync") { SyncView() }
            }
            .navigationTitle("Settings")
        }
    }
}
