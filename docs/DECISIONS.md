# Decisions

Choices made where `docs/DESIGN.md` was silent, or where the owner changed it. Each one
follows the principles in the project plan: safety first, disable never uninstall,
protection in code, small core, plain language.

| # | Area | Decision | Why |
|---|---|---|---|
| 1 | Git | Version 0.1 is built directly on `main` instead of a `build/v0.1` branch and a pull request. | The owner asked for it. Branch protection is switched on last so it does not block the build. |
| 2 | CI | One workflow, `ci`, runs on every push and pull request on all branches. | The design asks for push and pull request without naming branches; the simplest reading is all of them. |
| 3 | CI | The Ubuntu job runs on `ubuntu-24.04`, not `ubuntu-latest`. | `ubuntu-latest` is Ubuntu 26.04, for which `actions/setup-python` has no Python 3.9 build. 24.04 keeps the six combinations the design asks for. |
| 4 | Simulated unit | `drop_after: 0` in a fixture means no device is connected at all. The fake also answers `cat /proc/meminfo`, which `probe` needs for memory. | Covers "no device" without a seventh switch; memory is listed in `probe` but no command for it was named. |
