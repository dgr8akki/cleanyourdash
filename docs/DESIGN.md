# cleanyourdash: technical design

This is the build spec for version 0.1. It covers the architecture, every file in the
repository, the test driven development method, the milestones and the GitHub setup.
`PROJECT_PLAN.md` explains why; this file says exactly what to build.

Commit this file to the repository as `docs/DESIGN.md`.

## 1. Constraints

- Python 3.9 or newer, standard library only. No third party packages at runtime or in tests.
- The tool drives the stock `adb` binary from Android platform tools through `subprocess`.
- Runs on macOS, Linux and Windows.
- No prebuilt binaries or APKs in the repository.
- The only commands ever sent to a head unit that change state are
  `pm disable-user --user 0 <package>` and `pm enable --user 0 <package>`.
- Never `pm uninstall`, never root, never a firmware or MCU command, never a change to Home.
- No personal identifiers in the repo: no IP addresses, MAC addresses, serial numbers,
  Wi-Fi names or account names. Use `192.0.2.10` in examples.

## 2. Repository layout

```
cleanyourdash/
  README.md               front page, written for car owners
  PROMPT.md               the prompt people paste into their agent
  AGENTS.md               rules for every coding agent
  CLAUDE.md               one line pointer to AGENTS.md
  GEMINI.md               one line pointer to AGENTS.md
  SAFETY.md               the safety rules and what enforces each one
  CONTRIBUTING.md         how to add a unit, for people
  CREDITS.md              projects this one learned from
  SECURITY.md             private reporting of security problems
  CODE_OF_CONDUCT.md      includes the rule against publishing identifiers
  LICENSE                 MIT
  .gitignore              backup/, shots/, work/, state and key files
  .claude/settings.json   commit attribution switched off
  data/
    protected.json        protection rules, the single source of truth
    families.json         how to recognise a board family
  tools/
    dash.py               the command line entry point
    dashlib/              adb.py, probe.py, backup.py, classify.py, lists.py,
                          apply.py, record.py, restore.py, check.py, report.py,
                          netcheck.py, sanitise.py
  units/
    README.md             generated table of units
    fyt-uis7865-toyota-chr/
      unit.json           the unit record
      debloat.txt         the list for this unit
      notes.md            anything a list line cannot carry
  docs/
    DESIGN.md             this file
    DECISIONS.md          choices made where this design was silent
    connecting.md         Wi-Fi, Wireless debugging pairing and USB, per family
    checklist.md          the car checklist
    restore.md            restore with the tool, with plain adb, and from the unit
    troubleshooting.md    known problems and their fixes
    workflows/unit-list.md  step by step: contribute a unit
  tests/
    fake_adb.py           a stand in for the adb binary
    fixtures/             simulated units as JSON
    vectors/classify.json package name to expected class
    test_*.py             unittest suites
  .github/
    workflows/ci.yml
    ISSUE_TEMPLATE/unit-report.yml
    ISSUE_TEMPLATE/broken-function.yml
    pull_request_template.md
```

## 3. The tool: `tools/dash.py`

One entry point with subcommands, built with `argparse`.

### 3.1 Environment

| Variable | Meaning | Default |
|---|---|---|
| `DASH_ADB` | Path to the adb binary | `adb` on PATH |
| `DASH_SERIAL` | Target passed as `adb -s`, such as `192.0.2.10:5555` or a USB serial | the single connected device |
| `DASH_HOME` | Where records are kept | `~/.cleanyourdash` |

### 3.2 Commands

| Command | Changes the unit | What it does |
|---|---|---|
| `probe [--json]` | No | Model, brand, true Android release and SDK level, build id, platform, memory, screen size, board family, the app that owns Home, and whether a phone projection bridge is installed |
| `backup [--out DIR]` | No | Saves package list with paths, enabled and disabled lists, `getprop`, the three settings tables and the Home resolution, with a manifest of checksums |
| `inventory [--from FILE] [--json]` | No | Classifies every package (section 4). Works offline from a saved package list |
| `plan LIST` | No | Shows what `apply` would disable, what it would refuse and why |
| `apply LIST --parked [--batch N] [--allow PACKAGE]` | Yes | Guard, then record, then disable one package per adb call, verify each, stop after N (default 5) and print the car checklist |
| `check LIST [--fix --parked]` | Only with `--fix` | Compares the unit with the applied list, for use after a firmware update |
| `restore [--record FILE] [--package NAME] [--last-batch]` | Yes | Enables what `apply` disabled, from the record: everything, one package, or only the most recent batch. Safe to run twice |
| `restore-script [--out FILE]` | No | Writes plain adb commands that undo the record, for emergencies |
| `closed HOST [PORT]` | No | Exit 0 when the port refuses a connection, 1 when it is open, 2 when nothing answered |
| `report [--out FILE] [--table]` | No | Writes a sanitised `unit.json` draft and package list for a contribution. `--table` prints the units table for `units/README.md` from every `unit.json` in the repo, without contacting a unit |

### 3.3 Exit codes

| Code | Meaning |
|---|---|
| 0 | Done |
| 1 | Refused by a safety rule |
| 2 | Connection problem |
| 3 | The unit did not end in the expected state |
| 64 | Usage error |

### 3.4 Behaviour that must hold

- `apply` and `check --fix` refuse to run without `--parked` and print why.
- `apply` writes the record before the first change. If the record cannot be written,
  nothing is changed.
- One `pm` command per adb call. Chained shell commands are never used.
- After each disable, the tool reads `pm list packages -d` and confirms the package is
  there. A package the firmware refuses to disable is reported and the run continues.
- A batch stops at N packages. Running `apply` again continues with the next batch and
  skips what is already disabled.
- A package that was already disabled before the first `apply` is never enabled by `restore`.
- `restore` verifies with `pm list packages -e` and reports anything that stayed disabled.
- Every command that talks to the unit fails with exit 2 and a plain message when adb
  reports `offline`, `unauthorized` or no device.

### 3.5 The record

`$DASH_HOME/<unit id>/record.json`, where the unit id is a hash of the build fingerprint,
never a serial number.

```json
{
  "schema": 1,
  "created": "2026-01-01T10:00:00Z",
  "unit": {"family": "fyt", "model": "...", "android": "14", "sdk": 34, "build": "..."},
  "home_before": "com.example.launcher/.Main",
  "disabled_before": ["com.example.already.off"],
  "applied": [
    {"package": "com.example.store", "batch": 1, "at": "2026-01-01T10:02:11Z", "list": "units/.../debloat.txt", "verified": true}
  ]
}
```

## 4. The protection model

Every package gets exactly one class. Rules are checked in this order and the first match wins.

| Order | Class | Rule | Can it ever be disabled |
|---|---|---|---|
| 1 | `core` | Android itself: `android`, system UI, settings, shell, phone, package installer, permission controller, ext services, module metadata, providers, network stack, Wi-Fi, tethering, Bluetooth, the active keyboard, WebView, Google Play services and services framework | Never, no override |
| 2 | `home` | The app that owns Home and every app that answers the Home intent | Never, no override |
| 3 | `vehicle` | Family namespaces: `com.syu.*` on FYT, `*.microntek.*` on MTC, `com.tw.*` on DoFun | Only with evidence in the unit list and `--allow` for that one package |
| 4 | `keyword` | A package outside the Android namespaces whose name contains a vehicle word as a whole segment: mcu, canbus, can, car, vehicle, radio, fm, dab, bt, bluetooth, camera, avm, reverse, backcar, steering, swc, wheel, amp, dsp, eq, audio, sound, mic, hvac, climate, door, tpms, radar, parking, obd, gps, gnss, factory, update, ota, fota, recovery, boot, launcher, keyboard, ime | Same as `vehicle` |
| 5 | `link` | Phone projection bridges, matched by name and by declared services: carlink, zlink, autokit, carplay, androidauto, tlink, easyconn, carbit | Protected when the owner uses phone projection; otherwise treated as `listed` or `unknown` |
| 6 | `listed` | Named in the unit list being applied | Yes |
| 7 | `unknown` | Everything else | Only after the agent inspects it with `dumpsys package`, explains it and the owner agrees; it then goes into the list |

Rules of the model:

- `core` and `home` have no override of any kind. A list containing one makes `apply`
  exit 1 before anything changes.
- `--allow` names one package per flag. There is no wildcard and no "allow all".
- A unit list can add protection for its unit. It can never remove `core` or `home`.
- The classifier is a pure function of the package list, the Home answer, the family and
  the rules file. It never talks to the unit, so it is fully testable offline.

### 4.1 `data/protected.json`

```json
{
  "schema": 1,
  "core": [{"pattern": "^regex$", "reason": "...", "source": "..."}],
  "vehicle": [{"family": "fyt", "pattern": "^com\\.syu\\..*", "reason": "...", "source": "..."}],
  "keyword": {"words": ["mcu", "canbus"], "exempt_namespaces": ["com.android.", "com.google.android.", "android"]},
  "link": [{"pattern": "...", "reason": "..."}]
}
```

Every rule carries a `reason` shown to the owner and a `source`.

### 4.2 `data/families.json`

How a family is recognised, by what the unit runs and never by brand:

| Family | Recognised by |
|---|---|
| `fyt` | package `com.syu.ms` installed |
| `mtc` | a package with `microntek` in its name |
| `tw` | package `com.tw.core` installed |
| `generic` | none of the above |

## 5. Unit records and lists

### 5.1 `units/<family>-<chip>-<car slug>/unit.json`

```json
{
  "schema": 1,
  "id": "fyt-uis7865-toyota-chr",
  "family": "fyt",
  "chip": "UIS7865",
  "android": "14",
  "sdk": 34,
  "build": "UP1A.231005.007",
  "mcu": "NOR_53_L6319_G23P48F64_3G_E60_V:1.0_FYT",
  "screen": "1280x720",
  "car": "Toyota C-HR",
  "projection": "CarPlay through Car Link 2.0",
  "checks": {}
}
```

`checks` holds the result of each car check with its date, written from a session:
`reverse_camera`, `steering_wheel_keys`, `radio`, `bluetooth_call`, `audio_output`,
`phone_projection`, `restart`. Allowed values are `pass`, `fail` and `not_fitted`.

Seed the first unit's folder with the `unit.json` above and a `debloat.txt` that holds
its header only. The list lines are added through the workflow in
`docs/workflows/unit-list.md`.

### 5.2 `debloat.txt`

```
# Unit: FYT UIS7865, Android 14 (UP1A.231005.007), 1280x720
# MCU: NOR_53_L6319_G23P48F64_3G_E60_V:1.0_FYT
# Car: Toyota C-HR. Phone projection: CarPlay through Car Link 2.0
#
# Apply:  DASH_SERIAL=<unit> python3 tools/dash.py apply units/fyt-uis7865-toyota-chr/debloat.txt --parked
# Undo:   DASH_SERIAL=<unit> python3 tools/dash.py restore

# Preloaded store
com.example.store          # third party app store; evidence: launcher activity only, no car permissions

# Kept on purpose
#keep com.example.updater  # firmware updates
```

Rules: one package per line, a trailing comment on every line saying what it is and the
evidence, `#keep` lines for packages deliberately left on, no `core` or `home` package ever.

### 5.3 `units/README.md`

A table generated from every `unit.json` by `python3 tools/dash.py report --table`.
A test fails when the committed table differs from the generated one.

## 6. The prompt journey

`PROMPT.md` is the product. Its full text is in Appendix A; file it as written.

The flow it drives:

1. **Preconditions.** Car parked, engine may run to keep the unit powered, laptop on the
   same Wi-Fi or on USB, debugging switched on.
2. **Connect.** Wi-Fi first (port 5555 or Wireless debugging pairing), USB as the
   alternative. Tell the owner when the allow prompt will appear.
3. **Identify.** `probe`. Report the true Android version.
4. **Back up.** `backup`.
5. **Questions,** asked as checklists:
   - How do you use the unit: CarPlay, Android Auto, or its own apps?
   - Which of these does the unit handle in your car: reverse camera, 360 camera, parking
     sensors display, steering wheel buttons, radio or DAB, Bluetooth calls, an external
     amplifier, climate display, dashcam?
   - Which of the installed apps do you open yourself?
   - Do you want firmware updates left on? The default is yes.
6. **Plan.** Use the matching list in `units/` when one exists; otherwise `inventory`, then
   inspect each unknown package with `dumpsys package` and explain it. Show the plan.
7. **Apply** in batches of at most five with `apply`.
8. **Car checklist** after each batch (`docs/checklist.md`): the owner selects reverse,
   presses each steering wheel button, plays the radio, plays audio, and confirms each one.
   Any failure: `restore` that batch and mark the cause.
9. **Restart check.** Ignition off, wait for the unit to sleep, ignition on, checklist again,
   then `check`.
10. **Phone projection check last.** Wireless CarPlay and Android Auto take over the unit's
    Wi-Fi, so the connection to the laptop drops. Warn the owner first, run the check,
    reconnect afterwards.
11. **Measure.** Ask the owner to time ignition to projection ready before the first batch
    and after the last, and write both numbers in the session notes.
12. **Finish.** `restore-script`, show the one line restore, switch debugging off, confirm
    with `closed`, and offer to prepare the unit's list as a contribution.

## 7. Rule files for agents

### 7.1 `AGENTS.md`

Sections, in order:

1. **Which job are you doing?** Cleaning a head unit: follow `PROMPT.md` exactly and use
   `tools/dash.py`, never your own commands for changes. Changing this repo: read on.
2. **Rules that are not negotiable when cleaning a unit:** parked only; disable and never
   uninstall; back up first; never bypass the tool's refusals; `--allow` only for one
   package, with the owner's agreement and evidence; never start a factory or test menu
   app, even to look; never change Home; ask before anything the owner uses; small batches
   with the car checklist; an injected key press is not proof for a steering wheel button;
   close debugging afterwards and prove it with `closed`; stop and say so when the unit
   refuses.
3. **Repo map.**
4. **Where a change goes:** unit lists, fixes and docs are pull requests; safety rules,
   protected packages and CI go through an issue for the maintainer.
5. **Before opening a pull request:** run the tests; one topic per pull request; say which
   unit it was tried on.
6. **Hard rules:** no binaries, no uninstalling, no identifiers, no changes to safety rules.
7. **Commit style:** `area: what changed`. Maintainer sessions add no AI co-author line,
   no generated with line and no session link. Contributors may keep what their agent adds.

### 7.2 `CLAUDE.md` and `GEMINI.md`

One sentence each, importing `AGENTS.md`.

### 7.3 `.claude/settings.json`

```json
{
  "attribution": { "commit": "", "pr": "" }
}
```

## 8. Documentation set

| File | Must contain |
|---|---|
| `README.md` | One paragraph on what it is; a "Start here" table (I have a coding agent, I want to do it by hand, my car has a factory system); how it works in three rows (back up, disable, check); the three step quick start; what is protected; supported units, generated from `units/`; doing it by hand with the commands; restoring; after a firmware update; questions people ask (is it safe, will CarPlay still work, what about updates, is debugging a security hole); contributing; credits; a "How this project is built" section; legal; licence |
| `SAFETY.md` | Each safety rule with the code and the test that enforce it |
| `CONTRIBUTING.md` | The unit list workflow for people, the review rules, where an idea goes |
| `CREDITS.md` | cleanyourtv by Gathin23 for the approach, the prompt idea and the core package rule; CleanYourHeadUnit by maxhayim for the vehicle protection idea and the car checklist idea; both MIT; no affiliation or endorsement |
| `docs/connecting.md` | Finding Developer options per family; Wi-Fi with port 5555; Wireless debugging pairing; USB and host only ports; macOS Local Network permission for the terminal app; phone hotspot notes |
| `docs/checklist.md` | The car checklist, one line per check, with what counts as a pass |
| `docs/restore.md` | Restore with the tool, with plain adb from the script, and from the unit's own Settings, Apps page |
| `docs/troubleshooting.md` | Connection refused, unauthorised, packages that come back after a restart, a unit that reports a different Android version than its Settings page |

The "How this project is built" section of the README says, in these words or close to them:
"cleanyourdash is written with Claude Code, an AI coding agent, and directed and reviewed
by its maintainer."

Rules for all documentation:

- Statements about a specific unit come only from that unit's record in `units/`.
- Plain language for car owners in the README; technical detail goes in `docs/`.
- Every relative link resolves and every command shown exists in the tool. Tests check both.

## 9. Test driven development

The whole tool is built test first. No production code is written without a failing test
that asks for it.

### 9.1 The cycle

1. Write one test for the next behaviour in the catalogue below.
2. Run it and watch it fail for the right reason.
3. Write the least code that makes it pass.
4. Run the whole suite.
5. Refactor with the suite green.
6. Commit. Every commit leaves the suite green.

Further rules:

- A refusal path is a behaviour. Every safety refusal has its own test.
- A bug fix starts with a test that reproduces the bug.
- Tests never need a head unit, a network or an installed adb.
- Run with `python3 -m unittest discover -s tests -v`.

### 9.2 The simulated unit

`tests/fake_adb.py` is an executable that stands in for adb. `DASH_ADB` points at it and
`FAKE_UNIT_STATE` points at a JSON state file copied from a fixture for each test.

It must answer: `devices`, `connect`, `-s SERIAL`, and `shell` with `pm list packages`
(with `-d`, `-e`, `-f`), `pm disable-user --user 0`, `pm enable --user 0`, `getprop`,
`settings list global|secure|system`, `cmd package resolve-activity` and
`query-activities` for Home, `dumpsys package`, `wm size` and `reboot`.

Fault switches in the state file:

| Switch | Effect |
|---|---|
| `refuse_disable` | Listed packages answer with a security exception |
| `silent_noop` | Listed packages report success and stay enabled |
| `reenable_on_reboot` | Listed packages come back enabled after `reboot` |
| `drop_after` | The connection is lost after N calls |
| `unauthorized` | The device shows as unauthorised |
| `offline` | The device shows as offline |

Fixtures in `tests/fixtures/`:

| Fixture | Models |
|---|---|
| `fyt-android14-1280x720.json` | The first unit's family, chip, build and screen |
| `fyt-android8-claims13.json` | A unit whose Settings page claims a newer Android |
| `mtc-px6-android8.json` | An MTC unit |
| `generic-android10.json` | A unit with no known family |

Fixture package names: real names only for Android core and the family marker
(`com.syu.ms` and the like). Everything else uses invented `com.example.*` names.

### 9.3 Test catalogue

Write the tests in this order. Each line is one test or a small group.

**M1 adb wrapper (`test_adb.py`)**
- runs a shell command and returns its output
- passes `-s` when `DASH_SERIAL` is set
- maps `unauthorized`, `offline` and no device to exit 2 with a plain message
- never joins two commands into one shell call
- reports a dropped connection as exit 2

**M2 probe and backup (`test_probe.py`, `test_backup.py`)**
- reports release, SDK level, build, model, screen
- recognises `fyt`, `mtc`, `tw` and `generic`
- reports the Home owner and every app that answers Home
- detects a phone projection bridge
- `--json` output is valid and stable
- backup writes every expected file and a manifest whose checksums match
- backup changes nothing on the unit

**M3 classifier (`test_classify.py`, `vectors/classify.json`)**
- every vector maps to its expected class
- `core` wins over every later rule
- Home owner and Home claimants are `home`
- family namespaces are `vehicle` only for their family
- keyword matches whole name segments, not substrings
- keyword never applies inside the Android namespaces
- `link` is protected when projection is in use and not otherwise
- the rules file itself: every rule has a reason and a source, every pattern compiles

**M4 plan and apply (`test_apply.py`)**
- `plan` changes nothing
- `apply` without `--parked` exits 1 and changes nothing
- a list with a `core` package exits 1 before any change
- a list with the Home owner exits 1 before any change
- a `vehicle` or `keyword` package is skipped without `--allow`
- `--allow` permits exactly the named package and no other
- the record is written before the first change
- when the record cannot be written, nothing is changed
- a batch stops at N and a second run continues
- each disable is verified; `silent_noop` is reported with exit 3
- `refuse_disable` is reported and the run continues
- a dropped connection mid batch leaves a record that matches the unit

**M5 restore and check (`test_restore.py`, `test_check.py`)**
- `restore` enables everything `apply` disabled
- `restore` leaves packages that were disabled beforehand
- `restore` run twice is safe
- `restore --package` restores one
- `restore --last-batch` restores only the most recent batch and leaves earlier ones
- `restore-script` output contains one enable line per applied package and nothing else
- `check` reports packages that came back after `reenable_on_reboot`
- `check --fix` needs `--parked` and goes through the same guard as `apply`

**M6 port check and report (`test_netcheck.py`, `test_report.py`)**
- `closed` exits 0 on refusal, 1 on an open port, 2 on a timeout, using a local socket
- `report` output contains no serial, MAC address, IP address, Wi-Fi name or account
- `report` validates against the `unit.json` schema

**M7 and M8 documents (`test_docs.py`, `test_units.py`)**
- every relative link in every Markdown file resolves
- every `tools/dash.py` command named in any document exists in the parser
- `PROMPT.md` contains each pinned safety rule from `SAFETY.md`
- `SAFETY.md` names an existing test for every rule
- every `unit.json` matches the schema; every `debloat.txt` parses, has a comment on each
  line and contains no `core` or `home` package
- no file under `units/` or `docs/` contains an IP address outside `192.0.2.0/24`, or a
  MAC address
- `units/README.md` equals the table printed by `report --table`

### 9.4 Continuous integration

`.github/workflows/ci.yml`: on push and pull request, run the suite on Ubuntu, macOS and
Windows with Python 3.9 and 3.13. No other jobs in version 0.1.

## 10. Milestones

Work through these in order. Each ends with the whole suite green and a push.

| Milestone | Delivers | Done when |
|---|---|---|
| M0 Bootstrap | Layout, licence, `.gitignore`, `.claude/settings.json`, CI, one passing test | CI is green |
| M1 Simulated unit and adb wrapper | `fake_adb.py`, fixtures, `dashlib/adb.py` | M1 tests pass |
| M2 Probe and backup | `probe`, `backup` | M2 tests pass |
| M3 Protection | `data/protected.json`, `data/families.json`, classifier, `inventory` | M3 tests pass |
| M4 Apply | `plan`, `apply`, the record | M4 tests pass |
| M5 Restore | `restore`, `restore-script`, `check` | M5 tests pass |
| M6 Finish line | `closed`, `report` | M6 tests pass |
| M7 The journey | `PROMPT.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SAFETY.md`, `docs/checklist.md`, `docs/connecting.md` | Document tests pass |
| M8 Front of house | `README.md`, `CONTRIBUTING.md`, `CREDITS.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `docs/restore.md`, `docs/troubleshooting.md`, `docs/workflows/unit-list.md`, the first unit's folder, issue and pull request templates | Document and unit tests pass |
| M9 Release | Version 0.1.0 tag and release notes, repository settings, the owner checklist | Section 12 is satisfied |

## 11. Git and GitHub

- Work on one branch, `build/v0.1`. Push after every milestone. Open one pull request to
  `main` at the end, with a summary per milestone and the final test output.
- Commit titles: `area: what changed`, where area is `tools`, `tests`, `data`, `units`,
  `docs`, `README`, `PROMPT` or `ci`.
- No `Co-Authored-By` line, no "Generated with" line and no session link in any commit
  message or pull request body. After the first commit run `git log -1 --format=%B` and
  confirm it holds only the title and body. If anything was added, amend it and find the
  cause before continuing.
- Repository settings to apply where the session has permission, and otherwise to list for
  the owner:
  - Description: "Clean up your Android car head unit with one prompt. Reversible, no root."
  - Topics: `android`, `head-unit`, `car`, `carplay`, `android-auto`, `debloat`, `adb`, `fyt`
  - Discussions on, Issues on, Wiki off
  - Private vulnerability reporting on
  - Branch protection on `main`: pull request required, CI required
  - Release `v0.1.0` from the merged `main`

## 12. Definition of done for version 0.1

- Every file in section 2 exists and matches this design.
- The suite passes on all six CI combinations.
- Every safety rule in `SAFETY.md` names the code and the test that enforce it.
- `PROMPT.md` matches Appendix A and every command it names exists.
- The README can be followed start to finish by someone who has never used adb.
- No identifiers anywhere in the repository.
- No commit carries an AI co-author line, a generated with line or a session link.
- `docs/DECISIONS.md` lists every choice made where this design was silent.
- The final message to the owner contains the summary, the test results and the checklist
  of settings the session could not apply.

## Appendix A: `PROMPT.md`

````markdown
# The prompt

Paste this into Claude Code, or another coding agent with shell access, on a laptop that
can reach your head unit over Wi-Fi or USB. It works on aftermarket Android head units
(FYT, MTC and similar). It does not apply to factory systems built into the car.

Before you start, in the car:

1. Park. The car stays parked for the whole session. The engine can run to keep the unit on.
2. Put the laptop and the head unit on the same Wi-Fi (your phone's hotspot is fine), or
   connect a USB cable between them.
3. On the head unit, open Developer options and turn on USB debugging, and Wireless
   debugging or ADB over network if you see it. `docs/connecting.md` shows where to find
   Developer options on each family.

---

I want to clean up the Android head unit in my car. My car is: <CAR>. My head unit is:
<BRAND OR "unknown">. I mostly use: <CarPlay / Android Auto / the unit's own apps>.

The car is parked and stays parked. Work on the real unit, one step at a time. Use
`tools/dash.py` from this repository for every step that it covers, and never work around
something it refuses. If the files under `tools/`, `data/` or `docs/` are not in your
working folder, clone https://github.com/<OWNER>/cleanyourdash first and work from there.

Connect
- Find the unit and connect with adb. Try Wi-Fi first: port 5555, or Wireless debugging
  with a pairing code if the unit offers it. Use USB if I connected a cable.
- Tell me when the "Allow debugging?" prompt will appear on the unit so I can accept it.
- If nothing answers on Wi-Fi or USB, stop and send me to `docs/connecting.md`. Do not
  scan beyond the unit's own address.

Identify and back up
- Run `tools/dash.py probe` and tell me the true Android version and the family.
- Run `tools/dash.py backup` before changing anything.

Ask me first
- Ask these as checklists, then wait for my answers:
  1. Which of these does the unit handle in my car: reverse camera, 360 camera, parking
     sensor display, steering wheel buttons, radio or DAB, Bluetooth calls, an external
     amplifier, climate display, dashcam?
  2. Which installed apps do I open myself?
  3. Should firmware updates stay on? Keep them on unless I say otherwise.
- Ask me to time, with a stopwatch, how long the unit takes from ignition on until
  <CarPlay / Android Auto / the home screen> is ready. Write the number down.

Plan
- If `units/` has a list for my family and chip, start from it and show me the plan with
  `tools/dash.py plan`.
- Otherwise run `tools/dash.py inventory`. For each package it marks unknown, read
  `dumpsys package <name>` without starting the app, tell me in one line what it appears
  to be, and ask before adding it to my list. When in doubt, keep it.
- Never start an app whose name says factory, test, engineering or production, not even
  to look.
- Never propose anything the tool marks as core or home. For anything it marks vehicle,
  keyword or link, keep it unless you can show me evidence it is not needed and I agree.

Apply
- Run `tools/dash.py apply <my list> --parked`, in batches of at most five.
- After every batch, walk me through `docs/checklist.md`: I select reverse, press each
  steering wheel button, play the radio, play audio, and tell you the result of each.
  A key press you inject is not proof.
- If any check fails, run `tools/dash.py restore --last-batch`, tell me which package
  is the likely cause, mark it as kept, and continue with the rest.

Restart check
- Ask me to turn the ignition off, wait until the unit sleeps, and turn it on again.
- Run the checklist once more, then `tools/dash.py check <my list>` to see whether the
  firmware turned anything back on. Note those packages instead of disabling them again
  at every start.

Phone projection, last
- Warn me that wireless CarPlay and Android Auto take over the unit's Wi-Fi, so your
  connection will drop. Then ask me to connect my phone, confirm it works, and reconnect.
- Ask me to time ignition to ready again and tell me both numbers.

Finish
- Run `tools/dash.py restore-script` and show me the one line that puts everything back.
- Ask me to switch off Wireless debugging, ADB over network and USB debugging on the unit,
  then prove the port is closed with `tools/dash.py closed <unit address>`.
- Offer to prepare my list for `units/` with `tools/dash.py report`, following
  `docs/workflows/unit-list.md`. Do not open a pull request unless I ask.

---

Expect three or four questions and a few rounds of pressing buttons. Everything is
reversible: nothing is uninstalled.
````

## Appendix B: starting rules for `data/protected.json`

Core, as one alternation, never overridable:

```
android
android.ext.services, android.ext.shared
com.android.systemui, com.android.settings, com.android.shell, com.android.phone
com.android.server.telecom, com.android.bluetooth, com.android.nfc
com.android.packageinstaller, com.google.android.packageinstaller
com.android.permissioncontroller, com.google.android.permissioncontroller
com.android.ext.services, com.google.android.ext.services, and the ext.shared pair
com.android.modulemetadata, com.google.android.modulemetadata
com.google.android.overlay.modules*
com.android.providers.*
com.android.networkstack*, com.google.android.networkstack*
com.android.wifi*, com.android.tethering*
com.android.inputmethod.*, and whichever package is the active keyboard
com.android.webview, com.google.android.webview
com.android.externalstorage, com.android.mtp
com.android.location.fused, com.android.sdksandbox
com.google.android.gms, com.google.android.gsf
```

Vehicle namespaces: `^com\.syu\..*` (fyt), `^(com|android)\.microntek\..*` (mtc),
`^com\.tw\..*` (tw).

Keyword words: the list in section 4, row 4.

Link names: carlink, zlink, autokit, carplay, androidauto, tlink, easyconn, carbit.

Give every rule a reason in owner language and a source. Sources for the core rule and the
vehicle namespaces are the two projects named in `CREDITS.md` and public notes from the
XDA Forums head unit threads; write the rules in your own words and credit the idea.

## Appendix C: seed data for the first unit

Use the `unit.json` in section 5.1. Home screen apps seen on this unit, for the
troubleshooting and connecting pages and for the `fyt-android14-1280x720` fixture's
shape: App Store, AUX, Bluetooth, Calculator, Car Link 2.0, CarbitLink, Chrome, Control,
Equalizer, FileManager, Gallery, Google, Radio, Music, Video Player, Phone, Settings,
Wallpaper, Play Store, Maps. Package names for the vendor apps are not known from the
home screen, so the fixture uses `com.example.*` stand ins for them.
