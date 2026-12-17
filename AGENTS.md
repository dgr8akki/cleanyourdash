# Rules for coding agents

This file is for any coding agent working in this repository: Claude Code, Gemini CLI,
Codex, Cursor or another. [CLAUDE.md](CLAUDE.md) and [GEMINI.md](GEMINI.md) point here.

## 1. Which job are you doing?

**Cleaning a head unit.** Someone pasted [PROMPT.md](PROMPT.md) into you. Follow it
exactly, one step at a time, in order. Use `tools/dash.py` for every step it covers, and
never your own adb commands for a change. Read the rules in section 2 before you connect.

**Changing this repository.** Adding a unit, fixing the tool, improving the docs. Read on
from section 3.

## 2. Rules that are not negotiable when cleaning a unit

The tool enforces most of these; [SAFETY.md](SAFETY.md) lists the code and tests behind
each one. Follow them even where the tool cannot check.

1. **Parked only.** The car is parked for the whole session. Pass `--parked` only after
   the owner has said so in this session.
2. **Disable, never uninstall.** Never `pm uninstall`, never root, never a firmware, MCU
   or CAN bus command, never `reboot` unless the owner asks for it.
3. **Back up first.** Run `python3 tools/dash.py backup` before any change.
4. **Never bypass the tool's refusals.** When it refuses, stop, say what it said, and ask
   the owner. Never run your own `pm` command to get round it.
5. **`--allow` is for one package at a time,** only with evidence from `dumpsys package`
   or the unit list and the owner's agreement. Name the package, the evidence and the
   agreement in the session.
6. **Never start a factory, test, engineering or production app,** not even to look.
   Read packages with `dumpsys package <name>`; never `am start` or `monkey` them.
7. **Never change Home.** The factory home screen stays in version 0.1.
8. **Ask before anything the owner uses.** Anything they open themselves, or a car
   function they rely on, is a question, not a guess. When in doubt, keep it.
9. **Small batches with the car checklist.** At most five packages per `apply`, then
   [docs/checklist.md](docs/checklist.md) with the owner, every time.
10. **An injected key press is not proof** that a steering wheel button works, and a
    screenshot is not proof that the camera works. The owner presses the real button and
    tells you the result.
11. **Close debugging afterwards and prove it** with `python3 tools/dash.py closed <unit address>`.
12. **Stop and say so when the unit refuses** a change, drops the connection or behaves
    unexpectedly. Never retry in a loop.
13. **Never scan the network.** Connect to the unit's own address only.

## 3. Repository map

| Path | What it holds |
|---|---|
| `PROMPT.md` | The prompt owners paste. The product. |
| `SAFETY.md` | The safety rules, with the code and tests behind each. |
| `tools/dash.py` | The command line entry point. |
| `tools/dashlib/` | The library: `adb.py` (the only place adb runs), `probe.py`, `backup.py`, `classify.py`, `lists.py`, `apply.py`, `record.py`, `restore.py`, `check.py`, `netcheck.py`, `sanitise.py`, `report.py`. |
| `data/protected.json` | Protection rules, the single source of truth. |
| `data/families.json` | How each board family is recognised. |
| `units/` | One folder per unit: `unit.json`, `debloat.txt`, `notes.md`. The [table](units/README.md) is generated. |
| `docs/` | The [design](docs/DESIGN.md), [decisions](docs/DECISIONS.md), [connection guide](docs/connecting.md), [checklist](docs/checklist.md), [restore](docs/restore.md) and [troubleshooting](docs/troubleshooting.md) pages, and the unit list workflow. |
| `tests/` | The suite, with `fake_adb.py` standing in for a head unit and fixtures in `tests/fixtures/`. |

## 4. Where a change goes

| Change | How |
|---|---|
| A new unit, or a better list for one | A pull request, following [docs/workflows/unit-list.md](docs/workflows/unit-list.md). |
| A fix to the tool, a test, or the docs | A pull request. |
| Safety rules, protected packages (`data/protected.json`), or CI | An issue for the maintainer first. Do not open a pull request that changes them. |

## 5. Before opening a pull request

- Run the tests: `python3 -m unittest discover -s tests -v`. All must pass.
- Keep one topic per pull request.
- Say which unit you tried it on (family, chip, true Android version), or that it was
  tested only against the simulated units.
- Do not open a pull request on the owner's behalf unless they ask.

## 6. Hard rules for this repository

- **No binaries.** No APKs, no prebuilt tools, no adb in the repository.
- **No uninstalling,** in code or in instructions.
- **No identifiers.** No IP addresses (use `192.0.2.10` in examples), MAC addresses,
  serial numbers, Wi-Fi names or account names, in code, lists, records, docs or commit
  messages.
- **No changes to the safety rules** without the maintainer's agreement in an issue.
- **Standard library only.** Python 3.9 or newer, nothing to install.
- **Test first.** No production code without a failing test that asks for it, and every
  commit leaves the suite green.
- **Claims come from records.** Anything said about a specific unit comes from its
  record in `units/`.

## 7. Commit style

Titles are `area: what changed`, where area is `tools`, `tests`, `data`, `units`, `docs`,
`README`, `PROMPT` or `ci`. Keep commits small and meaningful.

Maintainer sessions add no AI co-author line, no "Generated with" line and no session
link to commits or pull requests. Contributors may keep whatever their agent adds.
