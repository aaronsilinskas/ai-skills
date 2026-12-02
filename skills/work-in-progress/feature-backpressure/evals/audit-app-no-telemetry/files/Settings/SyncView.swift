import SwiftUI

struct SyncView: View {
    @AppStorage("wifiOnly") private var wifiOnly = true

    var body: some View {
        Form {
            Toggle("Sync photos on Wi-Fi only", isOn: $wifiOnly)
        }
    }
}
