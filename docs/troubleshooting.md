# Troubleshooting

Known problems and their fixes. If yours is not here, open an issue with the output of
`python3 tools/dash.py probe` (it holds no identifiers).

## The tool says "No head unit found", or `adb connect` says connection refused

- Check the unit and the laptop are on the same network, and that you used the unit's
  current address (it can change when the unit restarts).
- Check **ADB over network** or **Wireless debugging** is on in Developer options. Some
  units switch it off at every start.
- With Wireless debugging, the port changes each time it is switched on. Read it again on
  the Wireless debugging page; it is not 5555.
- On macOS, give your terminal app the Local Network permission. See
  [docs/connecting.md](connecting.md#notes).
- Phone hotspots sometimes keep their clients apart. Try another network or a USB cable.

## The tool says the unit "has not allowed this computer yet" (unauthorised)

The unit is waiting for you to accept the **Allow debugging?** prompt. Look at its
screen, tick **Always allow from this computer** and press **Allow**. If no prompt appears:

1. Run `adb kill-server`, then connect again.
2. In Developer options, choose **Revoke USB debugging authorisations**, switch debugging
   off and on, and connect again.

## The tool says the unit is "offline"

Switch debugging off and on in Developer options, then connect again. If it stays offline,
restart the unit (ignition off, wait until it sleeps, ignition on).

## Packages come back after a restart

Some firmware turns packages back on at every start. After the restart check, run:

```
python3 tools/dash.py check units/<your unit>/debloat.txt
```

It lists what came back. Note those packages in your list and in `notes.md` rather than
disabling them again at every start; `check --fix --parked` is there for the occasional
firmware update, not for a fight at every ignition.

## The unit reports a different Android version than its Settings page

Some units dress up their Settings page with a newer Android version than they run.
`probe` reads the SDK level, which cannot be dressed up, and reports the true version:

```
Android:    8.1 (SDK 27), build ...
            Its Settings page claims Android 13; it really runs Android 8.1.
```

Use the true version when you look for a unit list or contribute one.

## Developer options will not appear

Tapping **Build number** seven times works on most units. Some FYT units hide it behind a
code instead. Another owner of a UIS7865 unit reports `3368` as the factory settings code
and `7865` as the Developer options code. This has not been confirmed on the unit in
`units/`, so treat it as a hint only. Never change anything in a factory settings page:
those settings control the car interface and the MCU.

## A car function stopped working

Restore the last batch at once:

```
python3 tools/dash.py restore --last-batch
```

If that does not bring it back, restore everything with `python3 tools/dash.py restore`,
then [open an issue](../.github/ISSUE_TEMPLATE/broken-function.yml) using the "A protected
function broke" form. It is the highest priority issue type.
