# Production readiness - GhostType (live trial)

GhostType is a local desktop app, so a web-service checklist (databases, queues, Kubernetes,
load balancers, on-call) mostly does not apply. This maps each area to what *does*.

Legend: DONE = in the repo | TODO = needs you | N/A = not applicable to a local app

## Code, data & state
| Item | Status | Notes |
|---|---|---|
| Automated tests in CI | DONE | `tests/` (cleanup, config, logging, single-instance); GitHub Actions on Windows + Linux |
| Tests for hotkey/mic/paste (OS-level) | TODO | Needs manual run on a real machine - use the trial checklist below |
| DB migrations / backups | N/A | No database. The only state is `config.json` |
| Config safety | DONE | Bad/missing/mistyped settings fall back to defaults; app always starts |
| Timeouts/retries/rate limits | N/A | No network calls at runtime after the model is downloaded |

## Configuration, secrets & security
| Item | Status | Notes |
|---|---|---|
| Secrets in a manager | N/A | The app has no secrets, API keys or accounts |
| Input validation | DONE | Config values type-checked; hotkey names whitelisted |
| Dependency scanning | TODO | Enable GitHub Dependabot + `pip-audit`; pin a `requirements.lock` from a working install |
| Privacy | DONE | Local-only audio, transcripts not logged by default - see PRIVACY.md |
| Code signing | TODO | Unsigned .exe triggers Windows SmartScreen. Fine for a trial with a known user; sign (or distribute via the Microsoft Store) before a wider release |

## Packaging & delivery
| Item | Status | Notes |
|---|---|---|
| Reproducible build | DONE (untested) | `build_windows.bat` (PyInstaller); CI builds an artifact on `v*` tags. **Run it once and smoke-test the .exe before sending it** |
| Installer / auto-update | TODO | Trial = zip the `dist\GhostType` folder. Installer (Inno Setup/MSIX) and auto-update come later |
| Versioning | DONE | `config.__version__`, shown in the tray menu; tag releases `vX.Y.Z` |
| Start on login | PARTIAL | `install_autostart.py` works from source; not yet wired for the packaged .exe |

## Reliability & observability
| Item | Status | Notes |
|---|---|---|
| Structured logs | DONE | Rotating file log, uncaught exceptions captured, "Open log folder" in tray |
| Graceful failure | DONE | No mic / model download failure / paste error each give a clear message; tray never stuck on "recording" |
| Single instance | DONE | Second launch is refused with a message |
| Clean shutdown | DONE | Tray Quit and Ctrl+C both stop listener, mic and tray, with a forced-exit fallback |
| Alerting / dashboards / on-call | N/A | Replace with: ask the trial user to send `ghosttype.log` when something breaks |
| Rollback | DONE | Keep the previous build's zip; uninstall = delete the folder (+ `%APPDATA%\GhostType`) |

## Trial checklist (run on the trial user's real machine)
- [ ] Fresh Windows user/VM: unzip, double-click `GhostType.exe`, tray icon appears
- [ ] First-run model download works on their network (proxy/firewall can block Hugging Face)
- [ ] Dictate into Notepad, Word, a browser text box, Slack/Teams; check target apps running as Administrator
- [ ] Microphone permission prompt / Windows privacy setting handled
- [ ] Hotkey Ctrl+Win does not collide with their other tools; change `hotkey` in config if it does
- [ ] Unplug the mic and relaunch: friendly error, no crash
- [ ] Launch twice: second copy is refused
- [ ] 30-minute soak: idle CPU/RAM stay flat; latency for a 10 s phrase is acceptable (see log timing line)
- [ ] Antivirus / SmartScreen does not quarantine the exe
- [ ] Collect `ghosttype.log` and feedback after day 1
