#!/usr/bin/env python3
"""Publish a Mission Control Chat iOS ad hoc build for over-the-air install (MIS-294; from Capsule's publish_ota.py).

Usage: publish_ota.py <github-run-id> [--expect-build N]   publish; the replaced build becomes the rollback copy
       publish_ota.py --rollback                          swap live and rollback copy (run again to roll forward)
       publish_ota.py --check                             ask Apple (OCSP) about the live and rollback signers now

MIS-311: publishing fails unless the IPA's signing certificate is `good` at Apple OCSP (tools/ota/ipa_signer.py);
build.json records the signer serials of the live build and the rollback copy; a rollback copy whose signer is no
longer good is dropped, and --rollback refuses one.

Downloads the run's `mc-chat-ipa` artifact (mc-testflight.yml with adhoc=true), checks the bundle id, the home-screen
name and that every registered phone is in EVERY embedded profile (app + extensions), and writes MCChat.ipa +
manifest.plist + index.html + icons + build.json into the OTA directory. `tailscale serve` exposes it tailnet-only at
https://missionserver.tail2dabe4.ts.net/mc-chat-ios/ (never Funnel). Prints no secrets.
"""
import io
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ipa_signer  # noqa: E402  (MIS-311: signer + OCSP check)

REPO = "mcntrl/mc-chat-ios"
BASE_URL = "https://missionserver.tail2dabe4.ts.net/mc-chat-ios"
OTA_DIR = Path(os.environ.get("MC_CHAT_OTA_DIR", Path.home() / ".local/share/mc-chat-ios/ota"))
PREV_DIR = OTA_DIR.with_name("ota-prev")
DEVICES = Path.home() / ".hermes/profiles/deke/state/rocket-ios/devices.json"  # same registered phones
REQUIRED = Path(__file__).resolve().parents[1] / "ci/required-udids.txt"
ICON = Path(__file__).resolve().parents[2] / "ElementX/Resources/AppIcon.icon/Assets/AppIcon.png"
BUNDLE_ID = "com.wearemissioncontrol.chat"
HOME_NAME = "Chat"


def token():
    t = os.environ.get("GH_TOKEN")
    if t:
        return t
    f = Path.home() / ".hermes/secrets/github_token"
    if f.exists():
        return f.read_text().strip()
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


TOKEN = token()


class _NoAuthOnRedirect(urllib.request.HTTPRedirectHandler):
    """Artifact downloads redirect to signed blob storage, which rejects our GitHub bearer token."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            new.remove_header("Authorization")
        return new


_opener = urllib.request.build_opener(_NoAuthOnRedirect)


def gh(url, binary=False):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"})
    with _opener.open(req, timeout=300) as r:
        data = r.read()
    return data if binary else json.loads(data)


def profile_of(raw):
    a, b = raw.find(b"<?xml"), raw.find(b"</plist>") + len(b"</plist>")
    return plistlib.loads(raw[a:b])


def main(run_id, expect_build=None):
    run = gh(f"https://api.github.com/repos/{REPO}/actions/runs/{run_id}")
    if run.get("conclusion") != "success":
        sys.exit(f"run {run_id} is {run.get('status')}/{run.get('conclusion')}, not success")
    arts = gh(f"https://api.github.com/repos/{REPO}/actions/runs/{run_id}/artifacts")["artifacts"]
    art = next((a for a in arts if a["name"] == "mc-chat-ipa"), None)
    if not art:
        sys.exit("no mc-chat-ipa artifact on that run (dispatch mc-testflight.yml with adhoc=true)")
    outer = zipfile.ZipFile(io.BytesIO(gh(art["archive_download_url"], binary=True)))
    ipa = outer.read("MCChat.ipa")
    inner = zipfile.ZipFile(io.BytesIO(ipa))
    names = inner.namelist()
    app = next(n.split("/")[1] for n in names if re.match(r"Payload/[^/]+\.app/Info\.plist$", n))
    info = plistlib.loads(inner.read(f"Payload/{app}/Info.plist"))
    version, build = info.get("CFBundleShortVersionString", "?"), info.get("CFBundleVersion", "?")
    if info.get("CFBundleIdentifier") != BUNDLE_ID:
        sys.exit(f"NOT PUBLISHED: unexpected bundle id {info.get('CFBundleIdentifier')}")
    if info.get("CFBundleDisplayName") != HOME_NAME:
        sys.exit(f"NOT PUBLISHED: home-screen name is {info.get('CFBundleDisplayName')!r}, expected {HOME_NAME!r}")
    if expect_build and str(build) != str(expect_build):
        sys.exit(f"NOT PUBLISHED: IPA is build {build}, expected {expect_build}")

    reg = json.loads(DEVICES.read_text()).get("devices", []) if DEVICES.exists() else []
    want = {d["udid"] for d in reg if d.get("udid")}
    if REQUIRED.exists():
        want |= set(re.findall(r"^([0-9A-Fa-f-]{25,40})", REQUIRED.read_text(), re.M))
    # devices.json still lists retired phones that Apple now has DISABLED; required-udids.txt is the live list.
    retired = {d["udid"] for d in reg if d.get("retired") or d.get("disabled")}
    want -= retired
    profiles = [n for n in names if n.endswith("embedded.mobileprovision")]
    devices, expires = 0, None
    for p in profiles:
        prof = profile_of(inner.read(p))
        have = set(prof.get("ProvisionedDevices", []))
        missing = sorted(u for u in want if u not in have)
        where = p.split("/")[-2]
        if missing:
            sys.exit(f"NOT PUBLISHED: {where} profile is missing registered device(s): {', '.join(missing)}")
        aps = prof.get("Entitlements", {}).get("aps-environment")
        print(f"profile {where}: {prof.get('Name')} | devices {len(have)} | aps {aps}")
        if where == app:
            devices, expires = len(have), prof.get("ExpirationDate")
    print(f"profile check: all {len(want)} required device(s) present in {len(profiles)} profile(s)")

    # MIS-311: an ad hoc build runs only while its signing certificate is valid. Refuse to publish otherwise.
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "MCChat.ipa"
        f.write_bytes(ipa)
        signers = ipa_signer.check_ipa(str(f))
    for where, r in signers:
        print(f"signer {where}: {r['serial']} '{r['subject']}' OCSP {r['status']}")
    bad = [w for w, r in signers if r["status"] != "good"]
    serials = sorted({r["serial"] for _, r in signers})
    if bad or not signers or len(serials) != 1:
        sys.exit(f"NOT PUBLISHED: signing certificate not `good` at Apple OCSP for {', '.join(bad) or 'the IPA'} "
                 f"(serials {', '.join(serials)})")
    signer = serials[0]

    tmp = OTA_DIR.with_name("ota.new")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    (tmp / "MCChat.ipa").write_bytes(ipa)
    for n in (57, 512):
        out = tmp / f"icon-{n}.png"
        if os.system(f"magick '{ICON}' -resize {n}x{n} '{out}'") != 0:
            sys.exit("icon render failed")
    manifest = {"items": [{
        "assets": [
            {"kind": "software-package", "url": f"{BASE_URL}/MCChat.ipa?b={build}"},
            {"kind": "display-image", "url": f"{BASE_URL}/icon-57.png"},
            {"kind": "full-size-image", "url": f"{BASE_URL}/icon-512.png"},
        ],
        "metadata": {"bundle-identifier": BUNDLE_ID, "bundle-version": version, "kind": "software",
                     "title": "Mission Control Chat"},
    }]}
    (tmp / "manifest.plist").write_bytes(plistlib.dumps(manifest))
    itms = f"itms-services://?action=download-manifest&url={BASE_URL}/manifest.plist"  # no 2nd '?': iOS ignores it
    built = run.get("updated_at", "")
    (tmp / "index.html").write_text(f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Install Mission Control Chat</title>
<style>body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#16130E;
color:#F2EFE7;font:17px -apple-system,system-ui,sans-serif;text-align:center}}.c{{padding:28px;max-width:420px}}
img{{width:96px;height:96px;border-radius:22px}}h1{{font-size:28px;margin:14px 0 6px}}p{{color:#B8B2A6;line-height:1.45}}
.btn{{display:inline-block;margin:22px 0 8px;padding:16px 34px;border-radius:999px;background:#FF4A1C;color:#16130E;
text-decoration:none;font-weight:700;font-size:19px}}small{{color:#857F74}}ol{{text-align:left;color:#B8B2A6;line-height:1.5}}
</style></head><body><div class="c"><img src="{BASE_URL}/icon-512.png" alt="">
<h1>Mission Control Chat</h1><p>Version {version} (build {build}) &middot; appears on the Home Screen as <b>{HOME_NAME}</b></p>
<a class="btn" href="{itms}">Install Chat</a>
<ol><li>Tap <b>Install Chat</b>, then <b>Install</b>. It replaces the TestFlight copy and keeps you signed in.</li>
<li>Go to the Home Screen and watch the icon finish.</li>
<li>First time only: the icon stays greyed and won't open until <b>Developer Mode</b> is on. Settings &rarr; Privacy &amp; Security &rarr; Developer Mode &rarr; on, restart, confirm.</li></ol>
<small>Mission Control &middot; ad hoc build for registered iPhones &middot; tailnet only &middot; built {built}</small></div></body></html>
""")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    meta = {"run": int(run_id), "version": version, "build": build,
            "home_screen_name": info.get("CFBundleDisplayName"),
            "devices_in_profile": devices, "profile_expires": str(expires),
            "signer_serial": signer, "signer_ocsp_at_publish": "good", "published": stamp}
    (tmp / "build.json").write_text(json.dumps(meta, indent=2))
    live, live_prev = build_of(OTA_DIR), build_of(PREV_DIR)
    if live is not None and live != str(build):
        old_prev = PREV_DIR.with_name("ota-prev.old")
        shutil.rmtree(old_prev, ignore_errors=True)
        if PREV_DIR.exists():
            PREV_DIR.rename(old_prev)
        OTA_DIR.rename(PREV_DIR)
        tmp.rename(OTA_DIR)
        shutil.rmtree(old_prev, ignore_errors=True)
        print(f"rollback copy: build {live} (was {live_prev or 'none'})")
    else:
        old = OTA_DIR.with_name("ota.old")
        shutil.rmtree(old, ignore_errors=True)
        if OTA_DIR.exists():
            OTA_DIR.rename(old)
        tmp.rename(OTA_DIR)
        shutil.rmtree(old, ignore_errors=True)
        print(f"rollback copy unchanged: build {live_prev or 'none'}")
    drop_dead_rollback()
    record_rollback_signer()
    print(f"PUBLISHED Mission Control Chat {version} ({build}) from run {run_id}: {len(ipa)} bytes, "
          f"profile devices={devices}, expires={expires}, signer {signer} (OCSP good)")
    print(f"page: {BASE_URL}/")


def signer_status(d):
    """(serials, all good?) for the IPA in OTA dir d, or (None, False) if there is none."""
    ipa = d / "MCChat.ipa"
    if not ipa.exists():
        return None, False
    res = ipa_signer.check_ipa(str(ipa))
    return sorted({r["serial"] for _, r in res}), bool(res) and all(r["status"] == "good" for _, r in res)


def drop_dead_rollback():
    """A rollback copy whose signer is revoked cannot run on a phone: remove it rather than offer it (MIS-311)."""
    serials, good = signer_status(PREV_DIR)
    if serials is not None and not good:
        b = build_of(PREV_DIR)
        shutil.rmtree(PREV_DIR, ignore_errors=True)
        print(f"rollback copy build {b} DROPPED: its signer {', '.join(serials)} is not good at Apple OCSP")


def record_rollback_signer():
    """Live build.json names the rollback copy's signer too, so CI's revoke step can refuse to touch it."""
    f = OTA_DIR / "build.json"
    meta = json.loads(f.read_text())
    serials, _ = signer_status(PREV_DIR)
    meta["rollback_build"] = build_of(PREV_DIR)
    meta["rollback_signer_serial"] = serials[0] if serials else None
    f.write_text(json.dumps(meta, indent=2))


def check():
    """Ask Apple now whether the live build and the rollback copy are still signed with a good certificate."""
    rc = 0
    for label, d in (("live", OTA_DIR), ("rollback", PREV_DIR)):
        if not (d / "MCChat.ipa").exists():
            print(f"{label}: none"); continue
        print(f"{label}: build {build_of(d)}")
        for where, r in ipa_signer.check_ipa(str(d / "MCChat.ipa")):
            extra = f", revoked {r['revoked_at']}" if r["revoked_at"] else ""
            print(f"  {where}: signer {r['serial']} OCSP {r['status']}{extra}")
            if r["status"] != "good":
                rc = 2
    return rc


def build_of(d):
    try:
        return str(json.loads((d / "build.json").read_text())["build"])
    except (OSError, ValueError, KeyError):
        return None


def rollback():
    live, prev = build_of(OTA_DIR), build_of(PREV_DIR)
    if prev is None or not (PREV_DIR / "MCChat.ipa").exists():
        sys.exit(f"NOT ROLLED BACK: no complete rollback copy in {PREV_DIR}")
    serials, good = signer_status(PREV_DIR)
    if not good:
        sys.exit(f"NOT ROLLED BACK: rollback build {prev} is signed with {', '.join(serials or ['?'])}, "
                 "which is not good at Apple OCSP; it cannot run on a phone")
    swap = OTA_DIR.with_name("ota.swap")
    if swap.exists():
        sys.exit(f"NOT ROLLED BACK: {swap} exists from an interrupted swap; inspect it first")
    OTA_DIR.rename(swap)
    PREV_DIR.rename(OTA_DIR)
    swap.rename(PREV_DIR)
    print(f"ROLLED BACK: live is now build {prev}; rollback copy is now build {live}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--rollback"]:
        rollback()
    elif a == ["--check"]:
        sys.exit(check())
    elif a and a[0].isdigit():
        exp = a[a.index("--expect-build") + 1] if "--expect-build" in a else None
        main(a[0], exp)
    else:
        sys.exit(__doc__)
