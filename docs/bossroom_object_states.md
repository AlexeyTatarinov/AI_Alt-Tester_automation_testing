# Boss Room: object states from the code (2026-12-07)

Source: C:\Games\BossRoom\Assets\Scripts\Gameplay and GameData assets. Read by Claude (AI) for the owner.
Goal: read game state from code properties via AltTester instead of guessing from play.
Assembly for all components: `Unity.BossRoom.Gameplay` (ASM in scripts). Namespace prefix: `Unity.BossRoom.Gameplay.GameplayObjects`.
Server-only logic: most fields below are real only on the **host** copy (BossHost). On the client they are default/disabled.

## 1. Characters (heroes, imps, boss): ServerCharacter + NetworkLifeState + NetworkHealthState

| State | Where | Values |
|---|---|---|
| Life | `NetworkLifeState.m_LifeState` (NetworkVariable) / `ServerCharacter.LifeState` | Alive, Fainted (heroes only), Dead (NPC only) |
| HP | `NetworkHealthState.HitPoints` / `ServerCharacter.HitPoints` | 0..BaseHP |
| Max HP | `CharacterClass.BaseHP.Value` | Tank 1200, Rogue 1000, Archer 900, Mage 800, ImpBoss 500, VandalImp 100, Imp 15, spawned enemy 25 |
| God mode | `NetworkLifeState.IsGodMode` (dev builds) | bool |
| Movement | `ServerCharacter.MovementStatus` | Idle, Normal, Uncontrolled (knockback), Slowed, Hasted, Walking |
| Forced movement | `ServerCharacterMovement.m_MovementState` | Idle, PathFollowing, Charging (dash/trample), Knockback. While Charging/Knockback the character ignores actions |
| Stealth | `ServerCharacter.IsStealthy` | bool (Rogue skill; imps ignore stealthy players) |
| Target | `ServerCharacter.TargetId` | NetworkObjectId |
| Held item | `ServerCharacter.HeldNetworkObject` | NetworkObjectId of a carried pot, 0 = nothing |
| Can act | `ServerCharacter.CanPerformActions` | true only when Alive |
| Type | `CharacterClass.CharacterType` | Tank 0, Archer 1, Mage 2, Rogue 3, Imp 4, ImpBoss 5, VandalImp 6 |

Rules from code:
- Hero at 0 HP becomes Fainted (can be revived by ReviveAction, HP set to the revive amount). NPC at 0 HP becomes Dead and despawns after `m_KilledDestroyDelaySeconds`.
- Healing is multiplied by buff `PercentHealingReceived`, damage by `PercentDamageReceived` (shield/stun change them).
- On load into the dungeon a hero keeps HP from the session (`SessionPlayerData.CurrentHitPoints`); 0 HP there means Fainted on spawn.

## 2. Enemy AI (imps, boss): AIBrain (plain C# object inside ServerCharacter)

- States: `ATTACK`, `IDLE` (WANDER is commented out). Field `m_CurrentState`. ATTACK is chosen whenever there is a hated enemy.
- Detection: `DetectRange` = override from spawner or `CharacterClass.DetectRange`: Imp 10, VandalImp 10, ImpBoss 6.5.
- An enemy starts to hate a hero who is Alive, not stealthy, within DetectRange, or who damaged it (`Hate`). Hated list `m_HatedEnemies` is cleaned of dead/fainted.
- The brain runs only while the NPC is Alive and `m_BrainEnabled`.
- Reading tip: AIBrain is not a component; read via `ServerCharacter.AIBrain.m_CurrentState` (needs max_depth).

## 3. Crystals and portals

### Breakable (crystals, pillars/columns, pots, the portal itself)
- `IsBroken` = HitPoints == 0. `IsValidTarget` = not broken. Collider is turned off while broken (server).
- Max HP: crystal 25, pillar (column) 1, portal ("EnemySpawner") 1, pot 0.
- `SpecialDamageFlags` may make an object immune to players (`NotDamagedByPlayers`).
- **Bug candidate (code):** `OnHPChanged` fires the `Broken` event when `previousValue > 0 && newValue >= 0`, so it fires on **every hit**, not only at 0 HP. Effects: the break visuals run on the first hit, and the portal re-checks its state on every hit (see below).

### EnemyPortal (+ ServerWaveSpawner on the same object)
- Portal parts: `m_BreakableElements` (2 crystals), `m_PortalBreakable` (the portal's own Breakable, HP 1), `m_DormantCooldown` = 180 s, `m_CoroDormant` (restart timer).
- `MaintainState()` runs on spawn and on every crystal `Broken` event:
  - some crystal unbroken: portal Unbreak, spawner ON;
  - all crystals broken: portal Break, spawner OFF, and start the 180 s timer if it is not running.
- After 180 s `Restart()`: both crystals back to full HP, portal unbroken, spawner ON.
- What this explains (matches BR-19 runs):
  1. On hall load the portal spawns before its crystals got HP, sees "all broken", goes dormant and starts the 180 s timer. Spawner OFF, crystals look whole.
  2. Hitting one crystal fires `Broken` (bug above), `MaintainState` sees one unbroken crystal and turns the spawner ON early. Seen in the run: (138,61) and (96,-20).
  3. The timer started at load keeps running, so at load+180 s every crystal of every hall portal is restored, even ones just broken.
- AltTester note: `m_CoroDormant` is a Coroutine and reads as null/none even when running; do not trust it. Use spawner flag + time since hall load.

### ServerWaveSpawner
- Flags: `m_IsStarted` (after network spawn), `m_IsSpawnerEnabled`.
- Spawns only while enabled **and** a hero is within `m_ProximityDistance` 30 m **with clear line of sight** (raycast against `m_BlockingMask`), checked every 2 s.
- Waves: `m_NumberOfWaves` 2 × `m_SpawnsPerWave` 2, 0.5 s between spawns, 5 s between waves, then 10 s `m_RestartDelay`, then again while a hero is near.
- Cap of alive spawns: min(2 + 1 per alive hero, 10). With 2 heroes alive: 4 per portal.
- `m_DetectStealthyPlayers` true: stealth does not hide a hero from portals.
- List of live spawns: `m_ActiveSpawns`.

## 4. Door and switches
- `FloorSwitch.IsSwitchedOn` (NetworkVariable bool): true while any collider stands in its trigger.
- `SwitchedDoor.IsOpen` (NetworkVariable bool): true while any of `m_SwitchesThatOpenThisDoor` is on (or `ForceOpen` in dev builds). The blocking physics + navmesh obstacle `m_PhysicsObject` is active while closed.
- So the door closes as soon as nobody stands on a switch.

## 5. Items
- Pots: `PickUpState` (always a valid target, no state). Carried pot = hero's `HeldNetworkObject`. Fainting drops it.
- `TossedItem` (boss/imp thrown bomb): detonates `m_DetonateAfterSeconds` 5 s after spawn, radius `m_HitRadius` 5 m, damage `m_DamagePoints`, knockback; despawns at 6 s. Flags `m_Detonated`, timers `m_DetonateTimer`.

## 6. Actions that change state
- `StunnedAction`: character does nothing, damage taken × Config.Amount. Boss gets stunned when its Trample hits a Tank's charged shield.
- `TrampleAction` (boss charge): Charging movement; `m_WasStunned`.
- `StealthModeAction`: sets `IsStealthy` after exec time; ends on attack/damage.
- `ChargedShieldAction`: reduces `PercentDamageReceived`; stuns tramplers.
- `ReviveAction`: works only on a Fainted target.
- Active actions live in `ServerCharacter.ActionPlayer` (queue); `MovementStatus` and life state are the easy flags to read.

## 7. Game result
- `ServerBossRoomState`: boss Dead → Win after 7 s; all heroes not Alive → Loss after 2.5 s. Result in `PersistentGameState.WinState` (Invalid, Win, Loss), then PostGame scene.

## 8. What to read in bots (host driver)
| Question | Read |
|---|---|
| Is a hero down? | NetworkLifeState LifeState / HP |
| Is a portal spawning? | ServerWaveSpawner.m_IsSpawnerEnabled + hero within 30 m and visible |
| Is a crystal broken? | Breakable.IsBroken |
| Is the door open? | SwitchedDoor.IsOpen |
| Is an enemy fighting us? | AIBrain m_CurrentState = ATTACK |
| Did we win? | boss LifeState Dead, then scene PostGame |

## Follow-ups
- Column selection ring offset (owner): columns are Breakable "BreakablePillar" with HP 1; check the target ring prefab vs collider centre.
- Verify the Breakable `Broken` event bug against upstream Boss Room before filing separately.
