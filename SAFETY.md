# Safety rules

A head unit is part of a car. These rules hold in every session, whatever an agent is
asked to do. The prompt explains them; the tool enforces them in code, and the test suite
proves the code does.

Each rule below names the words pinned in [PROMPT.md](PROMPT.md) (a test fails if the
prompt loses them), the code that enforces the rule, and the tests that prove it.
Changes to this file, to `data/protected.json` or to CI go through an issue for the
maintainer first. See [CONTRIBUTING.md](CONTRIBUTING.md).

## 1. The car is parked for the whole session

`apply` and `check --fix` refuse to run without `--parked` and explain why. Nothing is
read from or sent to the unit before that check.

**Pinned in PROMPT.md:** "The car is parked and stays parked."

**Code:** `tools/dashlib/apply.py`, `tools/dashlib/check.py`

**Tests:**
- `tests/test_apply.py::ApplyTest::test_apply_without_parked_exits_1_and_changes_nothing`
- `tests/test_check.py::CheckTest::test_fix_needs_parked`

## 2. Only disable and enable change the unit

The only commands that change a unit are `pm disable-user --user 0 <package>` and
`pm enable --user 0 <package>`. Never uninstall, never root, never reboot, never a
firmware, MCU or Home change, never a key press or an app start. Everything can be
enabled again.

**Pinned in PROMPT.md:** "Everything is reversible: nothing is uninstalled."

**Code:** `tools/dashlib/apply.py`, `tools/dashlib/restore.py`, `tools/dashlib/adb.py`

**Tests:**
- `tests/test_safety.py::SourceTest::test_only_disable_and_enable_change_the_unit`
- `tests/test_safety.py::SourceTest::test_never_uninstalls_reboots_injects_input_or_starts_an_app`
- `tests/test_apply.py::ApplyTest::test_one_pm_command_per_adb_call`

## 3. Back up first, and record every change before making it

`backup` saves the package lists, properties, settings and Home, and only reads.
`apply` writes its record before the first change and before each one after it. If the
record cannot be written, nothing is changed.

**Pinned in PROMPT.md:** "Run `tools/dash.py backup` before changing anything."

**Code:** `tools/dashlib/backup.py`, `tools/dashlib/record.py`, `tools/dashlib/apply.py`

**Tests:**
- `tests/test_backup.py::BackupTest::test_writes_every_expected_file_and_a_matching_manifest`
- `tests/test_backup.py::BackupTest::test_backup_changes_nothing_on_the_unit`
- `tests/test_apply.py::ApplyTest::test_the_record_is_written_before_the_first_change`
- `tests/test_apply.py::ApplyTest::test_when_the_record_cannot_be_written_nothing_is_changed`
- `tests/test_apply.py::ApplyTest::test_a_dropped_connection_mid_batch_leaves_a_record_that_matches_the_unit`

## 4. Android core and Home are never disabled

A list that names an Android core package, the app that owns Home or any app that
answers Home is refused before anything changes. There is no flag that overrides this.

**Pinned in PROMPT.md:** "Never propose anything the tool marks as core or home."

**Code:** `tools/dashlib/classify.py`, `tools/dashlib/apply.py`, `data/protected.json`

**Tests:**
- `tests/test_apply.py::ApplyTest::test_a_list_with_a_core_package_exits_1_before_any_change`
- `tests/test_apply.py::ApplyTest::test_core_cannot_be_allowed`
- `tests/test_apply.py::ApplyTest::test_a_list_with_the_home_owner_exits_1_before_any_change`
- `tests/test_classify.py::RuleOrderTest::test_core_wins_over_every_later_rule`
- `tests/test_classify.py::RuleOrderTest::test_home_owner_and_claimants_are_home`

## 5. Car functions and phone projection stay on without evidence

Packages in the board family's namespace, packages whose names point to a car function,
and phone projection bridges are skipped unless the unit list shows evidence and the
owner agrees. Then `--allow` names that one package. There is no wildcard and no "allow
all".

**Pinned in PROMPT.md:** "keep it unless you can show me evidence it is not needed and I agree."

**Code:** `tools/dashlib/classify.py`, `tools/dashlib/apply.py`, `data/protected.json`

**Tests:**
- `tests/test_apply.py::ApplyTest::test_vehicle_keyword_and_link_packages_are_skipped_without_allow`
- `tests/test_apply.py::ApplyTest::test_allow_permits_exactly_the_named_package`
- `tests/test_apply.py::ApplyTest::test_allow_takes_no_wildcard_and_must_name_a_listed_package`
- `tests/test_classify.py::RuleOrderTest::test_link_is_protected_with_projection_and_not_without`
- `tests/test_classify.py::RuleOrderTest::test_family_namespaces_are_vehicle_only_for_their_family`

## 6. Small batches, with the car checklist after each

`apply` disables at most five packages per run, then stops and prints the car checklist.
The next run continues with the next batch.

**Pinned in PROMPT.md:** "in batches of at most five."

**Code:** `tools/dashlib/apply.py`

**Tests:**
- `tests/test_apply.py::ApplyTest::test_a_batch_stops_at_n_and_a_second_run_continues`
- `tests/test_apply.py::ApplyTest::test_default_batch_is_five_and_larger_batches_are_refused`
- `tests/test_apply.py::ApplyTest::test_prints_the_car_checklist_after_a_batch`

## 7. Only the real controls prove a car check

The owner selects reverse, presses each steering wheel button and plays the radio and
audio. An injected key press or a screenshot proves nothing, and the tool has no command
that sends one.

**Pinned in PROMPT.md:** "A key press you inject is not proof."

**Code:** `tools/dashlib/apply.py`, `docs/checklist.md`

**Tests:**
- `tests/test_apply.py::ApplyTest::test_prints_the_car_checklist_after_a_batch`
- `tests/test_docs.py::DocsTest::test_the_car_checklist_covers_every_check_a_unit_records`
- `tests/test_safety.py::SourceTest::test_never_uninstalls_reboots_injects_input_or_starts_an_app`

## 8. Never start a factory or test app

Factory, test, engineering and production menus can change car settings and the MCU.
The agent reads packages with `dumpsys package` and never starts them. The tool cannot
start an app at all.

**Pinned in PROMPT.md:** "Never start an app whose name says factory, test, engineering or production, not even to look."

**Code:** `tools/dashlib/adb.py`

**Tests:**
- `tests/test_safety.py::SourceTest::test_never_uninstalls_reboots_injects_input_or_starts_an_app`

## 9. One command per adb call, never a chained shell line

Each change is its own adb call. Every word sent to the unit is checked first, so shell
syntax such as `;`, `&&`, `|` or `$( )` can never reach the unit.

**Code:** `tools/dashlib/adb.py`

**Tests:**
- `tests/test_adb.py::AdbTest::test_never_joins_two_commands_into_one_shell_call`
- `tests/test_adb.py::AdbTest::test_each_word_is_sent_as_its_own_argument`
- `tests/test_apply.py::ApplyTest::test_one_pm_command_per_adb_call`

## 10. Every change is verified

After each disable, the tool reads the unit's disabled packages and confirms the change.
A package the unit refuses, or that reports success and stays on, is reported, and the
run ends with exit 3. `restore` checks the same way.

**Code:** `tools/dashlib/apply.py`, `tools/dashlib/restore.py`

**Tests:**
- `tests/test_apply.py::ApplyTest::test_each_disable_is_verified_and_a_silent_noop_exits_3`
- `tests/test_apply.py::ApplyTest::test_a_refused_disable_is_reported_and_the_run_continues`
- `tests/test_restore.py::RestoreTest::test_restore_reports_anything_that_stayed_disabled`

## 11. Restore puts back exactly what the tool changed

`restore` enables what `apply` disabled, from the record: everything, one package or the
last batch. A package that was already off before the first `apply` stays off. Running
it twice is safe, and `restore-script` gives plain adb lines for emergencies.

**Code:** `tools/dashlib/restore.py`, `tools/dashlib/record.py`

**Tests:**
- `tests/test_restore.py::RestoreTest::test_restore_enables_everything_apply_disabled`
- `tests/test_restore.py::RestoreTest::test_restore_leaves_packages_that_were_disabled_beforehand`
- `tests/test_restore.py::RestoreTest::test_a_package_disabled_beforehand_is_never_enabled_even_when_named`
- `tests/test_restore.py::RestoreTest::test_restore_run_twice_is_safe`
- `tests/test_restore.py::RestoreScriptTest::test_one_enable_line_per_applied_package_and_nothing_else`

## 12. A refusal is final

When the tool refuses, it says why and exits with a non-zero code: 1 for a safety rule,
2 for a connection problem, 3 when the unit did not end as expected. The agent stops and
tells the owner; it never works around a refusal with its own commands.

**Pinned in PROMPT.md:** "never work around something it refuses."

**Code:** `tools/dashlib/errors.py`, `tools/dashlib/adb.py`, `tools/dashlib/apply.py`

**Tests:**
- `tests/test_apply.py::ApplyTest::test_a_list_with_a_core_package_exits_1_before_any_change`
- `tests/test_adb.py::AdbTest::test_unauthorized_is_exit_2_with_a_plain_message`
- `tests/test_adb.py::AdbTest::test_dropped_connection_is_exit_2`

## 13. Debugging is closed at the end, and proven closed

The owner switches off Wireless debugging, ADB over network and USB debugging, and
`closed` proves the port refuses connections.

**Pinned in PROMPT.md:** "prove the port is closed with `tools/dash.py closed <unit address>`."

**Code:** `tools/dashlib/netcheck.py`

**Tests:**
- `tests/test_netcheck.py::ClosedTest::test_exit_0_when_the_port_refuses`
- `tests/test_netcheck.py::ClosedTest::test_exit_1_when_the_port_is_open`
- `tests/test_netcheck.py::ClosedTest::test_exit_2_when_nothing_answers`

## 14. Never scan the network

The agent connects to the unit's own address only. `closed` takes one address and one
port and refuses ranges, masks and wildcards.

**Pinned in PROMPT.md:** "Do not scan beyond the unit's own address."

**Code:** `tools/dashlib/netcheck.py`

**Tests:**
- `tests/test_netcheck.py::ClosedTest::test_one_host_only`

## 15. No personal identifiers leave the laptop

Records are kept under a hash of the build fingerprint, never a serial number. `report`
removes serial numbers, MAC addresses, IP addresses, Wi-Fi names and accounts, scans its
output again, and writes nothing if any remain.

**Code:** `tools/dashlib/sanitise.py`, `tools/dashlib/report.py`, `tools/dashlib/record.py`

**Tests:**
- `tests/test_report.py::ReportTest::test_output_contains_no_identifiers`
- `tests/test_sanitise.py::SanitiseTest::test_finds_each_kind_of_identifier`
- `tests/test_apply.py::ApplyTest::test_record_lives_under_the_unit_id_never_the_serial`

## 16. A lost connection stops the tool cleanly

When adb reports `offline`, `unauthorized` or no device, or the connection drops, the
tool stops with exit 2 and a plain message. The record is kept, and the next run
reconciles it with the unit.

**Code:** `tools/dashlib/adb.py`, `tools/dashlib/record.py`

**Tests:**
- `tests/test_adb.py::AdbTest::test_offline_is_exit_2_with_a_plain_message`
- `tests/test_adb.py::AdbTest::test_no_device_is_exit_2_with_a_plain_message`
- `tests/test_apply.py::ApplyTest::test_a_dropped_connection_mid_batch_leaves_a_record_that_matches_the_unit`
