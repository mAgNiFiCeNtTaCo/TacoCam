#if targetEnvironment(simulator)
import SwiftUI

/// Simulator only (never in a phone build): the screen as it looks while streaming to a PC, for App Store
/// screenshots made by `.github/workflows/ios-screenshots.yml`. The simulator has no camera, so the preview is a
/// plain colour; the workflow shoots each screen on black and on white, and `ios/tools/appstore_shots.py` puts a
/// real camera picture under the buttons. Launch arguments: -demo 1, -demoZoom 0.5, -demoBackground white|black,
/// -demoSettings 1.
enum DemoMode {
    private static var args: UserDefaults { return UserDefaults.standard }
    static var on: Bool { return args.bool(forKey: "demo") }
    static var zoom: Double {
        let z = args.double(forKey: "demoZoom")
        return z > 0 ? z : 1
    }
    static var background: Color { return args.string(forKey: "demoBackground") == "white" ? .white : .black }
    static var settings: Bool { return args.bool(forKey: "demoSettings") }

    /// What an iPhone 17 Pro Max's back camera reports (lenses 0.5x, 1x, 4x).
    static var caps: CameraCaps {
        var c = CameraCaps()
        c.available = true
        c.name = "Back Triple Camera"
        c.minZoom = 0.5
        c.maxZoom = 40
        c.lensZooms = [0.5, 1, 4]
        c.hasTorch = true
        c.resolutions = ["720p", "1080p", "4k"]
        c.fps = ["720p": [24, 25, 30, 60], "1080p": [24, 25, 30, 60], "4k": [24, 25, 30, 60]]
        c.isoRange = [32, 3200]
        c.shutterRange = [0.0001, 1.0 / 30]
        c.focusLock = true
        c.hdr = true
        c.stabilization = ["off", "standard", "cinematic"]
        return c
    }
}
#endif
