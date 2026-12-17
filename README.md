# cleanyourdash

Clean up your Android car head unit with one prompt. You paste a prompt into a coding
agent on your laptop; it connects to the head unit in your parked car, asks you a few
questions, switches off the preinstalled apps and background services you do not use,
checks with you that every car function still works, and leaves you a one line way back.
Nothing is rooted, flashed or uninstalled. It is for aftermarket Android head units
(FYT, MTC and similar boards sold under many brand names).

## Start here

| I want to | Go to |
|---|---|
| Clean my unit with a coding agent (Claude Code, Gemini CLI, Codex or similar) | [Quick start](#quick-start), then paste [PROMPT.md](PROMPT.md) |
| Do it by hand, without an agent | [Doing it by hand](#doing-it-by-hand) |
| My car has a factory system built in (Android Automotive in Volvo, Polestar, Renault, GM and others) | This project is not for you. Factory systems lock debugging and are tied into the car far more deeply. |

## How it works

| Step | What happens |
|---|---|
| Back up | The package list, settings and Home screen are saved on your laptop before anything changes. |
| Disable | Apps you do not use are switched off for the main user, at most five at a time. They stay installed. |
| Check | After every batch you select reverse, press the steering wheel buttons and play the radio and audio. If anything fails, that batch goes straight back. |

## Quick start

1. **In the car, parked.** Put your laptop and the head unit on the same Wi-Fi (your
   phone's hotspot is fine) or connect them with a USB cable. On the head unit, open
   Developer options and switch on USB debugging, and Wireless debugging or ADB over
   network if you see it. [docs/connecting.md](docs/connecting.md) shows where to find them.
2. **On the laptop.** Install adb ([docs/connecting.md](docs/connecting.md#1-install-adb-on-the-laptop)),
   then get this project and open its folder in your coding agent:

   ```
   git clone https://github.com/dgr8akki/cleanyourdash
   cd cleanyourdash
   ```

   Paste [PROMPT.md](PROMPT.md) into the agent and fill in your car, your unit and what
   you mostly use.
3. **Follow along.** Accept the "Allow debugging?" prompt on the unit, answer the
   questions, and press the real buttons when asked. Expect about twenty minutes.

## What is protected

The tool refuses to switch these off, whatever it is asked:

- **Android itself:** system UI, Settings, Bluetooth, Wi-Fi, phone, keyboard, Google Play
  services and the other parts Android needs. No override exists.
- **Your home screen.** It stays exactly as it is.
- **Car functions:** the board's own car services (reverse camera, steering wheel buttons,
  radio, CAN bus) and anything whose name points to one, such as camera, radio, audio,
  amplifier, steering or update.
- **Phone projection:** the app that brings CarPlay or Android Auto to the screen.

Car functions and phone projection can only be switched off one named package at a time,
with evidence and your agreement. The rules, with the code and tests behind each, are in
[SAFETY.md](SAFETY.md).

## Supported units

Units in the library have a list proven in a car. Yours does not need to be here: without
a list, the agent works one out with you.

| Unit | Family | Chip | Android | Build | Screen | Car | Phone projection | Car checks |
|---|---|---|---|---|---|---|---|---|
| [fyt-uis7865-toyota-chr](units/fyt-uis7865-toyota-chr/) | FYT | UIS7865 | 14 (SDK 34) | UP1A.231005.007 | 1280x720 | Toyota C-HR | CarPlay through Car Link 2.0 | not recorded yet |

Details are in [units/](units/README.md). To add yours, see [Contributing](#contributing).

## Doing it by hand

You need Python 3.9 or newer and adb. Connect first ([docs/connecting.md](docs/connecting.md)),
then, with the car parked:

| Step | Command |
|---|---|
| Identify the unit and its true Android version | `python3 tools/dash.py probe` |
| Back up | `python3 tools/dash.py backup` |
| Classify every package | `python3 tools/dash.py inventory` |
| See what a list would do | `python3 tools/dash.py plan units/<unit>/debloat.txt` |
| Disable the next batch of up to five | `python3 tools/dash.py apply units/<unit>/debloat.txt --parked` |
| After each batch | Do the [car checklist](docs/checklist.md) |
| Undo the last batch | `python3 tools/dash.py restore --last-batch` |
| Save plain adb undo commands | `python3 tools/dash.py restore-script --out restore.txt` |
| Prove debugging is closed afterwards | `python3 tools/dash.py closed 192.0.2.10` |

To write your own list, copy the format in [docs/workflows/unit-list.md](docs/workflows/unit-list.md):
one package per line, with a comment saying what it is.

With adb alone, the same changes are `adb shell pm disable-user --user 0 <package>` and
`adb shell pm enable --user 0 <package>`. The tool adds the protection, the record and
the checks; doing it by hand means doing those yourself.

## Restoring

Everything the tool did can be undone, in one line:

```
python3 tools/dash.py restore
```

There are two more ways back, with plain adb and from the unit's own Settings, Apps page,
without a laptop. See [docs/restore.md](docs/restore.md).

## After a firmware update

A firmware update can turn apps back on. Connect and run:

```
python3 tools/dash.py check units/<unit>/debloat.txt
```

It lists what came back. `check --fix --parked` switches them off again, through the same
protection as the first time.

## Questions people ask

**Is it safe?** It only switches apps off for the main user; nothing is uninstalled, and
the tool refuses to touch Android itself, your home screen and car functions. Changes go
in batches of at most five, with you checking the car after each, and every change is
recorded so it can be undone. It cannot make anything permanent.

**Will CarPlay or Android Auto still work?** The apps that bring them to the screen are
protected, and phone projection is the last check of every session. Wireless CarPlay and
Android Auto use the unit's Wi-Fi, so the laptop's connection drops during that check;
the agent warns you first.

**What about firmware updates?** Update apps are kept on unless you say otherwise. After
an update, run `check` (above).

**Is debugging a security hole?** While it is on, yes: anyone on the same network that the
unit accepts could control it. That is why every session ends with debugging switched off
and `closed` proving the port is shut. Leave it off when you are done.

## Contributing

The most useful contribution is your unit's list, so the next owner of the same board can
skip the discovery step. Your agent can prepare it with
[docs/workflows/unit-list.md](docs/workflows/unit-list.md). See [CONTRIBUTING.md](CONTRIBUTING.md)
for the review rules, and [AGENTS.md](AGENTS.md) for the rules every coding agent follows here.

## Credits

cleanyourdash learned its approach from cleanyourtv by Gathin23, and its vehicle
protection and car checklist ideas from CleanYourHeadUnit by maxhayim. See
[CREDITS.md](CREDITS.md).

## How this project is built

cleanyourdash is written with Claude Code, an AI coding agent, and directed and reviewed by
its maintainer. It is built test first against a simulated head unit, and the safety rules
are enforced in code and proven by tests.

The official home of this project is
[github.com/dgr8akki/cleanyourdash](https://github.com/dgr8akki/cleanyourdash).

## Legal

Use at your own risk. Never use or change the head unit while driving. cleanyourdash is
not affiliated with or endorsed by any head unit maker, Apple or Google. CarPlay is a
trademark of Apple Inc. Android and Android Auto are trademarks of Google LLC.

## Licence

MIT. See [LICENSE](LICENSE).
