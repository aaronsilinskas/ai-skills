import SwiftUI

// Experimental settings. Not linked from SettingsView since the 2.0 redesign.
struct LabsView: View {
    @AppStorage("compactTimeline") private var compactTimeline = false

    var body: some View {
        Form {
            Toggle("Compact timeline", isOn: $compactTimeline)
        }
    }
}
