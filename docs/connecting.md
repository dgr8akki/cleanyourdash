# Connecting your laptop to the head unit

cleanyourdash talks to the head unit with `adb`, the Android debugging tool. You need
three things: adb on the laptop, debugging switched on in the unit, and a connection
between the two, over Wi-Fi or a USB cable.

The address `192.0.2.10` below is an example. Use your unit's own address.

## 1. Install adb on the laptop

Install Android SDK Platform Tools from
[developer.android.com/tools/releases/platform-tools](https://developer.android.com/tools/releases/platform-tools),
or with a package manager:

| System | Command |
|---|---|
| macOS (Homebrew) | `brew install android-platform-tools` |
| Debian or Ubuntu | `sudo apt install adb` |
| Windows (winget) | `winget install Google.PlatformTools` |

Check it works with `adb version`. If adb is somewhere unusual, set `DASH_ADB` to its path.

## 2. Find Developer options on the unit

Aftermarket head units hide Developer options in different places. Look for it by board
family, which `tools/dash.py probe` reports once you are connected, or try each of these:

| Family | Where to look |
|---|---|
| Most units (FYT, MTC, generic) | Settings, About (or System, About), then tap **Build number** seven times. Developer options then appears under Settings or Settings, System. |
| FYT | Some FYT units hide Build number taps and ask for a code instead. Look in the unit's own car settings or factory settings page; owners share codes in the XDA Forums head unit threads. Never change anything in a factory settings page. |
| MTC | Settings, About device, Build number, seven taps. Some MTC firmware also has ADB switches under Settings, Factory, which ask for a code. Do not change other factory settings. |
| DoFun (TW) | Settings, About, Build number, seven taps. |

In Developer options, switch on:

- **USB debugging**, always.
- **Wireless debugging** (Android 11 and later), or **ADB over network** / **ADB debugging
  over Wi-Fi**, if you see either.

If none of this works on your unit, look in `docs/troubleshooting.md`.

## 3a. Connect over Wi-Fi, port 5555

Put the laptop and the unit on the same Wi-Fi network. Your phone's hotspot is fine
(see the notes below). Find the unit's address in its Wi-Fi settings: open the network
it is connected to and look for IP address.

```
adb connect 192.0.2.10:5555
adb devices
```

The first time, the unit shows **Allow debugging?** (sometimes **Allow USB debugging?**
even over Wi-Fi). Tick **Always allow from this computer** and press **Allow**.
`adb devices` then shows the unit as `device`.

## 3b. Connect with Wireless debugging and a pairing code

On Android 11 and later units with **Wireless debugging**:

1. Open Developer options, Wireless debugging, and switch it on.
2. Tap **Pair device with pairing code**. The unit shows an address with a port and a
   six digit code.
3. On the laptop, pair once, using that address and port:

   ```
   adb pair 192.0.2.10:37123
   ```

   and type the code when asked.
4. Back on the Wireless debugging page, read the address and port under **IP address &
   Port** (a different port from the pairing one) and connect:

   ```
   adb connect 192.0.2.10:41567
   ```

## 3c. Connect with a USB cable

Many head units have USB ports that only work as a host, for sticks and phones, so a
laptop is not seen on them. If yours has a port marked OTG, or a cable meant for
debugging, use that. Connect, accept the **Allow USB debugging?** prompt on the unit,
and check with `adb devices`. If nothing appears, use Wi-Fi instead.

## 4. Tell cleanyourdash which unit to use

With one device connected, nothing else is needed. With more than one (a phone on USB as
well, say), name the unit:

| Shell | Command |
|---|---|
| macOS, Linux | `export DASH_SERIAL=192.0.2.10:5555` |
| Windows PowerShell | `$env:DASH_SERIAL = "192.0.2.10:5555"` |

Then `python3 tools/dash.py probe` should describe the unit.

## Notes

**macOS Local Network permission.** Recent macOS versions ask before a terminal app may
reach devices on the local network. If `adb connect` times out while the unit is
reachable, open System Settings, Privacy & Security, Local Network, and switch on your
terminal app (Terminal, iTerm, or the app your coding agent runs in), then try again.

**Phone hotspot.** Put both the laptop and the unit on your phone's hotspot. Some phones
keep hotspot clients apart from each other; if `adb connect` times out, try another
network or a USB cable.

**Wireless CarPlay and Android Auto use the unit's Wi-Fi.** When your phone connects for
wireless projection, the unit leaves your network and the laptop loses its connection.
That is why the phone projection check comes last. Reconnect afterwards with
`adb connect`.

**After the session,** switch off Wireless debugging, ADB over network and USB debugging,
and prove the port is closed:

```
python3 tools/dash.py closed 192.0.2.10
```
