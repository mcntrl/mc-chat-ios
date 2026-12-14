#!/usr/bin/env python3
"""Manual App Store signing for Mission Control Chat, driven by the App Store Connect API.

Why: on the Xcode 27 runner, xcodebuild's own API-key provisioning (-allowProvisioningUpdates) fails with
"Authentication failed", while the same key works fine when called directly. So this script does the
provisioning itself and xcodebuild only signs with what is installed locally.

  setup        bundle IDs + capabilities, the distribution certificate (p12 into $RUNNER_TEMP), one App Store
               profile per target (installed), signing settings added to each target.yml; with ADHOC=true also
               an ad hoc profile per target.
  entitlements run after xcodegen: compares each generated .entitlements with what its profile grants,
               fixes aps-environment, drops keys Apple won't grant, fails clearly if the app group is missing.
  revoke       TestFlight-only runs: revokes the run's temporary certificate. Ad hoc runs: keeps the certificate.

Certificates (MIS-311):
  TestFlight-only runs sign with a temporary Apple Distribution certificate that `revoke` deletes at the end of the
  job. That is safe for TestFlight only: App Store Connect re-signs what it distributes, so uploaded builds keep
  working after the revoke. It is NOT safe for an ad hoc build, which runs only while the certificate it was signed
  with is valid: builds 19 and 20 were signed with the temporary certificate, revoked minutes later, and iOS refused
  build 20 three days on.
  Ad hoc runs (the install page) sign with ONE long-lived Apple Distribution certificate for MC Chat, reused by every
  ad hoc run and never revoked by CI. Its private key is generated on the Studio and lives only there, in
  $MC_CHAT_SIGNING_DIR (default ~/.mc-signing/mc-chat, 0700; key.pem 0600), outside the repo and the build tree,
  never printed or uploaded. A new one is minted only when the stored one is gone at Apple or within 30 days of
  expiry; the old one is left to expire (the rollback copy may still be signed with it). Apple caps distribution
  certificates per team, so MC Chat holds one standing certificate plus, during a TestFlight-only run, one temporary.

Prints names and Apple's answers, never key material.
"""
import base64, json, os, plistlib, re, secrets, sys, time
import jwt, requests
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

API = "https://api.appstoreconnect.apple.com/v1/"
BASE = "com.wearemissioncontrol.chat"
GROUP = "group." + BASE
TARGETS = {"ElementX": BASE, "NSE": BASE + ".nse", "ShareExtension": BASE + ".shareextension"}
CAPS = {"ElementX": ["PUSH_NOTIFICATIONS", "APP_GROUPS"], "NSE": ["APP_GROUPS"], "ShareExtension": ["APP_GROUPS"]}
TMP = os.environ.get("RUNNER_TEMP", "/tmp")
STATE = os.path.join(TMP, "asc_signing.json")
PROFILE_DIR = os.path.expanduser("~/Library/MobileDevice/Provisioning Profiles")
PERSIST_DIR = os.path.expanduser(os.environ.get("MC_CHAT_SIGNING_DIR", "~/.mc-signing/mc-chat"))
PERSIST_KEY = os.path.join(PERSIST_DIR, "key.pem")
PERSIST_CERT = os.path.join(PERSIST_DIR, "cert.json")
RENEW_DAYS = 30
# The live install page; its build.json names the signer serials of the live build and of the rollback copy.
OTA_BUILD_JSON = os.environ.get("MC_CHAT_OTA_BUILD_JSON",
                                "https://missionserver.tail2dabe4.ts.net/mc-chat-ios/build.json")


def profile_name(ident):
    return "MC Chat CI " + ident


def adhoc_name(ident):
    return "MC Chat AdHoc " + ident


def token():
    k = os.environ["ASC_KEY_ID"].strip()
    i = os.environ["ASC_ISSUER_ID"].strip()
    p = os.environ["ASC_KEY_P8"].strip() + "\n"
    now = int(time.time())
    return jwt.encode({"iss": i, "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"}, p,
                      algorithm="ES256", headers={"kid": k})


def call(method, path, body=None, params=None, fatal=True):
    r = requests.request(method, API + path, json=body, params=params,
                         headers={"Authorization": "Bearer " + token()}, timeout=60)
    if r.status_code >= 300:
        msg = f"{method} {path} -> {r.status_code} {r.text[:700]}"
        if fatal:
            print("::error::" + msg)
            sys.exit(1)
        print("warning: " + msg)
        return None
    return r.json() if r.text else {}


def bundle_id(ident):
    d = call("GET", "bundleIds", params={"filter[identifier]": ident, "limit": 200})["data"]
    for b in d:
        if b["attributes"]["identifier"] == ident:
            return b["id"]
    name = "MC Chat " + (ident[len(BASE) + 1:] or "app")
    b = call("POST", "bundleIds", {"data": {"type": "bundleIds", "attributes": {
        "identifier": ident, "name": name.replace(".", " "), "platform": "IOS"}}})["data"]
    print(f"  created bundle id {ident}")
    return b["id"]


def setup():
    devs = call("GET", "devices", params={"limit": 200})["data"]
    print(f"devices registered: {len(devs)}: " + ", ".join(
        f"{d['attributes']['name']} ({d['attributes'].get('model') or d['attributes'].get('deviceClass')}, {d['attributes']['status']})" for d in devs))

    ids = {}
    for t, ident in TARGETS.items():
        bid = bundle_id(ident)
        ids[t] = bid
        have = {c["attributes"]["capabilityType"] for c in
                call("GET", f"bundleIds/{bid}/bundleIdCapabilities")["data"]}
        print(f"  {ident}: capabilities {sorted(have)}")
        for cap in CAPS[t]:
            if cap not in have:
                ok = call("POST", "bundleIdCapabilities", {"data": {"type": "bundleIdCapabilities",
                          "attributes": {"capabilityType": cap},
                          "relationships": {"bundleId": {"data": {"type": "bundleIds", "id": bid}}}}}, fatal=False)
                print(f"    enable {cap}: {'ok' if ok else 'refused'}")

    persistent = os.environ.get("ADHOC") == "true"
    if persistent:
        # MIS-311: the install-page build must outlive the run, so ad hoc runs sign with the standing certificate.
        cert_id, key, cert = standing_certificate()
    else:
        # Temporary distribution certificate; revoked by `revoke` at the end of the job (TestFlight only).
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cert_id, cert = new_certificate(key)
    identity = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value
    serial = format(cert.serial_number, "X")
    print(f"{'standing ad hoc' if persistent else 'temporary'} certificate: '{identity}' serial {serial} "
          f"(expires {_expiry(cert):%Y-%m-%d})")
    pw = secrets.token_hex(16)
    # Legacy 3DES/SHA1 PKCS12: macOS `security import` can't read OpenSSL 3's default AES p12.
    enc = (serialization.PrivateFormat.PKCS12.encryption_builder().kdf_rounds(50000)
           .key_cert_algorithm(pkcs12.PBES.PBESv1SHA1And3KeyTripleDESCBC).hmac_hash(hashes.SHA1()).build(pw.encode()))
    with open(os.path.join(TMP, "dist.p12"), "wb") as f:
        f.write(pkcs12.serialize_key_and_certificates(b"MC Chat CI", key, cert, None, enc))

    os.makedirs(PROFILE_DIR, exist_ok=True)
    profiles = {}
    for t, ident in TARGETS.items():
        name = profile_name(ident)
        for old in call("GET", "profiles", params={"filter[name]": name, "limit": 50})["data"]:
            call("DELETE", f"profiles/{old['id']}", fatal=False)
        p = call("POST", "profiles", {"data": {"type": "profiles",
                 "attributes": {"name": name, "profileType": "IOS_APP_STORE"},
                 "relationships": {"bundleId": {"data": {"type": "bundleIds", "id": ids[t]}},
                                   "certificates": {"data": [{"type": "certificates", "id": cert_id}]}}}})["data"]
        raw = base64.b64decode(p["attributes"]["profileContent"])
        with open(os.path.join(PROFILE_DIR, p["attributes"]["uuid"] + ".mobileprovision"), "wb") as f:
            f.write(raw)
        ents = plist_of(raw)["Entitlements"]
        profiles[t] = {"name": name, "entitlements": ents}
        print(f"  profile '{name}': grants {sorted(ents)}; groups {ents.get('com.apple.security.application-groups')}")

        # Signing settings for this target only (command-line overrides would also hit the SPM packages).
        spec = f"{t}/SupportingFiles/target.yml"
        s = open(spec).read()
        m = re.search(r"\n    settings:\n      base:\n", s)
        assert m, spec
        add = (f"        CODE_SIGN_STYLE: Manual\n        CODE_SIGN_IDENTITY: \"{identity}\"\n"
               f"        PROVISIONING_PROFILE_SPECIFIER: \"{name}\"\n")
        open(spec, "w").write(s[:m.end()] + add + s[m.end():])

    # MIS-294: ad hoc lane for the iPhone install page. Same distribution certificate and the same archive, re-signed
    # at export with an IOS_AD_HOC profile per target that lists every enabled iPhone/iPad on the team.
    if os.environ.get("ADHOC") == "true":
        phones = [d for d in devs if d["attributes"]["status"] == "ENABLED"
                  and d["attributes"].get("platform") in ("IOS", "UNIVERSAL")
                  and d["attributes"].get("deviceClass") in ("IPHONE", "IPAD", "IPOD")]
        print(f"ad hoc devices: {len(phones)}")
        for t, ident in TARGETS.items():
            name = adhoc_name(ident)
            for old in call("GET", "profiles", params={"filter[name]": name, "limit": 50})["data"]:
                call("DELETE", f"profiles/{old['id']}", fatal=False)
            p = call("POST", "profiles", {"data": {"type": "profiles",
                     "attributes": {"name": name, "profileType": "IOS_APP_ADHOC"},
                     "relationships": {"bundleId": {"data": {"type": "bundleIds", "id": ids[t]}},
                                       "certificates": {"data": [{"type": "certificates", "id": cert_id}]},
                                       "devices": {"data": [{"type": "devices", "id": d["id"]} for d in phones]}}}})["data"]
            raw = base64.b64decode(p["attributes"]["profileContent"])
            with open(os.path.join(PROFILE_DIR, p["attributes"]["uuid"] + ".mobileprovision"), "wb") as f:
                f.write(raw)
            pl = plist_of(raw)
            ents = pl["Entitlements"]
            print(f"  profile '{name}': devices {len(pl.get('ProvisionedDevices', []))}; "
                  f"aps {ents.get('aps-environment')}; groups {ents.get('com.apple.security.application-groups')}")
        with open(os.path.join(TMP, "ExportOptions-adhoc.plist"), "wb") as f:
            plistlib.dump({"method": "release-testing", "teamID": os.environ["TEAM_ID"],
                           "signingStyle": "manual", "signingCertificate": identity,
                           "provisioningProfiles": {ident: adhoc_name(ident) for ident in TARGETS.values()},
                           "manageAppVersionAndBuildNumber": False, "compileBitcode": False, "thinning": "<none>"}, f)

    json.dump({"cert_id": cert_id, "serial": serial, "persistent": persistent, "p12_password": pw,
               "identity": identity, "profiles": profiles},
              open(STATE, "w"), default=str)
    with open(os.path.join(TMP, "ExportOptions.plist"), "wb") as f:
        plistlib.dump({"method": "app-store-connect", "destination": "export", "teamID": os.environ["TEAM_ID"],
                       "signingStyle": "manual", "signingCertificate": identity,
                       "provisioningProfiles": {ident: profile_name(ident) for ident in TARGETS.values()},
                       "manageAppVersionAndBuildNumber": False, "uploadSymbols": True,
                       "testFlightInternalTestingOnly": False}, f)


def new_certificate(key):
    """Create an Apple Distribution certificate for `key`; returns (Apple id, x509 cert)."""
    csr = (x509.CertificateSigningRequestBuilder()
           .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "MC Chat CI"),
                                    x509.NameAttribute(NameOID.COUNTRY_NAME, "GB")]))
           .sign(key, hashes.SHA256()))
    csr_pem = csr.public_bytes(serialization.Encoding.PEM).decode()
    c = call("POST", "certificates", {"data": {"type": "certificates", "attributes": {
        "csrContent": csr_pem, "certificateType": "DISTRIBUTION"}}}, fatal=False)
    if c is None:
        c = call("POST", "certificates", {"data": {"type": "certificates", "attributes": {
            "csrContent": csr_pem, "certificateType": "IOS_DISTRIBUTION"}}})
    print(f"  created {c['data']['attributes']['certificateType']} certificate {c['data']['id']}")
    der = base64.b64decode(c["data"]["attributes"]["certificateContent"])
    return c["data"]["id"], x509.load_der_x509_certificate(der)


def _expiry(cert):
    """notAfter as an aware UTC datetime (cryptography < 42 has only the naive not_valid_after)."""
    na = getattr(cert, "not_valid_after_utc", None)
    if na is None:
        from datetime import timezone
        na = cert.not_valid_after.replace(tzinfo=timezone.utc)
    return na


def _norm(serial):
    return str(serial or "").upper().lstrip("0")


def _pub(k):
    return k.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)


def standing_certificate():
    """The long-lived ad hoc certificate (MIS-311): reuse the stored one while Apple still has it, else mint one.

    Returns (Apple id, private key, x509 cert). The key leaves PERSIST_DIR only inside this run's p12 (RUNNER_TEMP,
    deleted after import) and the run's own keychain (deleted by studio_ci.sh cleanup)."""
    os.makedirs(PERSIST_DIR, mode=0o700, exist_ok=True)
    os.chmod(PERSIST_DIR, 0o700)
    if os.path.exists(PERSIST_KEY) and os.path.exists(PERSIST_CERT):
        key = serialization.load_pem_private_key(open(PERSIST_KEY, "rb").read(), None)
        cid = json.load(open(PERSIST_CERT))["cert_id"]
        r = call("GET", f"certificates/{cid}", fatal=False)
        if r and r.get("data"):
            cert = x509.load_der_x509_certificate(base64.b64decode(r["data"]["attributes"]["certificateContent"]))
            left = (_expiry(cert).timestamp() - time.time()) / 86400
            if _pub(cert) != _pub(key):
                print("::warning::stored ad hoc key does not match its certificate at Apple; minting a new one")
            elif left < RENEW_DAYS:
                print(f"standing certificate expires in {left:.0f} days; minting its successor (the old one is kept)")
            else:
                print(f"reusing the standing ad hoc certificate {cid} ({left:.0f} days left)")
                return cid, key, cert
        else:
            print("::warning::the standing ad hoc certificate is gone at Apple (revoked or deleted); minting a new one")
    else:
        print("no standing ad hoc certificate on this machine yet; minting one")
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    tmp_key = PERSIST_KEY + ".new"
    fd = os.open(tmp_key, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                  serialization.NoEncryption()))
    cid, cert = new_certificate(key)
    os.replace(tmp_key, PERSIST_KEY)
    fd = os.open(PERSIST_CERT, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"cert_id": cid, "serial": format(cert.serial_number, "X"),
                   "expires": _expiry(cert).isoformat(),
                   "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, f, indent=2)
    print(f"standing ad hoc certificate {cid} stored on this machine (key 0600 in {PERSIST_DIR})")
    return cid, key, cert


def protected_serials():
    """Serials that must never be revoked: the standing certificate, and the signers the install page reports for
    its live build and rollback copy (best effort: the page is tailnet-only)."""
    keep = set()
    if os.path.exists(PERSIST_CERT):
        keep.add(_norm(json.load(open(PERSIST_CERT)).get("serial")))
    try:
        b = requests.get(OTA_BUILD_JSON, timeout=15).json()
        keep |= {_norm(b.get(k)) for k in ("signer_serial", "rollback_signer_serial")}
    except Exception as e:  # noqa: BLE001 - optional source; the persistent flag is the primary guard
        print(f"warning: install page build.json not reachable ({type(e).__name__}); local checks only")
    return keep - {""}


def plist_of(raw):
    a, b = raw.index(b"<?xml"), raw.index(b"</plist>") + len(b"</plist>")
    return plistlib.loads(raw[a:b])


def entitlements():
    st = json.load(open(STATE))
    missing_group = []
    for t in TARGETS:
        path = f"{t}/SupportingFiles/{t}.entitlements"
        d = plistlib.load(open(path, "rb"))
        grants = st["profiles"][t]["entitlements"]
        for k in list(d):
            if k == "aps-environment":
                if k in grants:
                    d[k] = grants[k]
                else:
                    print(f"  {t}: profile has no push; dropping aps-environment"); d.pop(k)
            elif k == "com.apple.security.application-groups":
                if GROUP not in (grants.get(k) or []):
                    missing_group.append(t)
            elif k in ("keychain-access-groups", "com.apple.security.app-sandbox", "com.apple.security.network.client"):
                pass
            elif k not in grants:
                print(f"  {t}: Apple doesn't grant {k}; dropping it"); d.pop(k)
        plistlib.dump(d, open(path, "wb"))
        print(f"  {t}: signing with {sorted(d)}")
    if missing_group:
        print(f"::error::APP GROUP NOT ASSIGNED: {GROUP} is not in the profiles for {missing_group}. "
              "It has to be created on developer.apple.com (Identifiers > App Groups) and ticked on those App IDs; "
              "the API key can't do that.")
        sys.exit(3)


def revoke():
    if not os.path.exists(STATE):
        print("nothing to revoke"); return
    st = json.load(open(STATE))
    cid, serial = st["cert_id"], _norm(st.get("serial"))
    if st.get("persistent"):
        print(f"ad hoc run: standing certificate {serial} kept (it signs the install-page build); nothing revoked")
        return
    standing = json.load(open(PERSIST_CERT)).get("cert_id") if os.path.exists(PERSIST_CERT) else None
    if cid == standing or not serial or serial in protected_serials():
        print(f"::warning::NOT revoking {serial or cid}: it is the standing certificate or signs a published build")
        return
    call("DELETE", f"certificates/{cid}", fatal=False)
    print(f"temporary certificate {serial} revoked (TestFlight-only run; App Store Connect re-signs uploaded builds)")


if __name__ == "__main__":
    {"setup": setup, "entitlements": entitlements, "revoke": revoke}[sys.argv[1]]()
