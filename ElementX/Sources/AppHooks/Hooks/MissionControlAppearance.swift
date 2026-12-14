//
// Mission Control Chat (MIS-291): themes and alternate app icons. Catalogues + pickers in one file; the upstream
// touch points are listed in MC-FORK.md (grep -rn "MIS-291").
//
// Themes: the house families from Capsule (capsule ios/CapsuleCore Themes.swift, same palettes), paired dark + light
// so the app's Appearance setting (System / Light / Dark) keeps working inside every theme. "Mission Control" is the
// default and is exactly the pre-MIS-291 look: Element's neutrals with MC orange.
//
// App icons: adding one = a line in tools/mc/gen_alt_icons.py, re-run it, then a line in MCAppIcon.all.
//

import Compound
import SwiftUI
import UIKit

// MARK: - Themes

/// Eight colours, 0xAARRGGBB, as Capsule's Palette (minus `secondary`, which Compound has no slot for).
nonisolated struct MCPalette: Hashable, Sendable {
    let background: UInt32
    let surface: UInt32
    let surfaceHigh: UInt32
    let text: UInt32
    let textDim: UInt32
    let accent: UInt32
    let outline: UInt32
}

struct MCTheme: Identifiable, Hashable {
    /// UserDefaults key for the selected theme (UI tests can force one with `-mcTheme <id>`).
    static let defaultsKey = "mcTheme"

    let id: String
    let name: String
    let tagline: String
    /// nil = keep Element's own neutrals (the Mission Control default).
    let dark: MCPalette?
    let light: MCPalette?

    static let missionControl = MCTheme(id: "mission_control", name: "Mission Control",
                                        tagline: "MC orange on ink. The original.", dark: nil, light: nil)

    static let all: [MCTheme] = [
        missionControl,
        MCTheme(id: "freedom_7", name: "Freedom 7", tagline: "Black capsule, retro-rocket orange / Pad 14 concrete",
                dark: .init(background: 0xFF0E0F11, surface: 0xFF17191C, surfaceHigh: 0xFF222529, text: 0xFFF4F2EE, textDim: 0xFF9A9894, accent: 0xFFFF7A2E, outline: 0xFF2E3135),
                light: .init(background: 0xFFF0EEEA, surface: 0xFFE5E2DC, surfaceHigh: 0xFFD8D4CC, text: 0xFF1B1916, textDim: 0xFF5E5951, accent: 0xFFB82D1A, outline: 0xFFCCC7BE)),
        MCTheme(id: "liberty_bell_7", name: "Liberty Bell 7", tagline: "Atlantic deep blue / EVA suit and NASA blue",
                dark: .init(background: 0xFF07111F, surface: 0xFF0E1A2C, surfaceHigh: 0xFF17253B, text: 0xFFE6EDF6, textDim: 0xFF8798AE, accent: 0xFFD9A15A, outline: 0xFF213149),
                light: .init(background: 0xFFF2EFE7, surface: 0xFFE9E5DA, surfaceHigh: 0xFFDDD8CA, text: 0xFF16130E, textDim: 0xFF655E51, accent: 0xFF1F4FC9, outline: 0xFFD3CDBD)),
        MCTheme(id: "friendship_7", name: "Friendship 7", tagline: "Sunrise gold on night blue / Skylab cream",
                dark: .init(background: 0xFF0A1024, surface: 0xFF111933, surfaceHigh: 0xFF1B2545, text: 0xFFEEF0FA, textDim: 0xFF939BBA, accent: 0xFFFFC94A, outline: 0xFF263256),
                light: .init(background: 0xFFF5EEDC, surface: 0xFFECE3CC, surfaceHigh: 0xFFE0D5B8, text: 0xFF2A2418, textDim: 0xFF6F6349, accent: 0xFF9C5F0E, outline: 0xFFD6CAAA)),
        MCTheme(id: "sigma_7", name: "Sigma 7", tagline: "Graphite and instrument cyan / Splashdown foam",
                dark: .init(background: 0xFF0C1013, surface: 0xFF141A1E, surfaceHigh: 0xFF1E262B, text: 0xFFE7EEF1, textDim: 0xFF8C9AA2, accent: 0xFF4FD6E8, outline: 0xFF29333A),
                light: .init(background: 0xFFEFF5F7, surface: 0xFFE3ECEF, surfaceHigh: 0xFFD5E1E6, text: 0xFF0E1B22, textDim: 0xFF4D6069, accent: 0xFF00786C, outline: 0xFFC7D5DB)),
        MCTheme(id: "deep_field", name: "Deep Field", tagline: "Violet nebula / White Room cobalt",
                dark: .init(background: 0xFF0E0A1A, surface: 0xFF171127, surfaceHigh: 0xFF231A37, text: 0xFFEDE7FA, textDim: 0xFF9F94BC, accent: 0xFFB38CFF, outline: 0xFF2F2546),
                light: .init(background: 0xFFFFFFFF, surface: 0xFFF4F5F8, surfaceHigh: 0xFFE8EAF0, text: 0xFF10131A, textDim: 0xFF5D6578, accent: 0xFF2119FF, outline: 0xFFDDE0E8)),
        MCTheme(id: "voyager", name: "Voyager", tagline: "Golden record on the dark / Aurora 7 dawn paper",
                dark: .init(background: 0xFF000000, surface: 0xFF0F0C05, surfaceHigh: 0xFF1C170B, text: 0xFFF7EFDC, textDim: 0xFFA69A7E, accent: 0xFFFFB020, outline: 0xFF292110),
                light: .init(background: 0xFFF6F7F2, surface: 0xFFEBEEE5, surfaceHigh: 0xFFDFE4D7, text: 0xFF142019, textDim: 0xFF56645A, accent: 0xFF13805A, outline: 0xFFD3D9CB)),
        MCTheme(id: "vacuum", name: "Vacuum", tagline: "True black, nothing but signal / Tranquility grey",
                dark: .init(background: 0xFF000000, surface: 0xFF0B0B0B, surfaceHigh: 0xFF161616, text: 0xFFF0F0F0, textDim: 0xFF8C8C8C, accent: 0xFFE8E8E8, outline: 0xFF202020),
                light: .init(background: 0xFFEDEDEB, surface: 0xFFE2E2DF, surfaceHigh: 0xFFD5D5D1, text: 0xFF1A1A1A, textDim: 0xFF5E5E5A, accent: 0xFF3A5F96, outline: 0xFFCACAC6))
    ]

    static func with(id: String?) -> MCTheme {
        all.first { $0.id == id } ?? missionControl
    }
}

/// The token map: every Compound token a theme drives. Kept as data so the unit test can check that every theme
/// resolves every entry in both styles.
enum MCThemeTokens {
    typealias Pair = (KeyPath<CompoundColorTokens, Color>, KeyPath<CompoundUIColorTokens, UIColor> & Sendable)

    static var accent: [Pair] { [
        (\.textActionAccent, \.textActionAccent), (\.iconAccentPrimary, \.iconAccentPrimary),
        (\.iconAccentTertiary, \.iconAccentTertiary), (\.borderAccentPrimary, \.borderAccentPrimary),
        (\.bgAccentRest, \.bgAccentRest), (\.textBadgeAccent, \.textBadgeAccent),
        (\.borderAccentSubtle, \.borderAccentSubtle)
    ] }
    static var accentDeep: [Pair] { [(\.bgAccentHovered, \.bgAccentHovered), (\.bgAccentPressed, \.bgAccentPressed)] }
    static var accentSubtle: [Pair] { [(\.bgAccentSelected, \.bgAccentSelected), (\.bgAccentSubtle, \.bgAccentSubtle),
                                       (\.bgBadgeAccent, \.bgBadgeAccent)] }
    /// Surface/text tokens, only overridden by themes that carry palettes.
    static var surfaces: [(Pair, KeyPath<MCPalette, UInt32> & Sendable)] { [
        ((\.bgCanvasDefault, \.bgCanvasDefault), \.background),
        ((\.bgCanvasDefaultLevel1, \.bgCanvasDefaultLevel1), \.surface),
        ((\.bgSubtleSecondary, \.bgSubtleSecondary), \.surface),
        ((\.bgSubtleSecondaryLevel0, \.bgSubtleSecondaryLevel0), \.surface),
        ((\.bgSubtlePrimary, \.bgSubtlePrimary), \.surfaceHigh),
        ((\.textPrimary, \.textPrimary), \.text),
        ((\.textSecondary, \.textSecondary), \.textDim),
        ((\.iconPrimary, \.iconPrimary), \.text),
        ((\.iconSecondary, \.iconSecondary), \.textDim),
        ((\.iconTertiary, \.iconTertiary), \.textDim),
        ((\.borderInteractiveSecondary, \.borderInteractiveSecondary), \.outline),
        ((\.borderDisabled, \.borderDisabled), \.outline)
    ] }
    /// MIS-308: the chat-list bloom (BloomModifier) and highlighted-message wash. Upstream these are Element green.
    static var subtleStops: [Pair] { [
        (\.gradientSubtleStop1, \.gradientSubtleStop1), (\.gradientSubtleStop2, \.gradientSubtleStop2),
        (\.gradientSubtleStop3, \.gradientSubtleStop3), (\.gradientSubtleStop4, \.gradientSubtleStop4),
        (\.gradientSubtleStop5, \.gradientSubtleStop5), (\.gradientSubtleStop6, \.gradientSubtleStop6)
    ] }
    /// MIS-308: the 'super' button gradient (the compose button on the chat list, Join on room previews). Upstream green.
    static var actionStops: [Pair] { [
        (\.gradientActionStop1, \.gradientActionStop1), (\.gradientActionStop2, \.gradientActionStop2),
        (\.gradientActionStop3, \.gradientActionStop3), (\.gradientActionStop4, \.gradientActionStop4)
    ] }
}

/// MIS-308: gradient stops derived from a theme's accent and background, per style. Nonisolated and pure (resolved
/// colours in, resolved colours out), so the trait providers built from them stay safe on SwiftUI's render thread.
nonisolated enum MCGradient {
    /// Accent strength over the canvas for the six subtle stops, top to bottom. The last stop is fully transparent, so
    /// the bloom fades into the background. Dark is a tint, not a band: about half the light strength.
    static let subtleLight: [CGFloat] = [0.36, 0.21, 0.11, 0.06, 0.03, 0]
    static let subtleDark: [CGFloat] = [0.20, 0.12, 0.07, 0.04, 0.02, 0]

    static func subtle(accent: UIColor, dark: Bool) -> [UIColor] {
        (dark ? subtleDark : subtleLight).map { accent.withAlphaComponent($0) }
    }

    /// Four opaque stops, as Compound's action ramp: pale to deep on light, bright to deep on dark.
    static func action(accent: UIColor, background: UIColor, dark: Bool) -> [UIColor] {
        if dark {
            return [UIColor.white.mcMixed(over: accent, 0.35), accent, accent.mcMixed(over: .black, 0.7), accent.mcMixed(over: background, 0.4)]
        }
        return [accent.mcMixed(over: background, 0.45), accent, accent.mcMixed(over: .black, 0.8), accent.mcMixed(over: .black, 0.55)]
    }
}

nonisolated extension UIColor {
    /// A light/dark colour from two resolved colours. MIS-293: the target defaults to MainActor isolation, so a
    /// `UIColor { traits in ... }` written in main-actor code gets a runtime isolation check, and SwiftUI resolves
    /// colours on its async render thread: build 16 trapped there on leaving a room. Every MC trait provider goes
    /// through here (a nonisolated context, capturing only Sendable colours). Do not write `UIColor { ... }` elsewhere.
    static func mcStyled(dark: UIColor, light: UIColor) -> UIColor {
        UIColor { $0.userInterfaceStyle == .dark ? dark : light }
    }

    convenience init(mcARGB v: UInt32) {
        self.init(red: CGFloat((v >> 16) & 0xFF) / 255, green: CGFloat((v >> 8) & 0xFF) / 255,
                  blue: CGFloat(v & 0xFF) / 255, alpha: CGFloat((v >> 24) & 0xFF) / 255)
    }

    /// `self` laid over `base` at `amount` (0...1), opaque.
    func mcMixed(over base: UIColor, _ amount: CGFloat) -> UIColor {
        var (r1, g1, b1, a1, r2, g2, b2, a2): (CGFloat, CGFloat, CGFloat, CGFloat, CGFloat, CGFloat, CGFloat, CGFloat) = (0, 0, 0, 0, 0, 0, 0, 0)
        getRed(&r1, green: &g1, blue: &b1, alpha: &a1)
        base.getRed(&r2, green: &g2, blue: &b2, alpha: &a2)
        return UIColor(red: r2 + (r1 - r2) * amount, green: g2 + (g1 - g2) * amount, blue: b2 + (b1 - b2) * amount, alpha: 1)
    }
}

extension MCTheme {
    /// A colour that follows light/dark: `pick` reads the palette for the current style.
    func dynamic(_ pick: @escaping @Sendable (MCPalette, Bool) -> UIColor) -> UIColor? {
        guard let dark, let light else { return nil }
        return .mcStyled(dark: pick(dark, true), light: pick(light, false))
    }

    var accentColor: UIColor { dynamic { p, _ in UIColor(mcARGB: p.accent) } ?? MissionControl.orange }
    var accentDeepColor: UIColor { dynamic { p, _ in UIColor(mcARGB: p.accent).mcMixed(over: .black, 0.85) } ?? MissionControl.orangeDeep }
    var accentSubtleColor: UIColor {
        dynamic { p, _ in UIColor(mcARGB: p.accent).mcMixed(over: UIColor(mcARGB: p.background), 0.18) } ?? MissionControl.orangeSubtle
    }
    var bubbleOutgoing: UIColor? { dynamic { p, dark in UIColor(mcARGB: p.accent).mcMixed(over: UIColor(mcARGB: p.background), dark ? 0.26 : 0.16) } }
    var bubbleIncoming: UIColor? { dynamic { p, _ in UIColor(mcARGB: p.surfaceHigh) } }

    /// MIS-308: accent and canvas for one style. Mission Control (no palette) uses MC orange on Element's canvases.
    func gradientBase(dark: Bool) -> (accent: UIColor, background: UIColor) {
        if let palette = dark ? self.dark : light {
            return (UIColor(mcARGB: palette.accent), UIColor(mcARGB: palette.background))
        }
        return (MissionControl.orange, UIColor(mcARGB: dark ? 0xFF101317 : 0xFFFFFFFF))
    }

    /// MIS-308: the six bloom stops, light and dark, for every theme (none is left on Compound's green).
    var subtleStops: [UIColor] {
        let (d, l) = (gradientBase(dark: true), gradientBase(dark: false))
        return zip(MCGradient.subtle(accent: d.accent, dark: true), MCGradient.subtle(accent: l.accent, dark: false))
            .map { UIColor.mcStyled(dark: $0, light: $1) }
    }

    var actionStops: [UIColor] {
        let (d, l) = (gradientBase(dark: true), gradientBase(dark: false))
        return zip(MCGradient.action(accent: d.accent, background: d.background, dark: true),
                   MCGradient.action(accent: l.accent, background: l.background, dark: false))
            .map { UIColor.mcStyled(dark: $0, light: $1) }
    }

    /// Writes the theme into Compound's runtime overrides (both the SwiftUI and UIKit sets). Palette-less themes
    /// clear the surface overrides, so switching back to Mission Control restores Element's neutrals exactly.
    func apply(colors: CompoundColors, uiColors: CompoundUIColors) {
        func set(_ pairs: [MCThemeTokens.Pair], _ color: UIColor?) {
            for (swiftUI, uiKit) in pairs {
                colors.override(swiftUI, with: color.map { Color(uiColor: $0) })
                uiColors.override(uiKit, with: color)
            }
        }
        set(MCThemeTokens.accent, accentColor)
        set(MCThemeTokens.accentDeep, accentDeepColor)
        set(MCThemeTokens.accentSubtle, accentSubtleColor)
        for (pair, slot) in MCThemeTokens.surfaces {
            set([pair], dynamic { p, _ in UIColor(mcARGB: p[keyPath: slot]) })
        }
        for (pair, colour) in zip(MCThemeTokens.subtleStops, subtleStops) { set([pair], colour) }
        for (pair, colour) in zip(MCThemeTokens.actionStops, actionStops) { set([pair], colour) }
        colors.bubbleIncomingOverride = bubbleIncoming.map { Color(uiColor: $0) }
        colors.bubbleOutgoingOverride = bubbleOutgoing.map { Color(uiColor: $0) }
    }
}

/// The selected theme and app icon (main actor; the launch path goes through MissionControlCompoundHook).
@MainActor @Observable
final class MCAppearance {
    static let shared = MCAppearance()

    private(set) var theme: MCTheme = .with(id: UserDefaults.standard.string(forKey: MCTheme.defaultsKey))
    private(set) var iconID: String = UIApplication.shared.alternateIconName.flatMap { MCAppIcon.id(forAlternateName: $0) } ?? MCAppIcon.primary.id

    func select(_ theme: MCTheme) {
        UserDefaults.standard.set(theme.id, forKey: MCTheme.defaultsKey)
        self.theme = theme
        theme.apply(colors: Color.compound, uiColors: UIColor.compound)
        // UIKit chrome reads colours when it draws; nudge every window to redraw now.
        for case let scene as UIWindowScene in UIApplication.shared.connectedScenes {
            for window in scene.windows {
                window.subviews.forEach { $0.setNeedsDisplay() }
                let style = window.overrideUserInterfaceStyle
                window.overrideUserInterfaceStyle = style == .dark ? .light : .dark
                window.overrideUserInterfaceStyle = style
            }
        }
    }

    func select(_ icon: MCAppIcon) {
        guard UIApplication.shared.supportsAlternateIcons else { return }
        Task {
            do {
                try await UIApplication.shared.setAlternateIconName(icon.alternateName)
                iconID = icon.id
            } catch {
                MXLog.error("MC app icon \(icon.id): \(error)")
            }
        }
    }
}

// MARK: - App icons

struct MCAppIcon: Identifiable, Hashable {
    let id: String
    let name: String
    /// nil = the primary icon.
    let alternateName: String?
    var previewName: String { "MCIconPreview-" + id.prefix(1).uppercased() + id.dropFirst() }

    private static func alt(_ id: String, _ name: String) -> MCAppIcon {
        MCAppIcon(id: id, name: name, alternateName: "AppIcon-" + id.prefix(1).uppercased() + id.dropFirst())
    }

    /// MIS-302: Kraft's Astronaut is the primary icon (was Ink, which is now an alternate leading the colourways).
    static let primary = MCAppIcon(id: "astronaut", name: "Astronaut", alternateName: nil)
    /// Each alternate must also be in ASSETCATALOG_COMPILER_ALTERNATE_APPICON_NAMES (ElementX/SupportingFiles/target.yml).
    /// MIS-294: Kraft's skeuomorphic icons (tools/mc/gen_alt_icons.py --skeuo), first in the picker under 'Realistic'.
    /// MIS-312: Gunmetal, Console Black and Go (dark Squawk Box variations) follow Squawk Box.
    static let realistic: [MCAppIcon] = [primary, alt("headset", "Headset"), alt("hotline", "Hotline"), alt("squawkbox", "Squawk Box"),
                                         alt("squawkgunmetal", "Gunmetal"), alt("squawkblack", "Console Black"), alt("squawkgo", "Go"),
                                         alt("commkeys", "Comm Keys"), alt("ptube", "Tube Mail"), alt("crt", "CRT"), alt("patch", "Mission Patch")]
    /// MIS-291: colourways of the MC mark; Ink (the default until MIS-302) leads this group.
    static let markColourways: [MCAppIcon] = [alt("ink", "Ink"), alt("orange", "Orange"), alt("paper", "Paper"), alt("mono", "Mono"),
                                              alt("amber", "Amber"), alt("green", "Green"), alt("ice", "Ice")]
    /// Picker order: Realistic first, then the mark colourways.
    static let groups: [MCAppIconGroup] = [MCAppIconGroup(title: "Realistic", icons: realistic),
                                           MCAppIconGroup(title: "Mission Control", icons: markColourways)]
        .filter { !$0.icons.isEmpty }
    static let all: [MCAppIcon] = realistic + markColourways

    static func id(forAlternateName name: String) -> String? {
        all.first { $0.alternateName == name }?.id
    }
}

struct MCAppIconGroup: Identifiable {
    let title: String
    let icons: [MCAppIcon]
    var id: String { title }
}

// MARK: - Pickers (Settings > Theme, Settings > App icon)

struct MCThemePickerView: View {
    @Environment(\.dismiss) private var dismiss
    let appearance = MCAppearance.shared

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    ForEach(MCTheme.all) { theme in
                        Button { appearance.select(theme) } label: { row(theme) }
                            .accessibilityIdentifier("mc-theme-\(theme.id)")
                    }
                } footer: {
                    Text("Each theme has a light and a dark side; Appearance chooses which.")
                }
            }
            .compoundList()
            .navigationTitle("Theme")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
        }
    }

    private func row(_ theme: MCTheme) -> some View {
        HStack(spacing: 12) {
            swatch(theme)
            VStack(alignment: .leading, spacing: 2) {
                Text(theme.name).font(.compound.bodyLGSemibold).foregroundStyle(.compound.textPrimary)
                Text(theme.tagline).font(.compound.bodySM).foregroundStyle(.compound.textSecondary)
            }
            Spacer()
            if appearance.theme == theme {
                Image(systemName: "checkmark").foregroundStyle(.compound.iconAccentPrimary)
            }
        }
    }

    private func swatch(_ theme: MCTheme) -> some View {
        let dark = theme.dark.map { UIColor(mcARGB: $0.background) } ?? UIColor(red: 0x16 / 255, green: 0x13 / 255, blue: 0x0E / 255, alpha: 1)
        let light = theme.light.map { UIColor(mcARGB: $0.background) } ?? UIColor(red: 0xF2 / 255, green: 0xEF / 255, blue: 0xE7 / 255, alpha: 1)
        let darkAccent = theme.dark.map { UIColor(mcARGB: $0.accent) } ?? MissionControl.orange
        let lightAccent = theme.light.map { UIColor(mcARGB: $0.accent) } ?? MissionControl.orange
        return HStack(spacing: 0) {
            Color(uiColor: dark).overlay(Circle().fill(Color(uiColor: darkAccent)).padding(9))
            Color(uiColor: light).overlay(Circle().fill(Color(uiColor: lightAccent)).padding(9))
        }
        .frame(width: 56, height: 32)
        .clipShape(RoundedRectangle(cornerRadius: 8))
        .overlay(RoundedRectangle(cornerRadius: 8).stroke(Color.compound.borderInteractiveSecondary, lineWidth: 1))
    }
}

struct MCAppIconPickerView: View {
    @Environment(\.dismiss) private var dismiss
    let appearance = MCAppearance.shared
    private let columns = [GridItem(.adaptive(minimum: 84), spacing: 16)]

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 8) {
                    ForEach(MCAppIcon.groups) { group in
                        if MCAppIcon.groups.count > 1 {
                            Text(group.title.uppercased())
                                .font(.compound.bodySMSemibold)
                                .foregroundStyle(.compound.textSecondary)
                                .padding(.horizontal, 20)
                                .padding(.top, 12)
                                .accessibilityAddTraits(.isHeader)
                                .accessibilityIdentifier("mc-icon-group-\(group.title.lowercased())")
                        }
                        LazyVGrid(columns: columns, spacing: 20) {
                            ForEach(group.icons) { icon in
                                Button { appearance.select(icon) } label: { tile(icon) }
                                    .buttonStyle(.plain)
                                    .accessibilityIdentifier("mc-icon-\(icon.id)")
                            }
                        }
                        .padding(.horizontal, 20)
                        .padding(.vertical, 8)
                    }
                }
                .padding(.vertical, 12)
            }
            .background(Color.compound.bgCanvasDefault.ignoresSafeArea())
            .navigationTitle("App icon")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
        }
    }

    private func tile(_ icon: MCAppIcon) -> some View {
        let selected = appearance.iconID == icon.id
        return VStack(spacing: 8) {
            Image(icon.previewName)
                .resizable()
                .frame(width: 72, height: 72)
                .clipShape(RoundedRectangle(cornerRadius: 16, style: .continuous))
                .overlay(RoundedRectangle(cornerRadius: 19, style: .continuous)
                    .stroke(selected ? Color.compound.iconAccentPrimary : .clear, lineWidth: 3)
                    .padding(-3))
            Text(icon.name).font(.compound.bodySM).foregroundStyle(selected ? .compound.textPrimary : .compound.textSecondary)
        }
    }
}
