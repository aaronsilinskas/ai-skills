import SwiftUI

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
