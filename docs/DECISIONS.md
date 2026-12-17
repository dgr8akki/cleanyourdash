# Decisions

Choices made where `docs/DESIGN.md` was silent, or where the owner changed it. Each one
follows the principles in the project plan: safety first, disable never uninstall,
protection in code, small core, plain language.

| # | Area | Decision | Why |
|---|---|---|---|
| 1 | Git | Version 0.1 is built directly on `main` instead of a `build/v0.1` branch and a pull request. | The owner asked for it. Branch protection is switched on last so it does not block the build. |
| 2 | CI | One workflow, `ci`, runs on every push and pull request on all branches. | The design asks for push and pull request without naming branches; the simplest reading is all of them. |
| 3 | CI | The Ubuntu job runs on `ubuntu-24.04`, not `ubuntu-latest`. | `ubuntu-latest` is Ubuntu 26.04, for which `actions/setup-python` has no Python 3.9 build. 24.04 keeps the six combinations the design asks for. |
| 4 | Simulated unit | `drop_after: 0` in a fixture means no device is connected at all. The fake also answers `cat /proc/meminfo`, which `probe` needs for memory. | Covers "no device" without a seventh switch; memory is listed in `probe` but no command for it was named. |
| 5 | adb wrapper | When `DASH_ADB` ends in `.py`, the wrapper runs it with the current Python. | Windows cannot run a `.py` file directly, and the tests point `DASH_ADB` at `tests/fake_adb.py`. |
| 6 | adb wrapper | Every word sent to the unit must match `[A-Za-z0-9._:/=+@,%-]+`. Anything else is a usage error (exit 64) and nothing is sent. | Makes "one command per call, never chained" impossible to break by mistake: no `;`, `&`, `|`, `$`, quotes or newlines can reach the unit's shell. |
| 7 | Rules | The core rule is written as one anchored pattern per role (Settings, Bluetooth, providers and so on) instead of one long alternation. | Each package then gets a reason in owner language, and a test can require every pattern to be anchored with `^` and `$`. |
| 8 | Classifier | A keyword match splits the lower-cased name on `.`, `_` and `-` and compares whole segments. The exempt namespaces are `com.android.`, `com.google.android.` and `android.` (the package `android` itself is core). | "Whole segment" in the design; `car` must not match `carfinder`. |
| 9 | Classifier | Phone projection is assumed in use unless `--no-projection` is given to `inventory`, `plan`, `apply` or `check`. While protected, a `link` package can be disabled only with `--allow`, like `vehicle` and `keyword`. | CarPlay and Android Auto first is the default profile. A unit often has two bridges and only one is used; `--allow` with evidence covers that. |
| 10 | probe | The true Android version is taken from the SDK level (`ro.build.version.sdk`); the release string is reported separately as `android_claimed`. | Units that dress up their Settings page change the release string, not the SDK level the system was built with. |
| 11 | probe | Phone projection bridges are recognised by package name, using the `link` patterns in `data/protected.json`. | The classifier must be a pure function of the package list. Reading declared services would mean a `dumpsys` call per package on every run; the name patterns cover the bridges listed in the design. |
| 12 | Unit id | The first 12 hex digits of the SHA-256 of `ro.build.fingerprint`. | Stable per firmware build, short enough to read, and not a serial number. |
| 13 | backup | The default folder is `$DASH_HOME/<unit id>/backups/<UTC time>/`, and it also holds `probe.json`. `backup` refuses a folder that already holds files. | Keeps every backup, never overwrites one, and records what the unit was at the time. |
| 14 | backup | Home is saved as two files: `home.txt` (the Home answer) and `home-claimants.txt` (every app that answers Home). | Each file holds one command's output, which keeps offline parsing simple. |
| 15 | inventory | `--from FILE` reads a package list. When FILE is a backup's `packages.txt`, the Home answer, keyboard and disabled list are read from the same backup, so the result equals the online one. | Works offline, as the design asks, without a second flag. |
| 16 | Lists | `--allow` must name a package that is in the list being applied; a name with `*` or any other non-package character is a usage error. A `#keep` line wins over a listed line for the same package. A line without a comment still applies, but the unit tests require a comment on every line of a list in `units/`. | One package per flag, no wildcard, and a list can only add protection. |
| 17 | plan | `plan` exits 1 when the list holds a `core` or `home` package, after printing the whole plan. | `apply` would refuse the same list, and the exit code lets an agent notice without reading the text. |
