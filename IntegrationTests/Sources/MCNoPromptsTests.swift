//
// Mission Control (MIS-103, MC-NOE2EE): proves a fresh install goes Sign in → room list with no
// verification / recovery / backup prompts, and that Settings has no Encryption section.
// Launches the app WITHOUT IS_RUNNING_INTEGRATION_TESTS so the real onboarding flow runs.
// Credentials come from the runner environment (TEST_RUNNER_MC_QA_USERNAME / TEST_RUNNER_MC_QA_PASSWORD
// in CI); they are never attached or logged.
//

import XCTest

@MainActor
class MCNoPromptsTests: XCTestCase {
    private static let forbidden = ["Confirm it's you", "Confirm it’s you", "Confirm your identity", "Verify this",
                                    "Verify session", "Verify user", "Set up recovery", "recovery key", "Recovery key",
                                    "Secure backup", "Key storage", "Chat backup", "Encryption", "Reset identity",
                                    "Cross-signing", "cross-signing"]
    /// Non-encryption onboarding steps we may pass through; each one is screenshotted and reported.
    private static let skipLabels = ["No thanks", "Not now", "Skip", "Don’t Allow", "Don't Allow", "Maybe later"]

    private var app: XCUIApplication!
    private var shots = 0

    private func env(_ key: String) -> String {
        ProcessInfo.processInfo.environment[key] ?? ""
    }

    private func shot(_ name: String) {
        shots += 1
        let a = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        a.name = String(format: "%02d-%@", shots, name)
        a.lifetime = .keepAlways
        add(a)
    }

    private func forbiddenOnScreen() -> String? {
        for phrase in Self.forbidden {
            let p = NSPredicate(format: "label CONTAINS %@", phrase)
            if app.staticTexts.matching(p).firstMatch.exists || app.buttons.matching(p).firstMatch.exists {
                return phrase
            }
        }
        return nil
    }

    func testFreshInstallSignInGoesStraightToRoomList() throws {
        continueAfterFailure = false
        let username = env("MC_QA_USERNAME"), password = env("MC_QA_PASSWORD")
        try XCTSkipIf(username.isEmpty || password.isEmpty, "MC_QA_USERNAME / MC_QA_PASSWORD not set")

        app = XCUIApplication()
        app.launch()

        let signIn = app.buttons[A11yIdentifiers.authenticationStartScreen.signIn]
        XCTAssertTrue(signIn.waitForExistence(timeout: 30))
        shot("start-screen")
        signIn.tap()

        let serverContinue = app.buttons[A11yIdentifiers.serverConfirmationScreen.continue]
        if serverContinue.waitForExistence(timeout: 8) {
            shot("server-confirmation")
            serverContinue.tap()
        }

        let user = app.textFields[A11yIdentifiers.loginScreen.emailUsername]
        XCTAssertTrue(user.waitForExistence(timeout: 60), "Password login screen did not appear")
        user.tap()
        user.typeText(username)
        let pass = app.secureTextFields[A11yIdentifiers.loginScreen.password]
        XCTAssertTrue(pass.waitForExistence(timeout: 10))
        pass.tap()
        pass.typeText(password)
        shot("login-filled") // password field is masked
        app.buttons[A11yIdentifiers.loginScreen.continue].tap()

        // Between login and the room list: record every distinct screen, fail on any encryption prompt.
        let home = app.buttons[A11yIdentifiers.homeScreen.userAvatar]
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let deadline = Date().addingTimeInterval(300)
        var intermediate = 0
        while !home.exists, Date() < deadline {
            if let phrase = forbiddenOnScreen() {
                XCTFail("Encryption/verification prompt shown after login: \(phrase)")
                return
            }
            dismissSavePassword(springboard)
            for label in Self.skipLabels {
                let b = app.buttons[label].firstMatch
                let s = springboard.buttons[label].firstMatch
                if b.exists || s.exists {
                    intermediate += 1 // no screenshot: the room list (real rooms) can be behind these
                    (b.exists ? b : s).tap()
                    break
                }
            }
            _ = home.waitForExistence(timeout: 2)
        }
        XCTAssertTrue(home.exists, "Room list never appeared")
        sleep(6) // let the room list and any banners settle
        dismissSavePassword(springboard) // iOS offers this late, over the room list, and it eats the avatar tap
        if let phrase = forbiddenOnScreen() {
            XCTFail("Encryption/verification banner on the room list: \(phrase)")
        }
        // No room-list screenshot: rocket-qa is a member of real client rooms (QA-rooms-only rule for artefacts).
        XCTAssertFalse(app.buttons[A11yIdentifiers.homeScreen.recoveryKeyConfirmationBannerContinue].exists)

        // MIS-293: open a room and go back (button and swipe), three times, on the default theme.
        openRoomAndBack(theme: "mission_control")

        // Settings: no Encryption / secure backup row.
        home.tap()
        let logout = app.buttons[A11yIdentifiers.settingsScreen.logout]
        XCTAssertTrue(app.buttons["mc-settings-theme"].waitForExistence(timeout: 20), "Settings did not open")
        shot("settings")
        // MIS-291 added rows above Sign out; the list is lazy, so scroll until it is built.
        for _ in 0..<5 where !logout.exists { app.swipeUp() }
        XCTAssertTrue(logout.waitForExistence(timeout: 5), "Settings has no Sign out")
        XCTAssertFalse(app.buttons[A11yIdentifiers.settingsScreen.secureBackup].exists, "Settings still shows Encryption")
        app.swipeUp()
        shot("settings-bottom")
        XCTAssertFalse(app.buttons[A11yIdentifiers.settingsScreen.secureBackup].exists, "Settings still shows Encryption")

        tourThemesAndIcons()

        // MIS-308: the chat-list bloom on every theme, light and dark, cropped above the first room row.
        bloomTour()

        // MIS-293: the same open-room-and-back loop on a palette theme, then back to Mission Control.
        selectTheme("freedom_7")
        closeSettings()
        openRoomAndBack(theme: "freedom_7")
        home.tap()
        XCTAssertTrue(app.buttons["mc-settings-theme"].waitForExistence(timeout: 20), "Settings did not reopen")
        selectTheme("mission_control")

        for _ in 0..<5 where !logout.isHittable { app.swipeUp() }
        XCTAssertTrue(logout.waitForExistence(timeout: 10))

        // Sign out: plain confirmation only (also removes the CI device from rocket-qa).
        logout.tap()
        let confirm = app.alerts.firstMatch.buttons[A11yIdentifiers.alertInfo.primaryButton].firstMatch
        XCTAssertTrue(confirm.waitForExistence(timeout: 10), "No plain sign-out confirmation")
        shot("sign-out-confirmation")
        XCTAssertNil(forbiddenOnScreen(), "Sign-out shows recovery/backup warnings")
        confirm.tap()
        XCTAssertTrue(signIn.waitForExistence(timeout: 30))
        shot("signed-out")
        homeScreenShot()
    }

    /// MIS-302: the Home Screen showing the primary app icon (Astronaut). Springboard only, signed out: no app content.
    private func homeScreenShot() {
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        XCUIDevice.shared.press(.home)
        let icon = springboard.icons["Chat"].firstMatch
        _ = icon.waitForExistence(timeout: 10)
        for _ in 0..<5 where !icon.isHittable {
            springboard.swipeLeft()
            sleep(1)
        }
        sleep(1)
        shot("home-screen")
    }

    /// MIS-308: for each system appearance and each theme, pick the theme in Settings, close Settings and shoot the top of
    /// the chat list: status bar, title, search and filter chips, where the bloom is. QA privacy: the shot is cropped
    /// above the first room row (rocket-qa is in real client rooms), and skipped if no safe crop can be found.
    /// Starts and ends with Settings open; leaves the light appearance and Mission Control selected.
    private func bloomTour() {
        let home = app.buttons[A11yIdentifiers.homeScreen.userAvatar]
        let ids = ["mission_control", "freedom_7", "liberty_bell_7", "friendship_7", "sigma_7", "deep_field", "voyager", "vacuum"]
        // The in-app Appearance picker (Settings > Appearance), as a user would; the simulator-wide appearance did not
        // reach the app on the Studio (the window's overrideUserInterfaceStyle wins).
        for side in ["light", "dark"] {
            setAppAppearance(side == "dark" ? "Dark" : "Light")
            for id in ids {
                selectTheme(id)
                closeSettings()
                XCTAssertTrue(home.waitForExistence(timeout: 15), "Room list did not come back (bloom \(id) \(side))")
                for _ in 0..<2 { app.swipeDown(velocity: .fast) } // list at the top, so no row sits under the bar
                sleep(2)
                croppedChatListShot("bloom-\(side)-\(id)")
                home.tap()
                XCTAssertTrue(app.buttons["mc-settings-theme"].waitForExistence(timeout: 20), "Settings did not reopen (bloom)")
            }
        }
        setAppAppearance("System")
        selectTheme("mission_control")
    }

    /// Settings > Appearance picker (a SwiftUI menu): System, Dark or Light. Settings must be open.
    private func setAppAppearance(_ title: String) {
        let picker = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "Appearance")).firstMatch
        for _ in 0..<5 where !picker.isHittable { app.swipeDown() }
        XCTAssertTrue(picker.waitForExistence(timeout: 10), "Settings has no Appearance picker")
        picker.tap()
        let item = app.buttons[title].firstMatch
        XCTAssertTrue(item.waitForExistence(timeout: 5), "Appearance picker has no \(title)")
        item.tap()
        sleep(1)
        print("MIS-308 appearance: \(title)")
    }

    /// The top of the room list only. Cut-off = 4 pt above the highest room row found (any row, even one partly under
    /// the bar), never more than a third of the screen. No row found = no shot: never guess a crop over real rooms.
    private func croppedChatListShot(_ name: String) {
        let screenshot = XCUIScreen.main.screenshot()
        let window = app.windows.firstMatch.frame
        let prefix = A11yIdentifiers.homeScreen.roomNamePrefix + ":"
        let rows = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@", prefix)).allElementsBoundByIndex.prefix(40)
        guard let rowTop = rows.map(\.frame).filter({ !$0.isEmpty && $0.maxY > 0 }).map(\.minY).min() else {
            print("MIS-308 bloom shot \(name) skipped: no room row found to crop above")
            return
        }
        let cutoff = min(rowTop - 4, window.height / 3)
        guard cutoff > 80, let cg = screenshot.image.cgImage else {
            print("MIS-308 bloom shot \(name) skipped: no safe crop (cut-off \(Int(cutoff)))")
            return
        }
        let scale = CGFloat(cg.height) / window.height
        guard let top = cg.cropping(to: CGRect(x: 0, y: 0, width: CGFloat(cg.width), height: (cutoff * scale).rounded(.down))) else { return }
        shots += 1
        let a = XCTAttachment(image: UIImage(cgImage: top))
        a.name = String(format: "%02d-%@", shots, name)
        a.lifetime = .keepAlways
        add(a)
        print("MIS-308 bloom shot \(name): top \(Int(cutoff)) of \(Int(window.height)) pt")
    }

    /// MIS-291: pick every theme (screenshot of the picker in each, light and dark sides via the swatch), then show the
    /// app icon grid. Settings and pickers only: no room names in these shots. Restores Mission Control afterwards.
    private func tourThemesAndIcons() {
        let themeRow = app.buttons["mc-settings-theme"].firstMatch
        for _ in 0..<5 where !themeRow.isHittable { app.swipeDown() } // the test leaves Settings scrolled to the bottom
        XCTAssertTrue(themeRow.waitForExistence(timeout: 10), "Settings has no Theme row")
        themeRow.tap()
        let ids = ["mission_control", "freedom_7", "liberty_bell_7", "friendship_7", "sigma_7", "deep_field", "voyager", "vacuum"]
        for id in ids {
            let row = app.buttons["mc-theme-\(id)"].firstMatch
            for _ in 0..<3 where !row.isHittable { app.swipeUp() }
            XCTAssertTrue(row.waitForExistence(timeout: 10), "Theme picker has no \(id)")
            row.tap()
            sleep(1)
            shot("theme-\(id)")
        }
        app.buttons["mc-theme-mission_control"].firstMatch.tap()
        app.buttons["Done"].firstMatch.tap()

        let iconRow = app.buttons["mc-settings-app-icon"].firstMatch
        XCTAssertTrue(iconRow.waitForExistence(timeout: 10), "Settings has no App icon row")
        iconRow.tap()
        // MIS-294: the Realistic group (when present) leads the picker; shoot it, then scroll to the mark colourways.
        let firstIcon = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@", "mc-icon-")).firstMatch
        XCTAssertTrue(firstIcon.waitForExistence(timeout: 10), "App icon picker is empty")
        sleep(1)
        shot("app-icons")
        // MIS-312: Gunmetal, Console Black and Go are in the picker, right after Squawk Box.
        for id in ["squawkgunmetal", "squawkblack", "squawkgo"] {
            let cell = app.buttons["mc-icon-\(id)"].firstMatch
            for _ in 0..<3 where !cell.exists || !cell.isHittable { app.swipeUp() }
            XCTAssertTrue(cell.waitForExistence(timeout: 10), "App icon picker has no \(id)")
        }
        shot("app-icons-squawk-dark")
        let ice = app.buttons["mc-icon-ice"].firstMatch
        for _ in 0..<4 where !ice.exists || !ice.isHittable { app.swipeUp() }
        XCTAssertTrue(ice.waitForExistence(timeout: 10), "App icon picker incomplete")
        shot("app-icons-colourways")
        app.buttons["Done"].firstMatch.tap()
    }

    /// MIS-293: build 16 crashed every time a room was left (back button or swipe back, iPhone Duo folded). Opens a QA
    /// room from the room list and leaves it three times, alternating the back button and the edge swipe, and fails if
    /// the app is no longer running. No screenshots and no room names in any message: rocket-qa is in real client rooms.
    private func openRoomAndBack(theme: String) {
        let home = app.buttons[A11yIdentifiers.homeScreen.userAvatar]
        XCTAssertTrue(home.waitForExistence(timeout: 20), "Room list not showing before the room loop (\(theme))")
        let prefix = A11yIdentifiers.homeScreen.roomNamePrefix + ":"
        let qaRoom = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@ OR identifier BEGINSWITH %@",
                                                      prefix + "QA", prefix + "Rocket QA")).firstMatch
        XCTAssertTrue(qaRoom.waitForExistence(timeout: 30), "No QA room in the room list")
        for pass in 1...3 {
            // MIS-308: something covered the list on the Studio (row not hittable mid-screen). Dismiss the late Save
            // Password offer and log what system UI is up: counts and system button labels only, never row text.
            let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
            dismissSavePassword(springboard)
            bringOnScreen(qaRoom)
            if !qaRoom.isHittable {
                let labels = (springboard.alerts.buttons.allElementsBoundByIndex + app.alerts.buttons.allElementsBoundByIndex
                              + app.sheets.buttons.allElementsBoundByIndex).prefix(8).map(\.label)
                print("MIS-308 overlay: app alerts \(app.alerts.count), app sheets \(app.sheets.count), springboard alerts \(springboard.alerts.count), buttons \(labels)")
                for label in ["Not Now", "Never", "Close", "Cancel", "Dismiss"] {
                    for owner in [app!, springboard] where owner.alerts.buttons[label].exists || owner.sheets.buttons[label].exists {
                        (owner.alerts.buttons[label].exists ? owner.alerts.buttons[label] : owner.sheets.buttons[label]).firstMatch.tap()
                    }
                }
                sleep(1)
            }
            print("MIS-293 tap: hittable \(qaRoom.isHittable), y \(Int(qaRoom.frame.midY)) of \(Int(app.windows.firstMatch.frame.height))")
            // MIS-308: on a loaded Studio the row is in the list but not yet hittable (first sync still settling), and a
            // tap then is swallowed. Wait for it as a person would, and tap once more if the room has not opened.
            let settle = Date()
            while !qaRoom.isHittable, Date().timeIntervalSince(settle) < 60 { sleep(2); bringOnScreen(qaRoom) }
            if pass == 1 { print("MIS-308 row hittable \(qaRoom.isHittable) after \(Int(Date().timeIntervalSince(settle))) s") }
            qaRoom.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
            // The room header is there whatever the composer mode (plain or rich text) or permissions.
            let header = app.descendants(matching: .any)[A11yIdentifiers.roomScreen.name].firstMatch
            let composer = app.descendants(matching: .any)[A11yIdentifiers.roomScreen.messageComposer].firstMatch
            var opened = header.waitForExistence(timeout: 15) || composer.exists
            if !opened, qaRoom.exists {
                print("MIS-308 retap (pass \(pass))")
                qaRoom.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
                opened = header.waitForExistence(timeout: 30) || composer.exists
            }
            if !opened { print("MIS-308 probe: \(overlayFacts(at: qaRoom.frame))") }
            XCTAssertTrue(opened, "Room did not open (\(theme), pass \(pass)); \(screenFacts())")
            if pass == 1 { print("MIS-293 room open: \(screenFacts())") }
            sleep(2) // let the timeline load, as a person would
            let viaButton = pass != 2
            if viaButton {
                let back = app.buttons.matching(identifier: "BackButton").firstMatch
                if back.waitForExistence(timeout: 5) {
                    back.tap()
                } else {
                    app.navigationBars.buttons.firstMatch.tap()
                }
            } else {
                let window = app.windows.firstMatch
                window.coordinate(withNormalizedOffset: CGVector(dx: 0.01, dy: 0.5))
                    .press(forDuration: 0.05, thenDragTo: window.coordinate(withNormalizedOffset: CGVector(dx: 0.85, dy: 0.5)))
            }
            sleep(3)
            XCTAssertEqual(app.state, .runningForeground,
                           "App stopped after leaving the room (\(theme), pass \(pass), \(viaButton ? "back button" : "swipe back"))")
            XCTAssertTrue(home.waitForExistence(timeout: 15),
                          "Room list did not come back (\(theme), pass \(pass), \(viaButton ? "back button" : "swipe back"))")
        }
    }

    /// Layout facts for failure messages, never content: window size and the fixed (name-free) room-screen
    /// identifiers on screen. Room-list identifiers carry room names, so they are excluded.
    private func screenFacts() -> String {
        let frame = app.windows.firstMatch.frame
        let ids = app.descendants(matching: .any).allElementsBoundByIndex.prefix(400).map(\.identifier)
            .filter { ($0.hasPrefix("room-") || $0 == "BackButton" || $0.hasPrefix("home_screen-") && !$0.contains(":")) }
        return "window \(Int(frame.width))x\(Int(frame.height)), ids \(Array(Set(ids)).sorted())"
    }

    /// Scrolls the room list until `element` sits in the middle band of the window (clear of the nav bar and tab bar).
    private func bringOnScreen(_ element: XCUIElement) {
        let height = app.windows.firstMatch.frame.height
        for _ in 0..<10 {
            let y = element.frame.midY
            if element.isHittable, y > height * 0.2, y < height * 0.8 { return }
            if y >= height * 0.8 { app.swipeUp(velocity: .slow) } else { app.swipeDown(velocity: .slow) }
        }
    }

    /// MIS-308: what sits over a point when a tap is swallowed. Element types and identifiers only (room-row identifiers,
    /// which carry the room name after ':', are reduced to their prefix), no labels: rocket-qa is in real client rooms.
    private func overlayFacts(at rect: CGRect) -> String {
        let point = CGPoint(x: rect.midX, y: rect.midY)
        func safeID(_ id: String) -> String { id.split(separator: ":").first.map(String.init) ?? "" }
        let hits = app.descendants(matching: .any).allElementsBoundByIndex.prefix(500)
            .filter { $0.frame.contains(point) && $0.frame.height < 400 }
            .map { "\($0.elementType.rawValue)/\(safeID($0.identifier))/\(Int($0.frame.minY))-\(Int($0.frame.maxY))" }
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let sbHits = springboard.descendants(matching: .any).allElementsBoundByIndex.prefix(300)
            .filter { $0.frame.contains(point) && $0.frame.width < 1000 }
            .map { "\($0.elementType.rawValue)/\(safeID($0.identifier))/\(Int($0.frame.minX)),\(Int($0.frame.minY)) \(Int($0.frame.width))x\(Int($0.frame.height))/\(String($0.label.prefix(30)))" }
        let others = ["com.apple.Passwords", "com.apple.AuthKitUIService", "com.apple.SafariViewService",
                      "com.apple.PassbookUIService", "com.apple.CoreAuthUI"]
            .map { "\($0.split(separator: ".").last ?? ""):\(XCUIApplication(bundleIdentifier: $0).state.rawValue)" }
        return "app state \(app.state.rawValue), app hits \(hits.suffix(12)), springboard \(springboard.state.rawValue) windows \(springboard.windows.count) hits \(sbHits.suffix(10)), others \(others)"
    }

    private func selectTheme(_ id: String) {
        let themeRow = app.buttons["mc-settings-theme"].firstMatch
        for _ in 0..<5 where !themeRow.isHittable { app.swipeDown() }
        XCTAssertTrue(themeRow.waitForExistence(timeout: 10), "Settings has no Theme row")
        themeRow.tap()
        let row = app.buttons["mc-theme-\(id)"].firstMatch
        for _ in 0..<3 where !row.isHittable { app.swipeUp() }
        XCTAssertTrue(row.waitForExistence(timeout: 10), "Theme picker has no \(id)")
        row.tap()
        sleep(1)
        app.buttons["Done"].firstMatch.tap()
    }

    /// Settings is a sheet over the room list: its close button, else swipe it down.
    private func closeSettings() {
        let done = app.buttons[A11yIdentifiers.settingsScreen.done].firstMatch
        if done.waitForExistence(timeout: 5) {
            done.tap()
        } else {
            app.swipeDown(velocity: .fast)
        }
        sleep(1)
    }

    /// The system "Save Password?" alert belongs to SpringBoard (or the Passwords UI), not the app.
    private func dismissSavePassword(_ springboard: XCUIApplication) {
        for owner in [app!, springboard] {
            let notNow = owner.buttons["Not Now"].firstMatch
            if notNow.exists { notNow.tap(); return }
        }
    }
}
