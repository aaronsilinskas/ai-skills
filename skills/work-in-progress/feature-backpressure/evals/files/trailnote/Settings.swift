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

struct AppearanceView: View {
    @AppStorage("theme") private var theme = "system"
    @AppStorage("mapStyle") private var mapStyle = "standard"
    @AppStorage("appIcon") private var appIcon = "default"

    var body: some View {
        Form {
            Picker("Theme", selection: $theme) {
                Text("System").tag("system")
                Text("Light").tag("light")
                Text("Dark").tag("dark")
            }
            Picker("Map style", selection: $mapStyle) {
                Text("Standard").tag("standard")
                Text("Satellite").tag("satellite")
                Text("Topographic").tag("topo")
            }
            Picker("App icon", selection: $appIcon) {
                Text("Default").tag("default")
                Text("Night").tag("night")
                Text("Retro").tag("retro")
            }
            .onChange(of: appIcon) { UIApplication.shared.setAlternateIconName($0 == "default" ? nil : $0) }
        }
    }
}

struct NotificationsView: View {
    @AppStorage("pushEnabled") private var pushEnabled = true
    @AppStorage("digest") private var digest = "weekly"
    @AppStorage("quietHours") private var quietHours = false

    var body: some View {
        Form {
            Toggle("Push notifications", isOn: $pushEnabled)
            Picker("Summary email", selection: $digest) {
                Text("Off").tag("off")
                Text("Daily").tag("daily")
                Text("Weekly").tag("weekly")
            }
            Toggle("Quiet hours (22:00 to 07:00)", isOn: $quietHours)
        }
    }
}

struct SyncView: View {
    @AppStorage("wifiOnly") private var wifiOnly = true

    var body: some View {
        Form {
            Toggle("Sync photos on Wi-Fi only", isOn: $wifiOnly)
        }
    }
}

// Experimental settings. Not linked from SettingsView since the 2.0 redesign.
struct LabsView: View {
    @AppStorage("compactTimeline") private var compactTimeline = false

    var body: some View {
        Form {
            Toggle("Compact timeline", isOn: $compactTimeline)
        }
    }
}
