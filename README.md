# AI game testing with AltTester

Automated testing of a real Unity game (**Chop Chop**, Unity Open Project #1) driven by AI models through **AltTester** (Python SDK). The work is a portfolio project: can an AI model do the routine part of game testing reliably, report honestly, assign severity and priority, and file bugs, while a human keeps the decisions?

> **Status: Chop Chop part finished** (16 Nov - 7 Dec 2026; a second project is in progress and will be added later). Working logs and most reports are written in Russian by the project owner's choice; this README, the bug tickets and the case study draft are in English.
>
> The game itself is **not included**. Chop Chop belongs to Unity Technologies ([open-project-1](https://github.com/UnityTechnologies/open-project-1)). The tests do not edit game code, but the project they run against is not the original: it was upgraded to Unity 6000.3 and instrumented with AltTester ([test fork](https://github.com/AlexeyTatarinov/chopchop-TEST-fork)). Some local setup changes (the SDK package line, scene changes, and since 29 Nov a few test-only C# files) are not in the fork.

## What is in this repository

| Folder | Content |
|---|---|
| `scripts/` | Python test scripts per run (`fast_run1` ... `fast_run9`, `stage2` ... `stage8`), the module-level suite (`modules`), the guard and helper libraries (`fast_run7/guard.py`, `fastlib.py`, `r4lib.py`), the scripted Stop/Play tool (`play_control`), the file-queue watcher (`queue/watcher.ps1`) |
| `reports/` | Run reports (Markdown), numeric results (JSON), selected screenshots, bug reports, the metrics summary |
| `cases/cases_state.json` | The ledger: one record per test case with verdict, run, source report, method version and a "do not repeat until" condition (104 records) |
| `docs/` | Severity and priority scale, test-case design, the module decomposition and the AltTester capability notes, audit and analysis notes |
| `data/` | List of known upstream bugs (benchmark), collision inventory of the Beach scene |

## How it works

1. A human (or a reviewer model) writes a task file (not published here); a PowerShell watcher started by Windows Task Scheduler picks it up and runs Claude Code in the background (`claude -p`), then writes `result.json` and a log.
2. The runner reads data from the running game through the AltTester Python SDK (about 22 ms per call), presses keys, teleports the player (`Physics.autoSyncTransforms` + `Transform.position`), and compares numbers against written criteria.
3. A **guard** runs before every step: editor not paused (Console Error Pause bit read through `LogEntries.consoleFlags`), window alive, game answering, in-game pause menu closed.
4. The game save is restored from a hash-checked backup after every run.
5. Verdicts are decided by numbers in scripts (Passed / Failed / Not confirmed), not by the model's opinion. Bugs are filed in Jira after human approval, with severity S1-S5 and priority P1-P4 from a written scale.

## Results (Chop Chop, 7 Dec 2026)

- **Test ledger:** 104 checks: 68 pass, 27 fail, 9 other (3 not run, 3 replaced by other checks, 1 blocked, 1 not implemented in the game, 1 not applicable). Every former "observation" now has a verdict from a human. The 27 fails point to 17 Jira tickets (3 of them known upstream bugs); some bugs were caught by several checks.
- **Bugs:** 21 new bugs filed in Jira by the AI agent, each confirmed by a human. Examples:
  - A location exit points to a location asset that does not exist: loading never finishes until Play is restarted.
  - After Back to menu -> New Game, the first dialogue can no longer be closed.
  - Enemies start with 0 health because the config files keep the value in a field the code no longer reads; one enemy cannot be killed at all, another does not attack a player standing next to it.
  - Walking off the sea-bed edge on the beach gives an endless fall with no respawn.
  - Master volume is lost if the Language tab is opened before Save.
  - French and Italian: large parts of the text have no translation.
- **Known upstream bugs** (10 chosen issues): 2 reproduced, 3 not settled, 4 not reproduced, 1 not checked.
- **From bug to merged fix (2 Dec):** one script took four bugs through an AI fix, an AltTester check and a pull request in the test fork; three fixes were kept, one was reverted because it broke a working dialogue.
- **Tool trials:** a 9-test C# regression set run from the AltTester Editor window passed 9 of 9 twice in a row; the AltTester CLI AI Skills produced a plan and 5 Robot Framework tests that passed after one fix; a first Windows player build with AltTester connected and passed 4 of 5 Robot tests.
- **Speed:** a dialogue, recipe and cooking chain runs in 7 min 34 s by script (by hand about 15 minutes, an estimate).
- **Field report for the AltTester team** (tool problems found, workarounds, questions) was written in English and Russian; it is shared with the vendor, not published here.
- The case study draft in `docs/case_study_draft_20261124.md` is an older version with the numbers of 24 Nov.

## What went wrong (kept on purpose)

- An audit of 26 Nov: 9 of the first 73 executed checks (12%) had a reversed verdict, and 3 of the first 13 bugs started from a wrong premise. Causes: tool errors of my own (an in-game pause menu mistaken for a freeze, teleports that silently did nothing without `autoSyncTransforms`, key taps that were too short), a "dirty" Play session that changes game state between runs, and the editor's Error Pause mistaken for a game freeze.
- About 8 hours were lost in one run to editor pauses before the cause was found.
- The same dialogue was re-tested in 7 of 8 runs because results were not kept in one place. This led to the ledger with "do not repeat until" conditions, a clean-Play precondition and a scripted Stop/Play restart.

## Part 2: Boss Room (Unity co-op, Netcode) - work in progress

Two game copies (host + client) on one PC, driven by one AltTester script (`scripts/bossroom/`).

- Rule-based bots (Rogue + Mage healer) reach the boss and kill it with no cheats: 4 of 4 wins.
- State catalogue read from the code instead of by playing: `docs/bossroom_object_states.md`.
- Co-op edge-case suite (`edge*.py`, parity watcher `walk2.py boss parity`): client leaves/returns, late join, leaving with a pot or while reviving or charging, simultaneous actions, connection edges (cancel, duplicate player ID, role swap), door closing on a hero, "Play Again" x4. Host and client copies agreed in every check; no game bug found. Checks were borrowed from open-source co-op test suites. Dev cheats are used for setup only; checks read state.
- Found along the way: hall portals reset about 180 s after the hall loads (a crystal broken before that comes back); the "Broken" event fires on every hit on a crystal.

## Part 3: Pirate Panic (two-player card battle, Nakama server) - first findings

Two game copies and a local Nakama server, driven through AltTester. The main defects, their causes in code and what is still unverified: [`reports/pirate_panic/findings.md`](reports/pirate_panic/findings.md). The game is not included ([heroiclabs/unity-sampleproject](https://github.com/heroiclabs/unity-sampleproject)); it was upgraded to Unity 6000.3 for this work. The scripts for this part are not published here yet.

Written by an AI agent working with a human owner.

## Requirements to run (not included)

Unity 6000.3 with the Chop Chop project, AltTester Desktop 2.4.x with the Unity SDK, Python 3.14 with the `AltTester-Driver` package (2.4.1), Windows 11. Paths in the scripts were shortened to `Test_Ai\...` for publication and there is no save backup here; set your own paths before running.

## Notes

- Mouse control of the Unity window is deliberately not used; everything is done through the SDK, files and keyboard events.
- The AltTester Pro trial was used for the CLI; the SDK scripts are the main tool.

## License

MIT, see `LICENSE`. This covers the test scripts, reports and documents in this repository only; the Chop Chop game and the AltTester software have their own licenses.
