# The car checklist

Do these checks in the car after every batch, after the restart check, and once more at
the end. Only the real controls count: press the real buttons and select the real gear.
A key press sent over adb, or a screenshot, is not proof that a camera or a button works.

The car stays parked. For the reverse check, keep your foot on the brake and the
handbrake on.

| Check | Key in `unit.json` | What you do | It passes when |
|---|---|---|---|
| Reverse camera | `reverse_camera` | Select reverse, then leave reverse. | The camera picture appears within a second or two, with guide lines if you had them, and goes away when you leave reverse. |
| Steering wheel buttons | `steering_wheel_keys` | Press each button once: volume up and down, next and previous, mute, answer and hang up, voice. | Each button does what it did before. |
| Radio | `radio` | Open the radio app, play a station and change station. | You hear the station and the change works. Tick "not fitted" if your unit has no radio. |
| Bluetooth call | `bluetooth_call` | With your phone paired, make or receive a short call. | Both sides hear each other, through the car speakers and microphone. |
| Audio output | `audio_output` | Play music from the unit or your phone, and change the volume. | Sound comes from every speaker, through your amplifier if you have one, and the volume follows. |
| Phone projection | `phone_projection` | Connect your phone for CarPlay or Android Auto. Done last: wireless projection takes over the unit's Wi-Fi. | CarPlay or Android Auto appears and plays audio. |
| Restart | `restart` | Turn the ignition off, wait until the unit sleeps, and turn it on again. | The unit starts, and the checks above still pass. |

When a check fails, stop and restore the last batch:

```
python3 tools/dash.py restore --last-batch
```

Then tell your agent which check failed. It works out which package in that batch was the
likely cause, marks it `#keep` in your list, and carries on with the rest.

If a check was already failing before you started, say so: it is not caused by this tool,
and the batch does not need to be restored.

Record each result in the unit's `unit.json` as `pass`, `fail` or `not_fitted`, with the date.
