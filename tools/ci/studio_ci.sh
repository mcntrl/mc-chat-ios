#!/bin/bash
# Mac Studio self-hosted runner helpers (MIS-282). Copied from missioncontrolceo/capsule tools/ios/studio_ci.sh;
# MC Chat additions: the signing keychain, provisioning profiles and altool key are tracked and removed too.
# The Studio ("groundstation") is persistent and shared by
# several repos (Astrocast, Capsule, Shuttle Mail, Rocket, MC Chat), unlike the fresh hosted VMs these workflows were
# written for. So every iOS job:
#   1. takes one machine-wide lock before touching a simulator or the keychain (no overlapping simulator runs
#      across repos; the dev-cert revoke can only tell its own certificate apart when nobody else is signing),
#   2. creates its own simulator (ci-<run id>-<name>) instead of reusing a shared one, and deletes it at the end,
#   3. cleans up in an `if: always()` step, so a failed or cancelled run leaves no simulator, build tree,
#      key file or development identity behind, and releases the lock.
# A run killed outright (runner restart) leaves a stale lock; it is broken after LOCK_STALE_MIN, and the next
# run's `lock` sweeps any ci-* simulators left behind.
#
# Usage (from a workflow step):
#   studio_ci.sh preflight             Xcode selected + first launch done + an iOS simulator runtime present
#   studio_ci.sh lock                  wait for the machine lock (LOCK_WAIT_MIN), record the identity baseline
#   studio_ci.sh sim <name> [prefer]   create ci-<run>-<name> on the newest iOS runtime; prints its UDID.
#                                      prefer = comma list of name fragments tried in order (default Duo,Pro Max)
#   studio_ci.sh cleanup               delete this run's simulators and build trees, release the lock
set -uo pipefail

LOCK_ROOT="${CI_LOCK_ROOT:-$HOME/.ci-locks}"
LOCK="$LOCK_ROOT/ios-studio"
LOCK_WAIT_MIN="${LOCK_WAIT_MIN:-40}"
LOCK_STALE_MIN="${LOCK_STALE_MIN:-100}"
RUN="${GITHUB_RUN_ID:-local}-${GITHUB_RUN_ATTEMPT:-1}"
OWNER="${GITHUB_REPOSITORY:-local}#${RUN}"
TMP="${RUNNER_TEMP:-${TMPDIR:-/tmp}}"
PROFILES="${CI_PROFILES_DIR:-$HOME/Library/MobileDevice/Provisioning Profiles}"
ASC_KEYS="${CI_ASC_KEYS_DIR:-$HOME/.appstoreconnect/private_keys}"
SIGN_KC="$TMP/sign.keychain-db"

say() { echo "studio_ci: $*"; }

preflight() {
  local dev; dev=$(xcode-select -p 2>/dev/null) || { echo "::error::no Xcode selected on the runner"; return 1; }
  say "developer dir $dev"
  xcodebuild -version || return 1
  if ! xcodebuild -checkFirstLaunchStatus > /dev/null 2>&1; then
    echo "::error::Xcode first launch is not done on $(hostname -s): run 'sudo xcodebuild -runFirstLaunch' at the Mac (needs an admin password; the runner has no sudo)"
    return 1
  fi
  if ! xcrun simctl list runtimes -j 2>/dev/null | python3 -c '
import json, sys
r = [x for x in json.load(sys.stdin)["runtimes"] if x.get("platform") == "iOS" and x.get("isAvailable")]
print("iOS runtimes:", ", ".join(x["name"] for x in r) or "none", file=sys.stderr)
sys.exit(0 if r else 1)'; then
    echo "::error::no iOS simulator runtime on $(hostname -s): install one (Xcode > Settings > Components, or 'xcodebuild -downloadPlatform iOS')"
    return 1
  fi
}

lock() {
  mkdir -p "$LOCK_ROOT"
  local waited=0
  while ! mkdir "$LOCK" 2>/dev/null; do
    local holder age
    holder=$(cat "$LOCK/owner" 2>/dev/null || echo "?")
    age=$(( ($(date +%s) - $(date -r "$LOCK" +%s 2>/dev/null || date +%s)) / 60 ))  # date -r: BSD and GNU
    if [ "$holder" = "$OWNER" ]; then say "lock already ours"; break; fi
    if [ "$age" -ge "$LOCK_STALE_MIN" ]; then
      echo "::warning::breaking a stale Studio lock held by $holder for $age min"
      rm -rf "$LOCK"; continue
    fi
    if [ "$waited" -ge $((LOCK_WAIT_MIN * 60)) ]; then
      echo "::error::Studio busy: lock held by $holder for $age min; gave up after $LOCK_WAIT_MIN min"; return 1
    fi
    [ $((waited % 120)) -eq 0 ] && say "waiting for the Studio lock (held by $holder, $age min)"
    sleep 15; waited=$((waited + 15))
  done
  echo "$OWNER" > "$LOCK/owner"; date -u +%FT%TZ > "$LOCK/since"
  say "lock taken by $OWNER"
  # Leftovers from a run that was killed before its clean-up: no other job can be using a simulator now.
  sweep_sims "ci-"
  # Development identities present before this run; the revoke step treats anything new as this run's.
  security find-certificate -a -c "Apple Development" -Z 2>/dev/null | awk '/SHA-1 hash:/{print $3}' \
    > "$TMP/identity-baseline.txt" || true
  say "codesigning identities before this run: $(wc -l < "$TMP/identity-baseline.txt" | tr -d ' ')"
  # MC Chat signs with its own keychain added to the user's search list: record the list to restore it, and the
  # profiles and App Store Connect key files already present, so clean-up removes only what this run added.
  security list-keychains -d user | tr -d '" ' | sed '/^$/d' > "$TMP/keychains-before.txt" || true
  ls -1 "$PROFILES" 2>/dev/null > "$TMP/profiles-before.txt" || true
  ls -1 "$ASC_KEYS" 2>/dev/null > "$TMP/asckeys-before.txt" || true
}

# Remove files in dir $1 whose names are not in baseline $2 (top level only).
remove_new() {
  local dir="$1" base="$2" f n=0
  [ -d "$dir" ] && [ -f "$base" ] || return 0
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    grep -qxF -- "$f" "$base" && continue
    rm -f -- "$dir/$f" && n=$((n + 1))
  done < <(ls -1 "$dir")
  say "removed $n new file(s) from $dir"
}

sweep_sims() {
  local prefix="$1"
  xcrun simctl list devices -j 2>/dev/null | python3 -c '
import json, sys
p = sys.argv[1]
try: devices = json.load(sys.stdin)["devices"]
except Exception: devices = {}
for devs in devices.values():
    for d in devs:
        if d["name"].startswith(p): print(d["udid"], d["name"])' "$prefix" | while read -r udid name; do
    xcrun simctl shutdown "$udid" > /dev/null 2>&1 || true
    xcrun simctl delete "$udid" > /dev/null 2>&1 && say "deleted simulator $name" || say "could not delete $name"
  done
}

sim() {
  local name="ci-$RUN-$1" prefer="${2:-Duo,Pro Max}"
  xcrun simctl list runtimes -j | python3 -c '
import json, sys, re
prefer = [p for p in sys.argv[1].split(",") if p]
rts = [x for x in json.load(sys.stdin)["runtimes"] if x.get("platform") == "iOS" and x.get("isAvailable")]
rts.sort(key=lambda r: [int(n) for n in re.findall(r"\d+", r.get("version", "0"))])
r = rts[-1]
phones = [t for t in r.get("supportedDeviceTypes", []) if t["name"].startswith("iPhone")]
num = lambda t: [int(n) for n in re.findall(r"\d+", t["name"])] or [0]
pick = None
for want in prefer:
    c = [t for t in phones if want in t["name"]]
    if c: pick = max(c, key=num); break
pick = pick or max(phones, key=num)
print(pick["name"], r["name"], file=sys.stderr)
print(pick["identifier"], r["identifier"])' "$prefer" > "$TMP/sim-pick.txt" || return 1
  local dt rt; read -r dt rt < "$TMP/sim-pick.txt"
  xcrun simctl create "$name" "$dt" "$rt"
}

cleanup() {
  sweep_sims "ci-$RUN-"
  local d
  # MC Chat: restore the keychain search list and delete the run's signing keychain (temporary distribution key).
  if [ -s "$TMP/keychains-before.txt" ]; then
    # shellcheck disable=SC2046
    security list-keychains -d user -s $(cat "$TMP/keychains-before.txt") && say "keychain search list restored"
  fi
  if [ -e "$SIGN_KC" ]; then security delete-keychain "$SIGN_KC" 2>/dev/null || rm -f "$SIGN_KC"; say "signing keychain deleted"; fi
  rm -f "$TMP"/*.p12 "$TMP/asc_signing.json" 2>/dev/null || true
  # Only while the lock is ours: the baselines were taken under it, so anything new since is this run's.
  if [ "$(cat "$LOCK/owner" 2>/dev/null)" = "$OWNER" ]; then
    remove_new "$PROFILES" "$TMP/profiles-before.txt"
    remove_new "$ASC_KEYS" "$TMP/asckeys-before.txt"
  fi
  for d in ios iosApp .; do  # iosApp: Shuttle Mail; . : MC Chat builds into build/ at the repo root
    [ -d "${GITHUB_WORKSPACE:-.}/$d" ] || continue
    rm -rf "${GITHUB_WORKSPACE:-.}/$d/build" "${GITHUB_WORKSPACE:-.}/$d/build-rel" 2>/dev/null || true
    find "${GITHUB_WORKSPACE:-.}/$d" -maxdepth 2 -name .build -type d -prune -exec rm -rf {} + 2>/dev/null || true
  done
  rm -f "$TMP"/*.p8 2>/dev/null || true
  local left; left=$(security find-certificate -a -c "Apple Development" -Z 2>/dev/null | awk '/SHA-1 hash:/{print $3}' \
    | grep -vxF -f "$TMP/identity-baseline.txt" 2>/dev/null | wc -l | tr -d ' ')
  [ "${left:-0}" -gt 0 ] && echo "::warning::$left development identity(ies) from this run still in the keychain"
  if [ "$(cat "$LOCK/owner" 2>/dev/null)" = "$OWNER" ]; then rm -rf "$LOCK"; say "lock released"; fi
  return 0
}

cmd="${1:-}"; shift || true
case "$cmd" in
  preflight) preflight ;;
  lock) lock ;;
  sim) sim "$@" ;;
  cleanup) cleanup ;;
  *) echo "usage: $0 preflight|lock|sim <name> [prefer]|cleanup" >&2; exit 2 ;;
esac
