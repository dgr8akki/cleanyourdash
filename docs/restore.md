# Putting things back

cleanyourdash only disables packages for the main user. Nothing is uninstalled, so
everything can be turned on again, in three ways. Start with the first that works for you.

## 1. With the tool

With the laptop connected to the unit:

| To put back | Command |
|---|---|
| Everything the tool disabled | `python3 tools/dash.py restore` |
| Only the most recent batch | `python3 tools/dash.py restore --last-batch` |
| One package | `python3 tools/dash.py restore --package com.example.store` |

`restore` reads the record the tool kept on your laptop (under `~/.cleanyourdash`, or
`DASH_HOME` if you set it). It never turns on a package that was already off before the
first `apply`, it checks each package afterwards, and it is safe to run twice.

If the record is somewhere else, for example copied from another laptop, name it:

```
python3 tools/dash.py restore --record path/to/record.json
```

## 2. With plain adb

If the tool will not run, write out the plain adb commands from the record:

```
python3 tools/dash.py restore-script --out restore.txt
```

Each line in `restore.txt` looks like this:

```
adb shell pm enable --user 0 com.example.store
```

Connect to the unit as in [docs/connecting.md](connecting.md), then run each line in a
terminal, one at a time. With more than one device connected, add `-s` and the unit's
address after `adb`, as in `adb -s 192.0.2.10:5555 shell pm enable --user 0 com.example.store`.

Keep a copy of `restore.txt` somewhere safe when you finish a session. It needs nothing
but adb.

## 3. From the unit itself, with no laptop

Disabled apps stay listed in the unit's own settings:

1. Open **Settings**, then **Apps** (on some units **Apps & notifications**, then **See all apps**).
2. Open the menu (three dots) and choose **Show system** if the list hides system apps.
3. Look for apps marked **Disabled**. Some units let you filter the list to disabled apps.
4. Open the app and press **Enable**.

Names on this page are app names, not package names. If you are not sure which app is
which, the restore script from step 2 lists the package names.

The Settings app itself is never disabled by this tool, so this way back always stays
open.
