## What this changes

<!-- One topic per pull request. -->

## Tried on

<!-- The unit: family, chip, true Android version (from `probe`), build and MCU string.
     Or say it was tested only against the simulated units. -->

## Car checks

<!-- For a unit list: the result of each check in docs/checklist.md, with the date. -->

## Checklist

- [ ] `python3 -m unittest discover -s tests -v` passes.
- [ ] No IP addresses, MAC addresses, serial numbers, Wi-Fi names or account names.
- [ ] Every list line has a comment saying what the package is and the evidence.
- [ ] No change to `SAFETY.md`, `data/protected.json` or CI (those go through an issue first).
