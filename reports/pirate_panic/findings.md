# Pirate Panic: main findings (verified 16 and 17 December 2026)

Two-player card battle demo by Heroic Labs (`unity-sampleproject`, commit a23fd2a) with a Nakama server.

**Setup:** project upgraded from Unity 2020.3 to 6000.3.28f1; Nakama 3.42.0 on PostgreSQL 16 (local, not CockroachDB); two game copies on one Windows 11 PC, driven by AltTester 2.4.1. Game and server code were not changed apart from test hooks (mute, auto-battle) and AltTester instrumentation. The original Unity 2020.3 build was not tested.

## Findings, most harmful first

### 1. The guest plays with the host's cards
- **Seen:** at battle start the host holds 3 of 3 cards from their own deck; the guest holds 0 of 3 from their own deck and 3 of 3 from the host's (2 battles of 2 today; 12 of 12 in the night run).
- **Cause in code:** the host deals both hands, and both `_localHand` and `_opponentHand` load the collection through the same local session (`Scene02BattleController.cs:145-146`, `Hand.Init`).

### 2. A played card stays in the hand
- **Seen:** the server message carries a different `NewCard`, the slot still shows the played card (today: 3 plays where the two differed, 3 of 3; night run: 22 of 22).
- **Cause in code:** `Scene02BattleController.cs:356` draws `message.Card` instead of `message.NewCard`.

### 3. After a connection break, matchmaking stops working until restart
- **Seen:** with an expired session token no battle starts, 627 lines of `401 Unauthorized`; with a fresh token the battle starts (1 run each on 16 and 17 December, 2 of 2 each in the night run).
- **Cause in code:** the session is refreshed only when the menu starts; `socket.Closed` reconnects with the same session (`Scene01MainMenuController.cs:118-145`).

### 4. Rewards do not match the screen, and the loser gets more
- **Seen:** both players are shown `+110`. The winner's wallet grows by 6, the loser's by 11 or 12 (2 battles of 2).
- **Cause in code:** the screen shows the `gems` value of the response (180 or 110), while the wallet receives `score` (`ServerModules/src/match.ts`, `rpcHandleMatchEnd`).
- The winner being shown 110 means the server did not treat the request as a winner's. A likely reason is that `placement` is sent as a name and compared with a number; the request body was not captured, so this is **not verified**.

### 5. The name and avatar window cannot be used or closed
- **Seen:** pointer clicks on the avatar, `Done` and `Close` do nothing; another object (`Panel` or `Background`) is on top of each button. Only a restart helps.
- **Likely cause:** invisible panels (alpha 0) that still block raycasts (night run). Because this is a UI layout issue, it could come from the Unity upgrade; **not checked** on the original version.

### 6. The promised 1000 reward for the first friend is not paid
- **Seen (night run, 2 of 2):** the window says `Received reward: 1000`, the wallet does not change. Not repeated today: the reward is one-time and both test accounts have used it.
- **Cause in code:** `afterAddFriendsFn` in `ServerModules/src/quests.ts` sends the notification but never updates the wallet.

### 7. A damaged saved login locks the player out of the game
- **Seen (17 December, 1 run):** when the saved login token in the settings (`nakama.authToken`) is damaged, the game stays on "Connecting to server" forever and the console shows `IndexOutOfRangeException`. A restart does not help, because the same value is read again; only clearing the settings does. An expired token, an expired token with a damaged refresh token, and a missing token all recover correctly (the game logs in again).
- **Cause in code:** `Session.Restore` is called without error handling (`Scene01MainMenuController.cs:115`).
- **Rare in practice** (a damaged settings file); it is listed last for that reason.

## Found in the night run, not re-checked
Clan chat has no send button; private messages show up in clan chat; messages sent while the chat is closed are not shown; card upgrade in the deck fails; an upgraded Fireball hits like a basic one; a player can be left on an empty board if the opponent drops during matchmaking.

## How it was checked
AltTester Python scripts read game objects in both copies (finding 7: one copy, saved settings changed through AltTester and the game restarted); wallet values come from the database, server messages from the Nakama log. Clicks in finding 5 are simulated pointer events, not the operating system mouse.
