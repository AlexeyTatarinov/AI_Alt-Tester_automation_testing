# Boss Room: known bugs published online (collected 2026-12-04)

Our build: upstream main `1299ba4f` (changelog top release 3.0.0), upgraded locally to Unity 6000.3.28f1.
Sources: GitHub issues of Unity-Technologies/com.unity.multiplayer.samples.coop (list of titles read; bodies of the ones below read in part) and the project's CHANGELOG.md. Not exhaustive: Unity forums/Discord not searched in depth. None of these was reproduced by us unless stated.

## Open issues on GitHub
| # | Date | Report | Sign to watch for |
|---|---|---|---|
| [932](https://github.com/Unity-Technologies/com.unity.multiplayer.samples.coop/issues/932) | 2026-11-10 | Cannot move with left mouse | click gives no movement |
| [931](https://github.com/Unity-Technologies/com.unity.multiplayer.samples.coop/issues/931) | 2026-06-26 | Mouse buttons dead in Editor; build is fine | Editor only |
| [930](https://github.com/Unity-Technologies/com.unity.multiplayer.samples.coop/issues/930) | 2026-05-28 | Built client never connects (reporter suspects own auth setup) | client loads forever |
| [929](https://github.com/Unity-Technologies/com.unity.multiplayer.samples.coop/issues/929) | 2026-02-05 | No input in Editor; fine in standalone | Editor only |

## Reported or listed earlier, marked fixed or old (regression watch)
- Rogue/Tank skills and walls: "boss knock-back sent players through walls" (fixed, changelog); "areas require updates to geometry seams and collisions, short walls and lava pits" (old known issue); "top of door shouldn't be clickable/traversable" (fixed).
- "Rogue looks like it's still dashing after teleport" (fixed).
- Tank shield: charge animation stuck on multiple invocations (#742, fixed); rare exception when Shield Aura intercepts the boss charge.
- Boss charge: missing collider exception (#364, closed).
- Door state wrong for late joiners (fixed). Dead imps look alive to late joiners (#682, closed).
- Reconnect: big teleport to old position (old known issue).
- Cannot start as host after joining an IP with no host (#493, closed).
- Second client cannot connect by IP when host is a build (#377, closed).
- Host leaves, some clients stay in the dungeon (old known issue).

## Our own observation, not found published
- 2026-12-04, owner: the client hero (Rogue by its action ids 8/9/10) used skill 2 (RogueDashAttack) and went through a wall, out of the geometry, and could not get back. Our script triggered the skill with RequestAction and a target, not with the mouse. Not reproduced a second time; not tried by hand.
  Code: DashAttackAction teleports to ActionUtils.GetDashDestination(..., stopAtObstructions: true); the only wall protection is a line-of-sight check to the destination. Cause not established.

### Second occurrence, 2026-12-04 about 23:20 (during a scripted dash series)
- Owner watched the Rogue's dash take it through the wall.
- Afterwards, in both copies, the hero stood at about (21.2, 0, 34.9), drawn on the outer edge of a wall with imps. Two walk requests of 8 s each toward the room left it within 1 m: stuck.
- host.log showed no "NavMeshAgent.Warp failed" warning, so that warning is not a usable signal.
- Screenshot: `scripts/bossroom/out/dash_wall_20261204.png`. The exact start point and target of the dash were not recorded.

## Signals (not automated yet)
- Hero position stays unchanged while a move is requested for > 5 s, or enemies cannot be reached from it: possible "out of geometry".
- Exceptions in `C:\Games\BossRoom_build\host.log` / `client.log` (Boss charge, Shield Aura).
