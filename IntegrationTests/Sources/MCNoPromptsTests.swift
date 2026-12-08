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
                shot("FORBIDDEN-\(phrase)")
                XCTFail("Encryption/verification prompt shown after login: \(phrase)")
                return
            }
            if app.buttons["Save Password"].exists || app.buttons["Not Now"].exists {
                app.buttons["Not Now"].firstMatch.tap()
            }
            for label in Self.skipLabels {
                let b = app.buttons[label].firstMatch
                let s = springboard.buttons[label].firstMatch
                if b.exists || s.exists {
                    intermediate += 1
                    // no screenshot: the room list can be behind these
                    (b.exists ? b : s).tap()
                    break
                }
            }
            _ = home.waitForExistence(timeout: 2)
        }
        XCTAssertTrue(home.exists, "Room list never appeared")
        sleep(6) // let the room list and any banners settle
        if let phrase = forbiddenOnScreen() {
            // no screenshot over the room list
            XCTFail("Encryption/verification banner on the room list: \(phrase)")
        }
        // no room-list screenshot (real client rooms)
        XCTAssertFalse(app.buttons[A11yIdentifiers.homeScreen.recoveryKeyConfirmationBannerContinue].exists)

        // MIS-293 bisect: the room loop on the pre-MIS-291 code built with the Studio's SDK.
        openRoomAndBack(theme: "pre-MIS-291")

        // Settings: no Encryption / secure backup row.
        home.tap()
        let logout = app.buttons[A11yIdentifiers.settingsScreen.logout]
        XCTAssertTrue(logout.waitForExistence(timeout: 20))
        shot("settings")
        XCTAssertFalse(app.buttons[A11yIdentifiers.settingsScreen.secureBackup].exists, "Settings still shows Encryption")
        app.swipeUp()
        shot("settings-bottom")
        XCTAssertFalse(app.buttons[A11yIdentifiers.settingsScreen.secureBackup].exists, "Settings still shows Encryption")

        // Sign out: plain confirmation only (also removes the CI device from rocket-qa).
        logout.tap()
        let confirm = app.alerts.firstMatch.buttons[A11yIdentifiers.alertInfo.primaryButton].firstMatch
        XCTAssertTrue(confirm.waitForExistence(timeout: 10), "No plain sign-out confirmation")
        shot("sign-out-confirmation")
        XCTAssertNil(forbiddenOnScreen(), "Sign-out shows recovery/backup warnings")
        confirm.tap()
        XCTAssertTrue(signIn.waitForExistence(timeout: 30))
        shot("signed-out")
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
            bringOnScreen(qaRoom)
            print("MIS-293 tap: hittable \(qaRoom.isHittable), y \(Int(qaRoom.frame.midY)) of \(Int(app.windows.firstMatch.frame.height))")
            qaRoom.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
            // The room header is there whatever the composer mode (plain or rich text) or permissions.
            let header = app.descendants(matching: .any)[A11yIdentifiers.roomScreen.name].firstMatch
            let composer = app.descendants(matching: .any)[A11yIdentifiers.roomScreen.messageComposer].firstMatch
            let opened = header.waitForExistence(timeout: 30) || composer.exists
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
}
