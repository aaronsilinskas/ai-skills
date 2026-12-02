import SwiftUI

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
