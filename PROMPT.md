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
working folder, clone https://github.com/dgr8akki/cleanyourdash first and work from there.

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
