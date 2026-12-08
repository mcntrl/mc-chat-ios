//
// Mission Control Chat (MIS-291): every theme resolves every token it drives, in light and dark; every app icon in
// the catalogue is built into the app (alternate icon registered + picker preview present).
//

import Compound
@testable import ElementX
import SwiftUI
import XCTest

@MainActor
final class MCThemeTests: XCTestCase {
    private let styles: [UIUserInterfaceStyle] = [.light, .dark]
    // Compound's colour stores are app-wide singletons (no public init): restore the saved theme afterwards.
    private let colors = Color.compound
    private let uiColors = UIColor.compound

    override func tearDown() {
        MCTheme.with(id: UserDefaults.standard.string(forKey: MCTheme.defaultsKey)).apply(colors: colors, uiColors: uiColors)
    }

    func testThemeIDsAreUniqueAndDefaultIsMissionControl() {
        XCTAssertEqual(Set(MCTheme.all.map(\.id)).count, MCTheme.all.count)
        XCTAssertEqual(MCTheme.with(id: nil), .missionControl)
        XCTAssertEqual(MCTheme.with(id: "no-such-theme"), .missionControl)
        XCTAssertGreaterThanOrEqual(MCTheme.all.count, 8)
    }

    func testEveryThemeResolvesEveryToken() {
        for theme in MCTheme.all {
            theme.apply(colors: colors, uiColors: uiColors)
            let hasPalette = theme.dark != nil
            XCTAssertEqual(hasPalette, theme.light != nil, "\(theme.id): needs both a light and a dark palette, or neither")

            var pairs = MCThemeTokens.accent + MCThemeTokens.accentDeep + MCThemeTokens.accentSubtle
            if hasPalette { pairs += MCThemeTokens.surfaces.map(\.0) }
            for style in styles {
                let traits = UITraitCollection(userInterfaceStyle: style)
                for (_, uiKit) in pairs {
                    var a: CGFloat = 0
                    XCTAssertTrue(uiColors[dynamicMember: uiKit].resolvedColor(with: traits).getRed(nil, green: nil, blue: nil, alpha: &a),
                                  "\(theme.id) \(uiKit) does not resolve to RGB")
                    XCTAssertEqual(a, 1, accuracy: 0.001, "\(theme.id) \(uiKit) is not opaque in \(style.rawValue)")
                }
                if hasPalette, let palette = style == .dark ? theme.dark : theme.light {
                    let canvas = uiColors.bgCanvasDefault.resolvedColor(with: traits)
                    XCTAssertTrue(canvas.isEqual(UIColor(mcARGB: palette.background).resolvedColor(with: traits)),
                                  "\(theme.id): canvas does not follow the palette in \(style.rawValue)")
                    XCTAssertGreaterThan(contrast(UIColor(mcARGB: palette.text), UIColor(mcARGB: palette.background)), 7,
                                         "\(theme.id): body text contrast below AAA in \(style.rawValue)")
                }
            }
            XCTAssertEqual(colors.bubbleOutgoingOverride != nil, hasPalette, "\(theme.id): bubbles must follow the theme")
            XCTAssertEqual(colors.bubbleIncomingOverride != nil, hasPalette, "\(theme.id): bubbles must follow the theme")
        }
    }

    func testSwitchingBackToMissionControlClearsSurfaceOverrides() {
        MCTheme.missionControl.apply(colors: colors, uiColors: uiColors)
        let stock = uiColors.bgCanvasDefault.resolvedColor(with: UITraitCollection(userInterfaceStyle: .dark))
        MCTheme.with(id: "sigma_7").apply(colors: colors, uiColors: uiColors)
        MCTheme.missionControl.apply(colors: colors, uiColors: uiColors)
        XCTAssertTrue(uiColors.bgCanvasDefault.resolvedColor(with: UITraitCollection(userInterfaceStyle: .dark)).isEqual(stock))
        XCTAssertNil(colors.bubbleOutgoingOverride)
    }

    func testEveryAppIconIsBuiltIn() {
        XCTAssertEqual(Set(MCAppIcon.all.map(\.id)).count, MCAppIcon.all.count)
        let icons = Bundle.main.object(forInfoDictionaryKey: "CFBundleIcons") as? [String: Any]
        let alternates = (icons?["CFBundleAlternateIcons"] as? [String: Any]) ?? [:]
        for icon in MCAppIcon.all {
            XCTAssertNotNil(UIImage(named: icon.previewName, in: .main, with: nil), "\(icon.id): no picker preview")
            if let name = icon.alternateName {
                XCTAssertNotNil(alternates[name], "\(name) is not registered (ASSETCATALOG_COMPILER_ALTERNATE_APPICON_NAMES)")
            }
        }
    }

    private func contrast(_ a: UIColor, _ b: UIColor) -> CGFloat {
        func lum(_ c: UIColor) -> CGFloat {
            var r: CGFloat = 0, g: CGFloat = 0, bl: CGFloat = 0
            c.getRed(&r, green: &g, blue: &bl, alpha: nil)
            func ch(_ v: CGFloat) -> CGFloat { v <= 0.03928 ? v / 12.92 : pow((v + 0.055) / 1.055, 2.4) }
            return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(bl)
        }
        let (x, y) = (lum(a), lum(b))
        return (max(x, y) + 0.05) / (min(x, y) + 0.05)
    }
}
