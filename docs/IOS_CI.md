# iOS CI (MIS-282)

Mission Control Chat iOS builds run on the Mac Studio (`groundstation`) through this repo's self-hosted GitHub runner
(`runs-on: [self-hosted, groundstation]`). No build workflow on `main` names a GitHub-hosted macOS runner.
Android is the same machine: see `docs/ANDROID_CI.md` where present (MIS-307).

## Files
- Workflow: `.github/workflows/mc-testflight.yml` (signed archive, TestFlight, ad hoc IPA) and `.github/workflows/mc-screenshots.yml` (unit tests, UI test, screenshots).
- Helpers: `tools/ci/studio_ci.sh`, `tools/ci/required-udids.txt`, `.github/scripts/asc_signing.py`.
- These were merged to `main` on 10 Dec 2026 from `mis-308-chat-bloom (iOS 26.10.8 build 20)` (CI files only, no app code). A push to `main` does not start a build.

## Dispatch
`gh workflow run mc-testflight.yml --ref <branch> -f upload=true -f adhoc=true -f build_number=<n>`

GitHub runs the workflow file from the ref you dispatch, so build from the branch that holds the iOS code
(`main` holds the app code only once that work is accepted and merged). The file must also exist on `main`
for `gh workflow run` to find it; that is what this merge provides.

## What the job does on the Studio
`studio_ci.sh preflight` (Xcode first launch done, iOS SDK 27+, simulator runtime present; optional `xcode` input
selects an Xcode through `DEVELOPER_DIR`, never `sudo xcode-select`) → `studio_ci.sh lock` (machine-wide Studio lock,
one iOS job at a time) → build / simulator tests on a per-run `ci-<run>-*` simulator → signed export with a temporary
keychain and certificate → artifacts. An `always()` clean-up step deletes the run keychain, restores the keychain search
list, removes this run's provisioning profiles and API key files, revokes the temporary certificate, deletes the
per-run simulators and `build/`, and releases the lock. Nothing stateful is left on the Studio.

## Concurrency
One iOS and one Android job may run together; never two of the same kind. Do not run a signed iOS archive while a
mc-chat-mac build is signing on the Studio (keychain clash, MIS-302).

## Known exceptions (not builds, or cannot run on a Mac)
`asc-check.yml` runs on `ubuntu-latest`: an API check, not a build.
