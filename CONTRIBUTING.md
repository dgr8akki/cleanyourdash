# Contributing

Thank you for helping. The most valuable contribution is a unit list: one folder in
`units/` that lets the next owner of the same board skip the discovery step.

## Add your unit

You can do all of this with your own coding agent. Point it at
[docs/workflows/unit-list.md](docs/workflows/unit-list.md) and check its work.

1. Run a session with [PROMPT.md](PROMPT.md) and finish it: every batch checked in the
   car, the restart check done, debugging closed.
2. Run `python3 tools/dash.py report` for a `unit.json` draft with identifiers removed.
3. Create `units/<family>-<chip>-<car>/` with `unit.json`, `debloat.txt` and `notes.md`.
4. Regenerate the table with `python3 tools/dash.py report --table > units/README.md`.
5. Run the tests: `python3 -m unittest discover -s tests -v`.
6. Open a pull request using the template.

If a pull request is too much, open a "Unit report" issue instead and paste the draft.

## How lists are reviewed

- Every line names what the package is and the evidence for disabling it.
- The car checks are recorded with dates. A list without them is welcome as a draft,
  but is not merged until someone has checked it in a car.
- No core or Home package, ever. The tests refuse them.
- A protected package (vehicle, keyword or link) needs evidence that it is not needed,
  and a note that it needs `--allow`.
- No IP addresses, MAC addresses, serial numbers, Wi-Fi names or account names anywhere.
- Statements about a unit come only from its record. If you did not check it, do not
  claim it.

## Where an idea goes

| Idea | Where |
|---|---|
| A unit list, a fix, a test, a docs improvement | A pull request. One topic per pull request. |
| A car function stopped working after a session | The "A protected function broke" issue form. These are handled first. |
| A change to the safety rules, `data/protected.json` or CI | An issue for the maintainer. Please do not open a pull request for these. |
| A security problem | Privately, as described in [SECURITY.md](SECURITY.md). |
| A question or an idea for later | GitHub Discussions. |

## Working on the tool

- Python 3.9 or newer, standard library only. Nothing to install.
- Test first: write the test, watch it fail for the right reason, then write the code.
  `tests/fake_adb.py` stands in for a head unit, so no unit, network or adb is needed.
- Every commit leaves the suite green.
- Commit titles are `area: what changed`, as in [AGENTS.md](AGENTS.md).
- The safety rules in [SAFETY.md](SAFETY.md) are not negotiable.

Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).
