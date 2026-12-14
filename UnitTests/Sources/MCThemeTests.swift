//
// Mission Control Chat (MIS-291): every theme resolves every token it drives, in light and dark; every app icon in
// the catalogue is built into the app (alternate icon registered + picker preview present).
//

import Compound
@testable import ElementX
import SwiftUI
import Testing
import UIKit

@MainActor
@Suite(.serialized)
final class MCThemeTests {
    private let styles: [UIUserInterfaceStyle] = [.light, .dark]
    // Compound's colour stores are app-wide singletons (no public init): restore the saved theme afterwards.
    private let colors = Color.compound
    private let uiColors = UIColor.compound

    private func restore() {
        MCTheme.with(id: UserDefaults.standard.string(forKey: MCTheme.defaultsKey)).apply(colors: colors, uiColors: uiColors)
    }

    @Test
    func testThemeIDsAreUniqueAndDefaultIsMissionControl() {
        defer { restore() }
        #expect(Set(MCTheme.all.map(\.id)).count == MCTheme.all.count)
        #expect(MCTheme.with(id: nil) == .missionControl)
        #expect(MCTheme.with(id: "no-such-theme") == .missionControl)
        #expect(MCTheme.all.count >= 8)
    }

    @Test
    func testEveryThemeResolvesEveryToken() {
        defer { restore() }
        for theme in MCTheme.all {
            theme.apply(colors: colors, uiColors: uiColors)
            let hasPalette = theme.dark != nil
            #expect(hasPalette == (theme.light != nil), "\(theme.id): needs both a light and a dark palette, or neither")

            var pairs = MCThemeTokens.accent + MCThemeTokens.accentDeep + MCThemeTokens.accentSubtle
            if hasPalette { pairs += MCThemeTokens.surfaces.map(\.0) }
            for style in styles {
                let traits = UITraitCollection(userInterfaceStyle: style)
                for (_, uiKit) in pairs {
                    var a: CGFloat = 0
                    let resolved = uiColors[dynamicMember: uiKit].resolvedColor(with: traits).getRed(nil, green: nil, blue: nil, alpha: &a)
                    #expect(resolved, "\(theme.id) \(uiKit) does not resolve to RGB")
                    #expect(abs(a - 1) < 0.001, "\(theme.id) \(uiKit) is not opaque in \(style.rawValue)")
                }
                if hasPalette, let palette = style == .dark ? theme.dark : theme.light {
                    let canvas = uiColors.bgCanvasDefault.resolvedColor(with: traits)
                    #expect(canvas.isEqual(UIColor(mcARGB: palette.background).resolvedColor(with: traits)),
                                  "\(theme.id): canvas does not follow the palette in \(style.rawValue)")
                    #expect(contrast(UIColor(mcARGB: palette.text), UIColor(mcARGB: palette.background)) > 7,
                                         "\(theme.id): body text contrast below AAA in \(style.rawValue)")
                }
            }
            #expect((colors.bubbleOutgoingOverride != nil) == hasPalette, "\(theme.id): bubbles must follow the theme")
            #expect((colors.bubbleIncomingOverride != nil) == hasPalette, "\(theme.id): bubbles must follow the theme")
        }
    }

    /// MIS-293: SwiftUI resolves colours on its async render thread. A trait provider that inherited main-actor
    /// isolation trapped there (build 16, leaving a room). Resolve every theme colour off the main thread.
    @Test
    func testThemeColoursResolveOffTheMainThread() async {
        defer { restore() }
        var colours: [UIColor] = [MissionControl.orangeSubtle]
        for theme in MCTheme.all {
            theme.apply(colors: colors, uiColors: uiColors)
            colours += [theme.accentColor, theme.accentDeepColor, theme.accentSubtleColor]
            colours += [theme.bubbleIncoming, theme.bubbleOutgoing].compactMap { $0 }
            let pairs = MCThemeTokens.accent + MCThemeTokens.accentDeep + MCThemeTokens.accentSubtle + MCThemeTokens.surfaces.map(\.0)
            colours += pairs.map { uiColors[dynamicMember: $0.1] }
        }
        let all = colours
        let resolved = await Task.detached {
            var count = 0
            for colour in all {
                for style in [UIUserInterfaceStyle.light, .dark] {
                    var alpha: CGFloat = 0
                    if colour.resolvedColor(with: UITraitCollection(userInterfaceStyle: style)).getRed(nil, green: nil, blue: nil, alpha: &alpha) {
                        count += 1
                    }
                }
            }
            return count
        }.value
        #expect(resolved == all.count * 2)
    }

    /// MIS-308: no theme leaves the bloom (subtle) or 'super' button (action) stops on Compound's green, in light or
    /// dark; the bloom is the theme's accent, fades to clear, and is a tint on dark (never a bright band).
    @Test
    func testNoThemeLeavesGradientStopsAtCompoundDefaults() {
        defer { restore() }
        let stock = CompoundUIColorTokens()
        let pairs = MCThemeTokens.subtleStops + MCThemeTokens.actionStops
        #expect(MCThemeTokens.subtleStops.count == 6 && MCThemeTokens.actionStops.count == 4)
        func rgba(_ c: UIColor, _ traits: UITraitCollection) -> [CGFloat] {
            var (r, g, b, a): (CGFloat, CGFloat, CGFloat, CGFloat) = (0, 0, 0, 0)
            c.resolvedColor(with: traits).getRed(&r, green: &g, blue: &b, alpha: &a)
            return [r, g, b, a]
        }
        func same(_ x: [CGFloat], _ y: [CGFloat]) -> Bool { zip(x, y).allSatisfy { abs($0 - $1) < 0.004 } }
        for theme in MCTheme.all {
            theme.apply(colors: colors, uiColors: uiColors)
            for style in styles {
                let traits = UITraitCollection(userInterfaceStyle: style)
                let dark = style == .dark
                for (index, (_, uiKit)) in pairs.enumerated() {
                    let ours = rgba(uiColors[dynamicMember: uiKit], traits)
                    let upstream = rgba(stock[keyPath: uiKit], traits)
                    // The last subtle stop is transparent upstream too: only its colour channels are irrelevant.
                    if index == 5 {
                        #expect(ours[3] == 0, "\(theme.id): bloom must fade to clear in \(style.rawValue)")
                        continue
                    }
                    #expect(!same(ours, upstream), "\(theme.id) \(uiKit) is still Compound's default in \(style.rawValue)")
                }
                let accent = rgba(theme.gradientBase(dark: dark).accent, traits)
                let top = rgba(uiColors.gradientSubtleStop1, traits)
                #expect(same(Array(top.prefix(3)), Array(accent.prefix(3))), "\(theme.id): bloom is not the theme accent (\(style.rawValue))")
                #expect(top[3] <= (dark ? 0.2 : 0.36) + 0.001, "\(theme.id): bloom too strong in \(style.rawValue)")
                let alphas = MCThemeTokens.subtleStops.map { rgba(uiColors[dynamicMember: $0.1], traits)[3] }
                #expect(alphas == alphas.sorted(by: >), "\(theme.id): bloom must fade monotonically (\(style.rawValue))")
                #expect(same(rgba(uiColors.gradientActionStop2, traits), accent), "\(theme.id): action ramp must run through the accent")
            }
            // SwiftUI side carries the same overrides as UIKit.
            for (swiftUI, _) in pairs {
                #expect(colors[dynamicMember: swiftUI] != CompoundColorTokens()[keyPath: swiftUI], "\(theme.id) \(swiftUI) not overridden")
            }
        }
    }

    @Test
    func testSwitchingBackToMissionControlClearsSurfaceOverrides() {
        defer { restore() }
        MCTheme.missionControl.apply(colors: colors, uiColors: uiColors)
        let stock = uiColors.bgCanvasDefault.resolvedColor(with: UITraitCollection(userInterfaceStyle: .dark))
        MCTheme.with(id: "sigma_7").apply(colors: colors, uiColors: uiColors)
        MCTheme.missionControl.apply(colors: colors, uiColors: uiColors)
        #expect(uiColors.bgCanvasDefault.resolvedColor(with: UITraitCollection(userInterfaceStyle: .dark)).isEqual(stock))
        #expect(colors.bubbleOutgoingOverride == nil)
    }

    @Test
    func testEveryAppIconIsBuiltIn() {
        defer { restore() }
        #expect(Set(MCAppIcon.all.map(\.id)).count == MCAppIcon.all.count)
        // MIS-302: Astronaut is the primary icon and leads the picker; Ink stays available as an alternate.
        #expect(MCAppIcon.primary.id == "astronaut" && MCAppIcon.primary.alternateName == nil)
        #expect(MCAppIcon.all.first == MCAppIcon.primary)
        #expect(MCAppIcon.all.first { $0.id == "ink" }?.alternateName == "AppIcon-Ink")
        // MIS-312: the three dark Squawk Box icons sit directly after Squawk Box, with their picker labels.
        let realistic = MCAppIcon.realistic.map(\.id)
        if let squawk = realistic.firstIndex(of: "squawkbox") {
            #expect(Array(realistic[(squawk + 1)...].prefix(3)) == ["squawkgunmetal", "squawkblack", "squawkgo"])
        } else {
            Issue.record("Squawk Box missing from the picker")
        }
        #expect(MCAppIcon.realistic.filter { $0.id.hasPrefix("squawk") && $0.id != "squawkbox" }.map(\.name) == ["Gunmetal", "Console Black", "Go"])
        let icons = Bundle.main.object(forInfoDictionaryKey: "CFBundleIcons") as? [String: Any]
        let alternates = (icons?["CFBundleAlternateIcons"] as? [String: Any]) ?? [:]
        for icon in MCAppIcon.all {
            #expect(UIImage(named: icon.previewName, in: .main, with: nil) != nil, "\(icon.id): no picker preview")
            if let name = icon.alternateName {
                #expect(alternates[name] != nil, "\(name) is not registered (ASSETCATALOG_COMPILER_ALTERNATE_APPICON_NAMES)")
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
