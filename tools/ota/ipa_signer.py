#!/usr/bin/env python3
"""Who signed this IPA, and does Apple still say that certificate is good? (MIS-311)

Usage: ipa_signer.py <MCChat.ipa> [--require-good]     print each bundle's signer serial and its OCSP answer
       ipa_signer.py --serials <MCChat.ipa>            print the signer serial(s) only, one per line

For the app and every extension it reads the CMS signature out of the Mach-O code signature, takes the leaf
certificate (the one issued by Apple's Worldwide Developer Relations CA), and asks that certificate's OCSP responder,
with the WWDR intermediate from the same signature as the issuer:
    openssl ocsp -issuer <wwdr.pem> -cert <signer.pem> -url <cert's OCSP URI> -noverify -no_nonce
--require-good exits 2 unless every bundle answers `good`. Stdlib + the openssl CLI (OpenSSL or LibreSSL), so it runs
on the fleet host (publish_ota.py) and on the Studio runner. Prints no secrets: certificates are public.

Why this exists: an ad hoc build keeps running only while its signing certificate is valid. Build 19 and 20 were
signed with a temporary certificate that CI revoked at the end of the same run; iOS noticed about three days later.
"""
import os
import plistlib
import re
import struct
import subprocess
import sys
import tempfile
import zipfile

LC_CODE_SIGNATURE = 0x1D
CSMAGIC_EMBEDDED_SIGNATURE = 0xFADE0CC0
CSMAGIC_BLOBWRAPPER = 0xFADE0B01
CSSLOT_SIGNATURESLOT = 0x10000


def _thin_slices(data):
    """(offset, length) of each Mach-O slice in a thin or fat binary."""
    magic_be = struct.unpack(">I", data[:4])[0]
    if magic_be in (0xCAFEBABE, 0xCAFEBABF):  # fat; fields are big-endian
        n = struct.unpack(">I", data[4:8])[0]
        out, pos = [], 8
        for _ in range(n):
            if magic_be == 0xCAFEBABE:
                _, _, off, size, _ = struct.unpack(">iiIII", data[pos:pos + 20]); pos += 20
            else:
                _, _, off, size, _, _ = struct.unpack(">iiQQII", data[pos:pos + 32]); pos += 32
            out.append((off, size))
        return out
    return [(0, len(data))]


def cms_of(binary):
    """DER CMS signature blob of the first slice that has one."""
    for off, size in _thin_slices(binary):
        m = binary[off:off + size]
        magic = struct.unpack("<I", m[:4])[0]
        if magic not in (0xFEEDFACF, 0xFEEDFACE):
            continue
        ncmds = struct.unpack("<I", m[16:20])[0]
        pos = 32 if magic == 0xFEEDFACF else 28
        for _ in range(ncmds):
            cmd, cmdsize = struct.unpack("<II", m[pos:pos + 8])
            if cmd == LC_CODE_SIGNATURE:
                dataoff, datasize = struct.unpack("<II", m[pos + 8:pos + 16])
                sb = m[dataoff:dataoff + datasize]
                smagic, _, count = struct.unpack(">III", sb[:12])
                if smagic != CSMAGIC_EMBEDDED_SIGNATURE:
                    raise ValueError("code signature superblob not found")
                for i in range(count):
                    typ, boff = struct.unpack(">II", sb[12 + 8 * i:20 + 8 * i])
                    if typ == CSSLOT_SIGNATURESLOT:
                        bmagic, blen = struct.unpack(">II", sb[boff:boff + 8])
                        if bmagic != CSMAGIC_BLOBWRAPPER:
                            raise ValueError("CMS blob wrapper not found")
                        return sb[boff + 8:boff + blen]
                raise ValueError("binary is ad hoc signed (no CMS signature)")
            pos += cmdsize
    raise ValueError("no LC_CODE_SIGNATURE in binary")


def _ossl(args, data=None):
    r = subprocess.run(["openssl"] + args, input=data, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"openssl {args[0]} failed: {r.stderr.decode(errors='replace')[:300]}")
    return r.stdout.decode(errors="replace")


def _field(pem, flag):
    return _ossl(["x509", "-noout", flag], pem.encode()).strip()


def check_binary(binary, workdir):
    pems = re.findall(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----",
                      _ossl(["pkcs7", "-inform", "DER", "-print_certs"], cms_of(binary)), re.S)
    leaf = wwdr = None
    for p in pems:
        issuer, subject = _field(p, "-issuer"), _field(p, "-subject")
        if "Worldwide Developer Relations" in issuer:
            leaf = p
        elif "Worldwide Developer Relations" in subject:
            wwdr = p
    if not leaf or not wwdr:
        raise ValueError("signer or WWDR intermediate missing from the signature")
    lf, wf = os.path.join(workdir, "signer.pem"), os.path.join(workdir, "wwdr.pem")
    open(lf, "w").write(leaf + "\n"); open(wf, "w").write(wwdr + "\n")
    serial = _field(leaf, "-serial").split("=", 1)[-1].upper().lstrip("0") or "0"
    subject = _field(leaf, "-subject")
    cn = re.search(r"CN\s*=\s*([^,/]+)", subject)
    not_after = _field(leaf, "-enddate").split("=", 1)[-1]
    uri = _field(leaf, "-ocsp_uri")
    out = _ossl(["ocsp", "-issuer", wf, "-cert", lf, "-url", uri, "-noverify", "-no_nonce"])
    m = re.search(r"signer\.pem:\s*(\w+)", out)
    status = m.group(1) if m else "unknown"
    rev = re.search(r"Revocation Time:\s*(.+)", out)
    return {"serial": serial, "subject": (cn.group(1).strip() if cn else subject), "not_after": not_after,
            "ocsp_uri": uri, "status": status, "revoked_at": rev.group(1).strip() if rev else None}


def check_ipa(path):
    """[(bundle name, result dict)] for the app and every extension."""
    z = zipfile.ZipFile(path)
    names = z.namelist()
    bundles = sorted({m.group(1) for n in names
                      for m in [re.match(r"(Payload/[^/]+\.app(?:/PlugIns/[^/]+\.appex)?)/Info\.plist$", n)] if m})
    out = []
    with tempfile.TemporaryDirectory() as td:
        for b in bundles:
            exe = plistlib.loads(z.read(b + "/Info.plist"))["CFBundleExecutable"]
            out.append((b.split("/")[-1], check_binary(z.read(f"{b}/{exe}"), td)))
    return out


def main(argv):
    if argv[:1] == ["--serials"]:
        for s in sorted({r["serial"] for _, r in check_ipa(argv[1])}):
            print(s)
        return 0
    ipa = argv[0]
    results = check_ipa(ipa)
    bad = 0
    for name, r in results:
        extra = f", revoked {r['revoked_at']}" if r["revoked_at"] else ""
        print(f"{name}: signer {r['serial']} '{r['subject']}' (expires {r['not_after']}): OCSP {r['status']}{extra}")
        bad += r["status"] != "good"
    if "--require-good" in argv and (bad or not results):
        print(f"SIGNER NOT GOOD: {bad} of {len(results)} bundle(s) are not `good` at Apple OCSP")
        return 2
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
