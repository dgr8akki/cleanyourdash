# Workflow: contribute a unit

A unit list saves the next owner of the same board the discovery step. This is how to turn
your session into a folder under `units/`. Your coding agent can do every step; you check
the result and open the pull request.

Nothing in a contribution may identify you, your unit or your network: no IP addresses
(examples use `192.0.2.10`), MAC addresses, serial numbers, Wi-Fi names or account names.

## 1. Finish the session first

Contribute only a list you have applied and checked in the car. You need:

- the list you applied, with a comment on every line,
- the result of each car check in [docs/checklist.md](../checklist.md), with the date,
- the restart check done, and `python3 tools/dash.py check <your list>` run after it.

## 2. Draft the record

With the unit still connected:

```
python3 tools/dash.py report
```

It writes a `unit.json` draft and a package list under `~/.cleanyourdash/<unit id>/report/`
(or where `--out` says), with identifiers removed. It fills in the family, the true
Android version, the SDK level, the build and the screen. It leaves the rest to you.

## 3. Name the folder

The folder is `units/<family>-<chip>-<car>`, all lower case with hyphens, for example
`units/fyt-uis7865-toyota-chr`. Lists are organised by board family and chip; the car is a
note. If a folder for your family and chip already exists for a different car, add yours
as a new folder and say in `notes.md` how the lists differ.

## 4. Complete `unit.json`

Fill in the fields the tool cannot know:

| Field | What to write | Where to find it |
|---|---|---|
| `id` | The folder name. | |
| `chip` | The chip's name, such as `UIS7865`. | The unit's About page or the seller's listing. |
| `mcu` | The MCU version string, exactly. | The unit's About page or car settings. |
| `car` | Make and model, such as `Toyota C-HR`. | |
| `projection` | How you use phone projection, such as `CarPlay through Car Link 2.0`, or `none`. | |
| `checks` | One entry per check you did, such as `"reverse_camera": {"result": "pass", "date": "2026-01-01"}`. Results are `pass`, `fail` or `not_fitted`. | Your session notes. |

Keep `android` and `sdk` as the tool wrote them: they are the true version, which may differ
from the unit's Settings page.

## 5. Write `debloat.txt`

Start with this header, using your unit's values:

```
# Unit: FYT UIS7865, Android 14 (UP1A.231005.007), 1280x720
# MCU: NOR_53_L6319_G23P48F64_3G_E60_V:1.0_FYT
# Car: Toyota C-HR. Phone projection: CarPlay through Car Link 2.0
#
# Apply:  DASH_SERIAL=<unit> python3 tools/dash.py apply units/fyt-uis7865-toyota-chr/debloat.txt --parked
# Undo:   DASH_SERIAL=<unit> python3 tools/dash.py restore
```

Then one package per line, grouped under short headings, each with a trailing comment that
says what the package is and the evidence:

```
# Preloaded store
com.example.store          # third party app store; evidence: launcher activity only, no car permissions

# Kept on purpose
#keep com.example.updater  # firmware updates
```

Rules:

- One package per line, and a comment on every line.
- Evidence means what `dumpsys package` showed, or what stopped working when it was off.
- `#keep` lines for packages you deliberately left on, with the reason.
- A package that broke a car check goes in as `#keep`, with the check it broke.
- Never a core or Home package. The tests and the tool both refuse them.
- A protected package (vehicle, keyword or link) only with the evidence that it is not
  needed, and a note that it needs `--allow`.

## 6. Write `notes.md`

Anything a list line cannot carry: how to reach Developer options on this unit, what the
firmware turns back on at start up, which packages came back after `check`, the start up
time before and after if you measured it, and any quirk.

## 7. Regenerate the table and run the tests

```
python3 tools/dash.py report --table > units/README.md
python3 -m unittest discover -s tests -v
```

Every test must pass. The unit tests check your `unit.json`, your list and the table.

## 8. Open the pull request

One unit per pull request. Fill in the template: the family, chip, true Android version,
build and MCU string, and the car check results. Do not open it on the owner's behalf
unless they ask you to.
