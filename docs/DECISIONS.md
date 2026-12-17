# Decisions

Choices made where `docs/DESIGN.md` was silent, or where the owner changed it. Each one
follows the principles in the project plan: safety first, disable never uninstall,
protection in code, small core, plain language.

| # | Area | Decision | Why |
|---|---|---|---|
| 1 | Git | Version 0.1 is built directly on `main` instead of a `build/v0.1` branch and a pull request. | The owner asked for it. Branch protection is switched on last so it does not block the build. |
