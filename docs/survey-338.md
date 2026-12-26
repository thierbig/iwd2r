# Survey: issue #338 area twenty-two — world objects and sound (154 rows)

2026-12-19 · `bartschneider` lane (Linux/macOS survey worker) · issue #338

Area twenty-two is the world objects and the sound layer: `CGameContainer`, `CGameDoor`,
`CGameTrigger`, `CGameTiledObject`, `CGameStatic`, `CGameSpawning`, `CGameText`, `CWeather`,
`CSound`, `CSoundMixer`, `CSoundChannel`, `CSoundProperties` (plus the weather particle
classes `CRainStorm`, `CSnowStorm`, `CSnowFlake`, `CRainDrop` carried by the same rows).
The GLM emulator lane stays off these classes; this survey is the only classification of
the 154 rows. The known blockers are retired for casing: `CGameTiledObject` is packed to
the exe layout (`e4afc9a87`), `CGameContainer`'s tail pins landed in `b3ac8a563`, and sound
is headless (`IWD2R_AUDIO=null`) so sound rows are cased (oracle/emu) rather than replayed.

## What was surveyed

**154 rows** on `main` (`2f673190b`), exactly the issue's table: 27 `CGameContainer`,
9 `CGameDoor`, 10 `CGameTrigger`, 4 `CGameTiledObject`, 8 `CGameStatic`, 4 `CGameSpawning`,
4 `CGameText`, 14 `CWeather`, 4 `CRainStorm`, 3 `CSnowStorm`, 2 `CSnowFlake`, 2 `CRainDrop`,
23 `CSound`, 4 `CSoundChannel`, 31 `CSoundMixer`, 5 `CSoundProperties`. Evidence today:
**17 read-only**, **1 state-mutating** (`0x47D850`) and **1 trace** (`0x4CCAB0`, listed read-only
in the issue table; its emu case landed since); `0x4CFF70` also has an existing emu case
(`c4cff70`). **135 rows have none yet** — every one gets a case plan below; none is left
unclassified.
The issue's row table is the reconciliation (154 names, 55,986 exe bytes); no duplicate or
out-of-scope address.

Each row was decided from its evidence file where present, the decompile/listing behind the
existing evidence and the ported body in `src/`, the in-tree Catch2 tests, the oracle runner
fixture contract (`oracle/cases`: zeroed original/ours blocks from `operator new`, planted
`g_pChitin`/`g_pBaldurChitin` singletons, `EntryPatch` callee stubs, fake vtables, seeded
VC6 rand, `InitializeOriginalCriticalSection`), the differential-emulation contract
(`tools/emu/cases`: declarative `CASE` + `build` + `SETS`, callee stubs by map/layout), the
replay dump (`oracle/replay/schema.json`) and the scenario set.

**Verdict vocabulary.**

- **CASEABLE (oracle)** — a fixture can hand-build the input in the Windows oracle runner:
  zeroed raw `this` storage, planted engine singletons (fake `CBaldurChitin`/`CInfGame`/
  `CGameArea`/`CInfinity`/`CSoundMixer` blocks), fake COM objects with side-specific
  vtables for the sound calls, seeded rand, and callees entry-patched to recording/return
  stubs where the body owns the logic under test. The case file name is the batch.
- **CASEABLE (emu)** — the differential emulator (`tools/emu/cases/c<addr>.py`) drives the
  single body directly: field accessors/setters, pure predicates/bit math, empty dtors,
  new+memcpy marshal bodies and the two lock guards (with IAT critical-section stubs).
- **REPLAY** — the row is already exercised on both sides by an existing recorded scenario
  and its effect lands in a dumped field or the scenario's shots; the scenario is named in
  the row. Only the three prologue scenarios `containers`, `container_loot` and
  `door_effect` reach these rows today (other captures carry no container item list, door
  flags, weather or sound state).
- **NEEDS-STATE** — no honest hand fixture; with the singleton/entry-patch fixtures above
  no row in this area needs it. Every row read as "live area/party" resolved to either an
  existing REPLAY scenario or an oracle fixture with planted state and recorded callees.
- **SKIP** — already measured or pinned: existing `kind: trace`/emu case, or a read-only/
  state-mutating evidence exemption naming the in-tree Catch2 test that pins the body and
  no open WSO/fork delta. The reason names it for every row.

## Summary

| family | rows | CASEABLE (oracle) | CASEABLE (emu) | REPLAY | NEEDS-STATE | SKIP |
|---|---:|---:|---:|---:|---:|---:|
| `CGameContainer` | 27 | 11 | 4 | 4 | 0 | 8 |
| `CGameDoor` | 9 | 3 | 3 | 2 | 0 | 1 |
| `CGameTrigger` | 10 | 4 | 2 | 1 | 0 | 3 |
| `CGameTiledObject` | 4 | 3 | 1 | 0 | 0 | 0 |
| `CGameStatic` | 8 | 5 | 3 | 0 | 0 | 0 |
| `CGameSpawning` | 4 | 2 | 2 | 0 | 0 | 0 |
| `CGameText` | 4 | 3 | 1 | 0 | 0 | 0 |
| `CWeather` | 14 | 12 | 2 | 0 | 0 | 0 |
| `CRainStorm` | 4 | 1 | 2 | 0 | 0 | 1 |
| `CSnowStorm` | 3 | 0 | 2 | 0 | 0 | 1 |
| `CSnowFlake` | 2 | 2 | 0 | 0 | 0 | 0 |
| `CRainDrop` | 2 | 2 | 0 | 0 | 0 | 0 |
| `CSound` | 23 | 18 | 3 | 0 | 0 | 2 |
| `CSoundChannel` | 4 | 1 | 3 | 0 | 0 | 0 |
| `CSoundMixer` | 31 | 27 | 4 | 0 | 0 | 0 |
| `CSoundProperties` | 5 | 3 | 1 | 0 | 0 | 1 |
| **Total** | **154** | **97** | **33** | **7** | **0** | **17** |

Verdict totals: **97 CASEABLE (oracle)**, **33 CASEABLE (emu)**, **7 REPLAY**, **0**
**NEEDS-STATE**, **17 SKIP** = 154.

## Batches

One PR per batch, in this order: cheap emu getters first, then the shared/oracle misc and
constructors, particles/renders/weather, the big Container/Trigger bodies, and sound cased
oracle in eight files across four sound families (never replayed). The replay batch is evidence flips only on the
three existing captures.

| # | case file / scenario | kind | rows | addresses |
|---|---|---|---:|---|
| 1 | emu trivial accessors (`tools/emu/cases/c<addr>.py`, one module each) | EMU | 24 | 0x453140, 0x453150, 0x45B700, 0x45B930, 0x45B940, 0x45B950, 0x481750, 0x481760, 0x481770, 0x4CB700, 0x4CE180, 0x555850, 0x555890, 0x7A9AD0, 0x7AA690, 0x7AA710, 0x7AAD10, 0x7AAD30, 0x7AAD60, 0x7AB310, 0x7AC970, 0x7AC990, 0x7ACA30, 0x7C20C0 |
| 2 | emu simple dtors / marshal / uninit (`tools/emu/cases/c<addr>.py`) | EMU | 9 | 0x4C9990, 0x4CA430, 0x4CA7D0, 0x4CAD30, 0x4CC7D0, 0x5579B0, 0x557E90, 0x557F30, 0x558470 |
| 3 | existing replay flips: `scenarios/containers.txt`, `scenarios/container_loot.txt`, `scenarios/door_effect.txt` | REPLAY | 7 | `containers`: 0x47E8A0, 0x487C10, 0x48AC80; `container_loot`: 0x47E8A0, 0x4801A0, 0x4802B0, 0x480300; `door_effect`: 0x487C10, 0x48AC80, 0x4CED10 |
| 4 | `oracle/cases/world_remove_from_area.cpp` (new) | ORACLE | 7 | 0x47FE10, 0x4892B0, 0x4CA3D0, 0x4CA910, 0x4CB7A0, 0x4CC810, 0x4CFC20 |
| 5 | `oracle/cases/world_objects_misc.cpp` (new) | ORACLE | 13 | 0x45FE90, 0x47D820, 0x481780, 0x4817F0, 0x481830, 0x487460, 0x48B350, 0x4CA840, 0x4CA8D0, 0x4CB720, 0x4CC890, 0x4CD630, 0x4D0230 |
| 6 | `oracle/cases/world_object_ctors.cpp` (new) | ORACLE | 5 | 0x47C890, 0x4C9780, 0x4CA530, 0x4CB340, 0x4CC270 |
| 7 | `oracle/cases/weather_particles.cpp` (new) | ORACLE | 4 | 0x558530, 0x558590, 0x558710, 0x558730 |
| 8 | `oracle/cases/world_renders.cpp` (new) | ORACLE | 2 | 0x4CA970, 0x557D90 |
| 9 | `oracle/cases/weather.cpp` (new) | ORACLE | 12 | 0x5553B0, 0x555520, 0x555640, 0x555790, 0x5559D0, 0x555D60, 0x556190, 0x556550, 0x556EA0, 0x556FF0, 0x5570C0, 0x5575D0 |
| 10 | `oracle/cases/world_object_big.cpp` (new) | ORACLE | 5 | 0x47E040, 0x47FE70, 0x481160, 0x481350, 0x4CE1C0 |
| 11 | `oracle/cases/sound_small.cpp` (new) | ORACLE | 10 | 0x7A8BB0, 0x7A8C90, 0x7A8F60, 0x7A9A20, 0x7A9AB0, 0x7A9AE0, 0x7AA4B0, 0x7AA5E0, 0x7AA6C0, 0x7AA730 |
| 12 | `oracle/cases/sound_buffers.cpp` (new) | ORACLE | 2 | 0x7A90D0, 0x7A9260 |
| 13 | `oracle/cases/sound_play.cpp` (new) | ORACLE | 6 | 0x7A94F0, 0x7A9910, 0x7A9B10, 0x7A9DB0, 0x7AA110, 0x7AA910 |
| 14 | `oracle/cases/sound_channel.cpp` (new) | ORACLE | 1 | 0x7AACA0 |
| 15 | `oracle/cases/sound_mixer_queue.cpp` (new) | ORACLE | 9 | 0x7AB060, 0x7AB130, 0x7AB2A0, 0x7AB6B0, 0x7AB930, 0x7AB990, 0x7ABBA0, 0x7ABE30, 0x7AC150 |
| 16 | `oracle/cases/sound_mixer_lifecycle.cpp` (new) | ORACLE | 7 | 0x7AAD80, 0x7AAF50, 0x7AB1E0, 0x7AB7D0, 0x7ABA90, 0x7ABB40, 0x7AC030 |
| 17 | `oracle/cases/sound_mixer_music.cpp` (new) | ORACLE | 11 | 0x7AC230, 0x7AC320, 0x7AC480, 0x7AC4F0, 0x7AC510, 0x7AC840, 0x7AC890, 0x7AC8E0, 0x7AC9B0, 0x7ACA10, 0x7ACA20 |
| 18 | `oracle/cases/sound_properties.cpp` (new) | ORACLE | 3 | 0x7C22D0, 0x7C2310, 0x7C2370 |

Batch notes:

- **1.** Field getters/setters, range-clamped setters, one predicate, two pure bit/mask helpers and the CSoundProperties field-init ctor. Each module is the standard `CASE` table over a planted `this`; no engine singletons except the two Lock/Unlock guard arms (IAT critical-section stubs).
- **2.** Empty derived destructors, guarded array deletes, storm UnInitialize (critical-section + operator delete[] stubs), and the two new+memcpy marshal rows. Allocator stubs are the established `bump_new`/plain-delete shapes.
- **3.** No new recording. The three captures already pass their checkpoints/frame dumps/shots; each row below is observed through the named dump field or shot (see the replay-coverage table). Per scenario: `containers` -> 0x47E8A0, 0x487C10, 0x48AC80 · `container_loot` -> 0x47E8A0, 0x4801A0, 0x4802B0, 0x480300 · `door_effect` -> 0x487C10, 0x48AC80, 0x4CED10.
- **4.** One parameterized case for the shared `RemoveFromArea` shape: hook CGameObject::RemoveFromArea, CGameObjectArray::Delete(THREAD_ASYNCH) and operator delete; CGameDoor/CGameTiledObject also remove their tile-list entry; CGameText returns/loops until SUCCESS.
- **5.** Small world-object bodies: the thin `AIUpdate` wrappers and `SetDrawPoly` twins (ProcessAI / message-ctor stubs), container SetScriptRes/FindItemSlot/CountItem, trigger ToggleState search-list swaps, static DoAIUpdate/AIUpdate, text AIUpdate.
- **6.** The five remaining area-object constructors: container CRect pile, tiled object, static, spawning point and floating text. Fixtures plant g_pBaldurChitin/fake area and object array, stub the heavy member calls (CTiledObject::Initialize, CVidCell calls, CGameText::SetText) and compare every written member and call.
- **7.** The two particle constructors and the two AsynchronousUpdate bodies: planted world-timer active flag and fake chitin/game, seeded VC6 rand on both sides for the flake ctor, viewport reflection/drift/melt arithmetic.
- **8.** CGameStatic::Render and CRainStorm::Render with recording FX/BK stubs and planted visibility/infinity viewport; the other render rows are already pinned by tests/test_creature_render.cpp (SKIP).
- **9.** The twelve CWeather state bodies: fake CInfGame/CGameArea/CInfinity/CGameOptions/world timer, seeded rand, and entry-patched SetWind/SetRainSound/SetCurrentWeather/storm methods; sweeps weather level/upgrading/time/area-type/session flags.
- **10.** The big non-SKIP Container/Trigger bodies kept for last among the world objects: container DebugDump/SetCursor/RefreshRenderPile/OpenContainer and trigger DebugDump, each with recording stubs for the display/cursor/CVidCell/area-search/message calls.
- **11.** The small/medium CSound bodies: constructors, SetFireForget, GetPlayTime, GetStatus/IsSoundPlaying, SetChannel/SetCoordinates/SetPriority/SetVolume. Planted CSound::m_pSoundMixer/chitin and side-specific fake DirectSound vtables.
- **12.** Create2DBuffer and Create3DBuffer with a fake IDirectSound/IDirectSoundBuffer/IDirectSound3DBuffer and the channel array, sweeping each failure point and the positioned/non-positioned arms.
- **13.** ExclusivePlay, ExclusiveStop, both Play overloads, ResetVolume and Stop: fake mixer lists/channels/voices, fake COM buffers, and controlled stubs for UpdateSoundList/Create2D/3D/CopyData/AddSound/IsSoundWaiting/UpdateQueue.
- **14.** CSoundChannel::~CSoundChannel: populated CObList queue (0/1/3 nodes) and the remove-every-node walk.
- **15.** CSoundMixer sound-list/queue methods: AddSound, TransferBuffer, GetChannelVolume, InitializeChannels, RemoveWaiting, SetChannelVolume, both UpdateSoundList overloads and UpdateQueue. Fake voice/channel arrays and lists, CS or g_pChitin-null lock fixture.
- **16.** CSoundMixer ctor/dtor, CleanUp, ReleaseAll, SetListenPosition, SetPanRange and UpdateSoundPositions: fake COM objects for the Release walk, the 10001-entry sqrt table digest, channel/list teardown.
- **17.** The music-facing CSoundMixer methods: SetMusicPath/SetMusicSongs/SetMusicVolume, both StartSong overloads, GetSectionPlaying/GetMusicPosition, StopMusic, UpdateMusic, sub_7ACA10/GetSongPlaying. Music primitives are stubbed on both sides (or their original music addresses resolved) and arguments/returns compared.
- **18.** CSoundProperties::Uninit, SetEnvironmentPreset and SetBufferReverbMix with fake IKsPropertySet/IDirectSound3DBuffer vtables and a fake Chitin GetSoundEnvironment hook.

The 15 oracle batches + two emu batches sum to 97 + 33 = 130 caseable rows; batch 3 covers
the 7 REPLAY rows; 130 + 7 + 17 SKIP = 154. Every batch's per-row reasons below carry the
specific fixture and arm sweep.

### Replay coverage in the existing captures

| scenario | what it drives | rows it can flip | pinned by |
|---|---|---|---|
| `scenarios/containers.txt` | AR1000 load (25 containers, 6 doors, triggers); pick-lock on AR1000_Door1; west walk auto-opens Door5; click on the Goblin Axe ground pile opens the container panel | 0x47E8A0, 0x487C10, 0x48AC80 | `door_picked` (world.doors[0].locked 1 -> 0), `west3` (world.doors[2].open 0 -> 1), `container_open` (world.container -1 -> 6422626) |
| `scenarios/container_loot.txt` | AR1000 Sailor Club pile: gold taken to party gold, club to personal slot 19, club returned to ground slot 0; pile compressed after each transfer | 0x47E8A0, 0x4801A0, 0x4802B0, 0x480300 | `gold_taken` (game.party_gold 20 -> 25), `club_taken` (inventory[19] 00CLUB01), `club_returned` (inventory[19] cleared, club back in container), the four shots' item icons |
| `scenarios/door_effect.txt` | Knock SPWI207 on AR1000_Door1 unlocks+opens and posts DoorOpen/DoorStatus; clicking the opened To1001 travel region enters AR1001; Knock on AR1001 Crate 3 unlocks and opens the container panel | 0x487C10, 0x48AC80, 0x4CED10 | `door_knocked` (world.doors[0] locked 1 -> 0, open 0 -> 1), `entered1` (world.area AR1000 -> AR1001), `container_open` (world.container -1 -> 9371817) |

Rows reachable but not flipped on replay: `CGameContainer::OpenContainer` is called by
UseContainer but the prologue piles/crate have `m_trapActivated == 0` (the trap arm is the
body), the `SetFlags`/`SetTrapActivated`/`SetTrapDetected` setters triggered by
CMessageContainerStatus::Run are trivial emu rows (E1), and `RefreshRenderPile` is only
visible if the ground pile is drawn in a world shot (the container-panel shots pin
CUIControlButtonWorldContainerSlot::Render, not the pile render) so it stays oracle. The
remaining constructors, AI updates, weather and sound rows have no dumped state in the
replay schema (world.doors/container/area, party, game gold/inventory, slots).

## Rows by class

### CGameContainer (27)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x45B930 | `CGameContainer::GetNumItems` | CASEABLE (emu) | Returns `m_lstItems.GetCount()` (CList count at +0x5B8); emu fixture seeds the count 0/1/3. |
| 0x45FE90 | `CGameContainer::SetScriptRes` | CASEABLE (oracle) | `SetScriptRes`: zeroes the 8-byte `m_scriptRes` and copies at most RESREF_SIZE bytes of the CString (bounded, ignores tail). Oracle fixture calls ours with a real CString and the original with a VC6 CString for short, 8-byte and over-long strings; compares the field bytes. |
| 0x47BFA0 | `CGameContainer::CGameContainer` | SKIP | Read-only evidence exemption: tests/test_creature_render.cpp pins the type-4 pile search square and AR1000 polygon point counts; the CGameContainer layout pins landed in b3ac8a563. No delta to decide. |
| 0x47C890 | `CGameContainer::CGameContainer` | CASEABLE (oracle) | CRect ground-pile constructor: sets type 4, bounding/walk point, clears flags/trap/script fields, calls object array Add, AddToArea(LIST_BACK), sets m_bDeleteMe/fields. Oracle fixture plants `g_pBaldurChitin` game/object array with Add success/fail and a stub AddToArea; compares all written members and the delete-on-Add-failure arm. |
| 0x47D820 | `CGameContainer::AIUpdate` | CASEABLE (oracle) | `AIUpdate`: `m_bDeleteMe` dispatches RemoveFromArea; else decrements `m_drawPoly` when positive and calls `ProcessAI` (virtual slot 0x8C). Oracle fixture uses a fake vtable recording ProcessAI, sweeps deleteMe/drawPoly 0/1/5 and compares the call log and timer. |
| 0x47D850 | `CGameContainer::CompressTime` | SKIP | State-mutating evidence exemption: the whole body (timer clamp, one-day/type-4 gates, item decay, bag store aging, delete flag) is pinned in-tree by tests/test_compress_time.cpp; no capture compresses a full day over a pile. |
| 0x47E040 | `CGameContainer::DebugDump` | CASEABLE (oracle) | `DebugDump`: 12 container-type strings, 15 formatted fields and the item-list walk (identified vs plain format) through `CScreenWorld::DisplayText`. Oracle fixture plants a fake `m_pEngineWorld`, hooks DisplayText to decode/record each CString, and sweeps a representative container type with items; `bEchoToScreen=FALSE` arm writes nothing. |
| 0x47E8A0 | `CGameContainer::IsOver` | REPLAY | `IsOver`: type-4 piles need a non-NULL item, the party must lead, and the polygon test. `scenarios/containers.txt` and `scenarios/container_loot.txt` click the AR1000 ground piles and the `container_open` checkpoint pins `world.container` -1 -> 6422626 (containers) / 6488163 (container_loot), proving the hit test. Empty-pile and polygon arms stay oracle-only if needed. |
| 0x47F580 | `CGameContainer::Render` | SKIP | Read-only evidence exemption: render function pinned by tests/test_creature_render.cpp (AR1000 door/container highlights in shim surfaces); no case owed. |
| 0x47FE10 | `CGameContainer::RemoveFromArea` | CASEABLE (oracle) | Shared `RemoveFromArea` shape: base CGameObject::RemoveFromArea, object-array Delete(THREAD_ASYNCH), assert on failure, `delete this`. Oracle parameterized case over a raw this block with base RemoveFromArea and array Delete stubbed; compares calls and delete. |
| 0x47FE70 | `CGameContainer::SetCursor` | CASEABLE (oracle) | `SetCursor`: cursor selection by game state/icon, leader group count, trap/lock flags and the shared sprite skill grey-scale (Open Lock/Disable Device). Oracle fixture plants a fake CInfGame, cursor object and world/object array; hooks SetCursor/SetGreyScale/GetShare and sweeps state 0/1/2/3 and icons 12/18/20/36/40/255. |
| 0x4801A0 | `CGameContainer::CompressContainer` | REPLAY | `CompressContainer`: drops NULL nodes, calls RefreshRenderPile and the active engine UpdateContainerStatus, posts MP items message. `scenarios/container_loot.txt` compacts the Sailor Club pile after the gold/item moves; the `gold_taken`, `club_taken`, `club_returned` shots pin the shifted ground slot and `gold_taken` pins party gold 20 -> 25. The MP message arm is dead in single-player (ADR-0002). |
| 0x4802B0 | `CGameContainer::GetItem` | REPLAY | `GetItem`: slot-indexed list lookup (assert slot >= 0, NULL out of range). `scenarios/container_loot.txt` calls it through CanTakeContainerItem/InventoryInfoGround/SwapItemGround: gold becomes party gold 20 -> 25 and 00CLUB01 moves to personal slot 19; those checkpoints and the shots pin which slot resolved. |
| 0x480300 | `CGameContainer::SetItem` | REPLAY | `SetItem`: bounds assert, AR6051 heart hook, index replace/append, RefreshRenderPile, UpdateContainerStatus and MP message. `scenarios/container_loot.txt` calls it with NULL on the taken gold/club slots and with the club on return (`club_returned` inventory[19] cleared, shots show the club back in ground slot 0). |
| 0x480C00 | `CGameContainer::MarshalMessage` | SKIP | Read-only evidence exemption: tests/test_ui_misc.cpp [uimisc][container] drives MarshalMessage for a new ground pile; WSO dump-480C00 remains a formality. |
| 0x481160 | `CGameContainer::RefreshRenderPile` | CASEABLE (oracle) | `RefreshRenderPile`: for type 4 walks up to three items, `GetGroundIcon` -> `CVidCell::SetResRef`, sequence/frame 0 and counts non-empty resrefs. Oracle fixture with fake CItems (hook GetGroundIcon) and CVidCell::SetResRef recording/storing cResRef; sweeps 0/1/3/4 items and null entries. |
| 0x481350 | `CGameContainer::OpenContainer` | CASEABLE (oracle) | `OpenContainer`: trap-active arm appends CAITrigger::OPENED, posts CMessageSetTrigger, searches visible area via `sub_46DAE0` for owner, posts second trigger and (unless reset flag) clears m_trapActivated and posts CMessageContainerStatus. Oracle fixture plants fake area/visible area and hooks sub_46DAE0 + message handler; sweeps trapActive 0, armed/unarmed, reset bit. |
| 0x481750 | `CGameContainer::SetFlags` | CASEABLE (emu) | Single store to `m_dwFlags` (+0x88E); emu fixture compares the written field. |
| 0x481760 | `CGameContainer::SetTrapActivated` | CASEABLE (emu) | Single WORD store to `m_trapActivated` (+0x896); emu fixture. |
| 0x481770 | `CGameContainer::SetTrapDetected` | CASEABLE (emu) | Single WORD store to `m_trapDetected` (+0x898); emu fixture. |
| 0x481780 | `CGameContainer::SetDrawPoly` | CASEABLE (oracle) | `SetDrawPoly`: if time differs and the message guard flag is clear, posts CMessageSetDrawPoly(time,id,id); always stores m_drawPoly. Oracle fixture plants `g_pBaldurChitin` message handler/baldur message guard and hooks the message ctor; sweeps equal/unequal/guard-set. |
| 0x4817F0 | `CGameContainer::FindItemSlot` | CASEABLE (oracle) | `FindItemSlot`: linear list walk comparing CItem::GetResRef to the argument, returns slot or -1. Oracle fixture seeds a small CList of real/planted CItems (0/1/3 entries) and compares first-hit index and -1. |
| 0x481830 | `CGameContainer::CountItem` | CASEABLE (oracle) | `CountItem`: walks list, matches resref and adds `GetUsageCount(0)` for stackable items (>1) else 1. Oracle fixture seeds matching stacks/singles/other resrefs and compares the SHORT total. |
| 0x481A10 | `CGameContainer::FillPoly` | SKIP | Read-only evidence exemption: FillPoly is called only from Render and is pinned by tests/test_creature_render.cpp. |
| 0x481C50 | `CGameContainer::CountItemExcept` | SKIP | Read-only evidence exemption: tests/test_ai.cpp drives CountItemExcept directly (stack charge count vs single gem, NULL-slot break); no oracle case owed. |
| 0x481D30 | `CGameContainer::DropInventoryEXExclude` | SKIP | Read-only evidence exemption: tests/test_ai.cpp drives DropInventoryEXExclude through ExecuteAction case 278 (named item stays, others move to ground pile). |
| 0x482040 | `CGameContainer::SpellHitEffect` | SKIP | Read-only evidence exemption: only caller is the container branch of ExecuteAction case 290; tests/test_ai.cpp pins the 290/291 arm entry default, no capture reaches the body. |

### CGameDoor (9)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x453140 | `CGameDoor::GetFlags` | CASEABLE (emu) | 4-byte field load (`return m_dwFlags`). Emu fixture plants `m_dwFlags` at +0x5C4 and compares the return. |
| 0x453150 | `CGameDoor::SetFlags` | CASEABLE (emu) | Single store to `m_dwFlags` (+0x5C4). Emu fixture drives one input per distinct flag word. |
| 0x45B700 | `CGameDoor::sub_45B700` | CASEABLE (emu) | `return m_dwFlags & 1`; pure field test, emu fixture pins both bits. |
| 0x487460 | `CGameDoor::AIUpdate` | CASEABLE (oracle) | `AIUpdate`: decrements m_drawPoly when positive, calls ProcessAI, and in a hosting MP session posts CMessageDoorStatus when m_nAICounter hits 225. Oracle fixture fakes vtable ProcessAI, plants cNetwork provider/hosting fields, sweeps counter 224/225 and compares the message/counter. |
| 0x487C10 | `CGameDoor::IsOver` | REPLAY | `IsOver`: hidden (0x2000) refused, then open/closed bounding rect + party-leader + polygon test. `scenarios/containers.txt` picks AR1000_Door1 (world.doors[0].locked 1 -> 0 at door_picked) and `scenarios/door_effect.txt` targets the same door with Knock (door_knocked); both clicks resolve the door through this hit test. |
| 0x488B30 | `CGameDoor::Render` | SKIP | Read-only evidence exemption: render function pinned by tests/test_creature_render.cpp (AR1000 door/container highlights). |
| 0x4892B0 | `CGameDoor::RemoveFromArea` | CASEABLE (oracle) | Shared `RemoveFromArea` shape plus `m_pArea->m_lTiledObjects.RemoveAt(m_posAreaList)`; oracle parameterized RemoveFromArea case hooks the tiles-list removal, base RemoveFromArea and array Delete. |
| 0x48AC80 | `CGameDoor::OnDoorStatusUpdate` | REPLAY | `OnDoorStatusUpdate`: opens/closes by rectangle/search-square swaps and stores the message flags/trap fields. `scenarios/containers.txt` posts CMessageUnlock/DoorStatus for AR1000_Door1 (door_picked) and the west walk opens Door5 (west3 `world.doors[2].open` 0 -> 1); `scenarios/door_effect.txt` Knocks Door1 open (door_knocked `world.doors[0].open 0 -> 1`, locked 1 -> 0). |
| 0x48B350 | `CGameDoor::SetDrawPoly` | CASEABLE (oracle) | `SetDrawPoly`: identical guard + CMessageSetDrawPoly post + store as the container/trigger twins; same oracle fixture as 0x481780. |

### CGameTrigger (10)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x45B950 | `CGameTrigger::sub_45B950` | CASEABLE (emu) | `m_trapActivated && !(m_dwFlags & 0x100)`; four input combinations in emu. |
| 0x4CCAB0 | `CGameTrigger::CGameTrigger` | SKIP | Already measured: `kind: trace` from emu case `c4ccab0` (8/8 sets equal); layout/polygon points also covered by tests/test_creature_render.cpp. |
| 0x4CD630 | `CGameTrigger::AIUpdate` | CASEABLE (oracle) | `AIUpdate`: decrements m_drawPoly when positive and calls ProcessAI (virtual); same fixture as the container/door AIUpdate rows. |
| 0x4CE180 | `CGameTrigger::CompressTime` | CASEABLE (emu) | Trigger `CompressTime`: for type 0 clamps/subtracts `m_drawPoly` with an unsigned compare, returns TRUE; otherwise only returns TRUE. Pure field math, emu fixture. |
| 0x4CE1C0 | `CGameTrigger::DebugDump` | CASEABLE (oracle) | `DebugDump`: trigger-type-specific header lines plus geometry/trap/script fields and the STR_RES sound member, all formatted through CScreenWorld::DisplayText. Oracle fixture plants a fake world and hooks DisplayText, sweeps type 0/1/2/3 and bEchoToScreen false. |
| 0x4CED10 | `CGameTrigger::OnActionButton` | REPLAY | `OnActionButton`: click on region scripts the leader, queues travel/info/disarm/ground actions. `scenarios/door_effect.txt` clicks the AR1000 To1001 travel region after the door opens and the `entered1` checkpoint pins `world.area` AR1000 -> AR1001; tests/test_ui_misc.cpp pins the other arms. |
| 0x4CFA60 | `CGameTrigger::Render` | SKIP | Read-only evidence exemption: CGameTrigger::Render pinned by tests/test_creature_render.cpp (AR1000 trap/region highlights). |
| 0x4CFC20 | `CGameTrigger::RemoveFromArea` | CASEABLE (oracle) | Shared `RemoveFromArea` shape; oracle parameterized case with base RemoveFromArea + array Delete stubs. |
| 0x4CFF70 | `CGameTrigger::Marshal` | SKIP | Already decided: emu case `tools/emu/cases/c4cff70.py` exists (3 EQUAL, 3 DIFF only on the sanctioned MarshalPtr pointer-vs-handle representation, ruling M1-6) and WSO dump-4CFF70 (b009) decided ours; not evidence-eligible for a trace. |
| 0x4D0230 | `CGameTrigger::SetDrawPoly` | CASEABLE (oracle) | `SetDrawPoly`: same guard/post/store body as container/door twins; same oracle fixture. |

### CGameTiledObject (4)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x4CC270 | `CGameTiledObject::CGameTiledObject` | CASEABLE (oracle) | Tiled-object ctor: copies id/flags/script, AddTail to area tiled list, CTiledObject::Initialize with pArea->m_pResWED and initial state from flag bit 0, copies primary/secondary search squares, AddDoor search calls, object-array Add, AddToArea and named-creature AddKey. Oracle fixture stubs CTiledObject::Initialize/AddToArea/AddKey and plants fake area/game; sweep flag 0/1 and null/2-point search sets. Layout is pinned by the pack(2) static_asserts from e4afc9a87. |
| 0x4CC7D0 | `CGameTiledObject::~CGameTiledObject` | CASEABLE (emu) | `~CGameTiledObject`: two guarded pointer deletes (`m_pPrimarySearch`/`m_pSecondarySearch`); emu stubs operator delete and compares pointers. |
| 0x4CC810 | `CGameTiledObject::RemoveFromArea` | CASEABLE (oracle) | Shared `RemoveFromArea` shape plus `m_pArea->m_lTiledObjects.RemoveAt(m_tiledObject.m_posAreaList)`, then base RemoveFromArea and array Delete; oracle parameterized case. |
| 0x4CC890 | `CGameTiledObject::ToggleState` | CASEABLE (oracle) | `ToggleState`: flips flag bit 0, sets CTiledObject AI state primary/secondary, calls search RemoveDoor on the outgoing set and AddDoor on the incoming set. Oracle fixture plants primary/secondary CPoint arrays and stubs CSearchBitmap::RemoveDoor/AddDoor; sweeps flag 0/1 and null search pointers. |

### CGameStatic (8)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x45B940 | `CGameStatic::GetVidCell` | CASEABLE (emu) | Returns `this + 0xBA` (`&m_vidCell`); emu return-only case. |
| 0x4CA530 | `CGameStatic::CGameStatic` | CASEABLE (oracle) | Static-object ctor: copies header, adds height to posY, sets vidCell resref/sequence/frame via CVidCell methods, object-array Add, named-creature AddKey and AddToArea(LIST_FRONT). Oracle fixture stubs the CVidCell methods (returning chosen sequence lengths 0/1/3), array Add, AddKey and AddToArea; sweeps sequence length 0/2/7 and Add failure. |
| 0x4CA7D0 | `CGameStatic::~CGameStatic` | CASEABLE (emu) | `~CGameStatic`: empty derived dtor (base dtor only); emu compares the no-op frame with the base dtor stubbed. |
| 0x4CA840 | `CGameStatic::DoAIUpdate` | CASEABLE (oracle) | `DoAIUpdate`: active/counter mask gate then reads world timer hour and tests `timeOfDayVisible` bit; oracle fixture plants fake chitin/game/world timer hour and sweeps active 0/1 and matching/nonmatching masks and hours. |
| 0x4CA8D0 | `CGameStatic::AIUpdate` | CASEABLE (oracle) | `AIUpdate`: time-stop gate (`m_nTimeStop == 0 \|\| caster == m_id`) and flags bit 8 then `m_vidCell.FrameAdvance()`. Oracle fixture plants fake game time-stop fields and hooks FrameAdvance; sweeps arms. |
| 0x4CA910 | `CGameStatic::RemoveFromArea` | CASEABLE (oracle) | Shared `RemoveFromArea` shape; oracle parameterized case. |
| 0x4CA970 | `CGameStatic::Render` | CASEABLE (oracle) | `Render`: flags-gated visibility/tint/FX pipeline through CInfinity and CVidCell getters. Oracle fixture plants fake area/visibility/infinity and patches the CInfinity FX* and CVidCell getter entry points to recording stubs on both sides; sweeps flags/time-of-day/explored/clip arms and compares the FX call log and flags. |
| 0x4CAD30 | `CGameStatic::Marshal` | CASEABLE (emu) | `CGameStatic::Marshal`: news `CAreaFileStaticObject`, memcpys `m_header`, subtracts the height from posY; emu with bump-new stub compares the record. |

### CGameSpawning (4)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x4C9780 | `CGameSpawning::CGameSpawning` | CASEABLE (oracle) | Spawning-point ctor: copies the spawn record to +0x6E, adds named-creature key, defaults probability day/night 0 -> 100, zeroes field_136, copies default terrain tables, object-array Add and AddToArea(LIST_BACK). Oracle fixture stubs hash/AddToArea and sweeps zero/nonzero probabilities and Add failure. |
| 0x4C9990 | `CGameSpawning::~CGameSpawning` | CASEABLE (emu) | `~CGameSpawning`: empty derived dtor; emu frame with base dtor stubbed. |
| 0x4CA3D0 | `CGameSpawning::RemoveFromArea` | CASEABLE (oracle) | Shared `RemoveFromArea` shape; oracle parameterized case. |
| 0x4CA430 | `CGameSpawning::Marshal` | CASEABLE (emu) | `CGameSpawning::Marshal`: news `CAreaFileRandomMonsterSpawningPoint` and memcpys `m_spawningObject`; emu with bump-new stub. |

### CGameText (4)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x4CB340 | `CGameText::CGameText` | CASEABLE (oracle) | Floating-text ctor: zeroes duration/fade/maxLines/objectType/lines, sets textFont resref INFOFONT (CResRef/CDimm), vidCell sequence/frame 0, object-array Add, AddToArea(LIST_FLIGHT), then SetText. Oracle fixture plants fake chitin/game/array, patches CGameText::SetText and the CVidCell calls to recording stubs and compares defaults + call log; Add-failure delete arm swept. |
| 0x4CB700 | `CGameText::DoAIUpdate` | CASEABLE (emu) | `(counter & m_AISpeed) == (m_AISpeed & m_id)`; pure mask predicate, emu sweep. |
| 0x4CB720 | `CGameText::AIUpdate` | CASEABLE (oracle) | `AIUpdate`: duration 0 -> RemoveFromArea; positive decrements; when vidCell has no resource and duration < beginFade computes the 144*duration/fade+100 grey scale and calls textFont.SetColor; calls vidCell.FrameAdvance. Oracle fixture stubs RemoveFromArea/SetColor/FrameAdvance and sweeps duration 0/1/fade edge. |
| 0x4CB7A0 | `CGameText::RemoveFromArea` | CASEABLE (oracle) | `RemoveFromArea`: shared base/array Delete/delete shape, but loops Delete until SUCCESS; oracle parameterized case adds a first-DENIED-then-SUCCESS array stub. |

### CWeather (14)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x5553B0 | `CWeather::CWeather` | CASEABLE (oracle) | CWeather ctor: initializes scalar weather fields and default overcast color; implicit storm/sound member ctors. Oracle fixture calls it on zeroed storage with `g_pChitin` planted and byte-compares the fields (incl. enum RGB default). |
| 0x555520 | `CWeather::~CWeather` | CASEABLE (oracle) | CWeather dtor: SetWind(0,0,FALSE) + SetRainSound(0, WEATHER_TRANSITION_TIME); with empty resrefs and mixer uninitialized these hit the CSound guards/no resource. Oracle fixture plants `CSound::m_pSoundMixer` at a zeroed mixer and compares both calls/state writes. |
| 0x555640 | `CWeather::CancelCurrentWeather` | CASEABLE (oracle) | `CancelCurrentWeather`: switch weather 1/2 uninitializes storm, clears weather/color, calls SetWind/SetRainSound with transition, resets levels, optional pArea rand next-check time + areaType&4 infinity SetCurrentWeather + MP broadcast. Oracle fixture plants fake area/infinity and hooks SetWind/SetRainSound/SetCurrentWeather; sweeps weather 0/1/2, pArea null/nonnull, session flags. |
| 0x555790 | `CWeather::CheckWeather` | CASEABLE (oracle) | `CheckWeather`: reads options weather-enabled, visible area, world timer; at hour boundary and past next-check applies rain/snow probability rolls and calls SetCurrentWeather. Oracle fixture plants fake game/options/timer/area header, seeds rand, hooks SetCurrentWeather; sweeps disabled/null area/time gates/probabilities. |
| 0x555850 | `CWeather::Unmarshal` | CASEABLE (emu) | `CWeather::Unmarshal`: unpacks the flags WORD into lightning/weather/level/upgrading bits; emu sweep over all bit combinations. |
| 0x555890 | `CWeather::Marshal` | CASEABLE (emu) | `CWeather::Marshal`: packs the four fields into a WORD; emu sweep. |
| 0x5559D0 | `CWeather::CompressTime` | CASEABLE (oracle) | `CompressTime`: weather level transitions 0/4/8/12 drive densities, duration rolls (`rand`), overcast RGB, SetWind/SetRainSound, area infinity SetCurrentWeather and cancel-on-expired. Oracle fixture plants fake game/area master/options/infinity with hooks + seeded rand; sweeps weather/level/upgrading/time arms and compares all state writes/call log. |
| 0x555D60 | `CWeather::ResetWeather` | CASEABLE (oracle) | `ResetWeather`: re-initialization branch duplicates the level/density/color table and on weather 1/2 lazily calls GenerateDrops/GenerateFlakes from infinity view position, plus wind/rain sound. Oracle fixture hooks infinity view/SetCurrentWeather and storm generate methods, seeds rand; sweeps reInit true/false, weather 1/2, area type/enabled gates. |
| 0x556190 | `CWeather::SetCurrentWeather` | CASEABLE (oracle) | `SetCurrentWeather(pArea, WORD flags)`: non-host guard, CancelCurrentWeather, optional Unmarshal+ResetWeather when weather enabled. Oracle fixture stubs Cancel/Unmarshal/Reset (or runs real with planted chitin) and sweeps session host flags and enabled. |
| 0x556550 | `CWeather::SetRainSound` | CASEABLE (oracle) | `SetRainSound`: zero rain stops sound and clears resref; levels 4/8/12 on outdoor area start/reuse the rain CSound and set volume from VOLUME_* * percentage / transition. Oracle fixture plants fake visible area/areaType and either zeroed CSound mixer/buffer stubs; sweeps 0/4/8/12 and playing/not-playing. |
| 0x556EA0 | `CWeather::OnAreaChange` | CASEABLE (oracle) | `OnAreaChange`: weather-1 logic forces rain/wind off or restarts missing sound/wind by level. Oracle fixture plants fake visible area/infinity and CSound states, hooks SetRainSound/SetWind; sweeps forceOff/areaType and weather/level combinations. |
| 0x556FF0 | `CWeather::Update` | CASEABLE (oracle) | `Update`: switch weather 1/2 calls UpdateRain/UpdateSnow and storm AsynchronousUpdate when level != 0, disabled cancels; default CheckWeather. Oracle fixture stubs the delegated methods and sweeps weather 0/1/2 with enabled/disabled and storm initialized flags. |
| 0x5570C0 | `CWeather::UpdateRain` | CASEABLE (oracle) | `UpdateRain`: level machine 0/4/8/12 over game time: color/duration/density updates, SetWind/SetRainSound, hourly probability reroll in level 12, cancel when expired, infinity SetCurrentWeather. Oracle fixture plants fake game/area master/infinity with hooks + seeded rand; sweeps each level/upgrading and boundary/expired times. |
| 0x5575D0 | `CWeather::UpdateSnow` | CASEABLE (oracle) | `UpdateSnow`: the snow twin of UpdateRain (same level machine, snow densities, no wind/rain sound). Same oracle fixture/hooks and arm sweep. |

### CRainStorm (4)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x5579B0 | `CRainStorm::~CRainStorm` | CASEABLE (emu) | `~CRainStorm`: guarded `delete[] m_pRainDrops`; emu stubs operator delete[] and compares the pointer check. |
| 0x557C30 | `CRainStorm::GenerateDrops` | SKIP | Read-only evidence exemption: roll order pinned by tests/test_ui_misc.cpp "weather: a new rain drop rolls its height before its width"; no delta to decide. |
| 0x557D90 | `CRainStorm::Render` | CASEABLE (oracle) | `CRainStorm::Render`: computes snow? rain color/visibility, locks critical section, BKLock/BKRender per drop with CParticle::CONNECT when drops exist. Oracle fixture initializes the section, plants fake visible area/infinity viewport and patches CVidInf::BKLock/BKRender/BKUnlock to recording stubs; sweeps null drops/density 0/3 and lock failure. |
| 0x557E90 | `CRainStorm::UnInitialize` | CASEABLE (emu) | `CRainStorm::UnInitialize`: Lock critical section, guarded delete[] drops, NULL, density 0; emu stubs section calls and operator delete[]. |

### CSnowStorm (3)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x557F30 | `CSnowStorm::~CSnowStorm` | CASEABLE (emu) | `~CSnowStorm`: guarded `delete[] m_pSnowFlakes`; emu twin of 0x5579B0. |
| 0x558310 | `CSnowStorm::Render` | SKIP | Read-only evidence exemption: snow-render colour math pinned by tests/test_creature_render.cpp "weather: snow flakes are drawn in the scaled snow colour". |
| 0x558470 | `CSnowStorm::UnInitialize` | CASEABLE (emu) | `CSnowStorm::UnInitialize`: same body as rain UnInitialize over `m_pSnowFlakes`; emu twin of 0x557E90. |

### CSnowFlake (2)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x558530 | `CSnowFlake::CSnowFlake` | CASEABLE (oracle) | `CSnowFlake::CSnowFlake`: rolls sign for drift velocity, stores it in vel.x, sets type/gravity/counter/melt time/drift width with a second rand. Oracle fixture seeds VC6 rand identically on both sides and sweeps many seeds, comparing every CParticle/flake field and the next rand draw. |
| 0x558590 | `CSnowFlake::AsynchronousUpdate` | CASEABLE (oracle) | `CSnowFlake::AsynchronousUpdate`: viewport-wrap reflection math, world timer active gate, CParticle::AsynchronousUpdate AIRBORN/DEAD arms, drift counter flip and melt countdown reset. Oracle fixture plants fake chitin/game/worldtimer active flag and sweeps positions/velocities/melt values; compares returned state byte and fields. |

### CRainDrop (2)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x558710 | `CRainDrop::CRainDrop` | CASEABLE (oracle) | `CRainDrop::CRainDrop`: zeroes velocity, sets tail length 1 (base CParticle ctor fields); oracle fixture runs it over zeroed storage and compares all fields. |
| 0x558730 | `CRainDrop::AsynchronousUpdate` | CASEABLE (oracle) | `CRainDrop::AsynchronousUpdate`: same viewport reflection plus wind acceleration clamp to VELOCITY_LIGHT_WIND and CParticle::AsynchronousUpdate when world timer active else AIRBORN. Oracle fixture plants fake worldtimer and sweeps positions/velocities; compares state. |

### CSound (23)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x7A8BB0 | `CSound::CSound` | CASEABLE (oracle) | CSound default ctor: stores `&g_pChitin->cSoundMixer` in the static and clears/defaults every field (volume 100, priority INT_MAX, range 768, pointers null). Oracle fixture plants `g_pChitin` at a fake chitin block, calls ctor on zeroed storage, compares all CSound fields + static by name. |
| 0x7A8C90 | `CSound::CSound` | CASEABLE (oracle) | CSound resource ctor: SetResRef (CResHelper -> CDimm GetResObject), static mixer store, channel/looping/priority/range clamp (`>0 ? n : 1`) and field defaults. Oracle fixture uses the area_ambient CDimm key-table recipe for the resref (missing/valid) and compares fields for range -1/0/1/768. |
| 0x7A8E20 | `CSound::~CSound` | SKIP | Read-only evidence exemption: needs a live mixer/buffer; uninitialized-mixer arm runs inside emu case c503e60 and the other arms are pinned by tests/test_sound.cpp (looping-list removal, waiting list untouched, buffer Release). |
| 0x7A8F60 | `CSound::SetFireForget` | CASEABLE (oracle) | `SetFireForget`: mixer-initialized gate; with looping refuses TRUE; with non-looping TRUE refuses when channel type == 1; always stores m_bFireForget and returns FALSE. Oracle fixture plants zeroed mixer/channels and patches GetChannelType or runs real, sweeps mixer init/looping/channel type/bNew values. |
| 0x7A9020 | `CSound::CopyData` | SKIP | Read-only evidence exemption: comment-only change (#190 N3-D, TODO rewrite; no behavior delta) with the `nBytesRead != 1190` asymmetry documented in the evidence. |
| 0x7A90D0 | `CSound::Create2DBuffer` | CASEABLE (oracle) | `Create2DBuffer`: builds DSBUFFERDESC from pRes->GetWaveSize, calls DirectSound CreateSoundBuffer, channel-volume computation (`positioned ? rangeVolume*channel*n/100/100 : channel*n/100`), SetVolume/SetPan/SetFrequency failure destroys. Oracle fixture uses side-specific fake IDirectSound/IDirectSoundBuffer vtables (shim layout lacks GetFormat/GetPan/GetFrequency) and a channel array; sweeps success/fail at each call and positioned/non-positioned. |
| 0x7A9260 | `CSound::Create3DBuffer` | CASEABLE (oracle) | `Create3DBuffer`: 3D buffer desc, fallback to Create2DBuffer on creation failure, positioned/non-positioned QueryInterface to IDirectSound3DBuffer, volume/frequency/SetMinDistance/SetPosition/SetMode arms, destroy/fallback, and SetBufferReverbMix tail. Same oracle fake-COM fixture as 0x7A90D0, sweeping QI success/fail and each failure point. |
| 0x7A94F0 | `CSound::ExclusivePlay` | CASEABLE (oracle) | `ExclusivePlay`: mixer-init/resref/BLANK gates, channel volume gate, voice-membership scan under Lock, SetVolume/volume recompute, UpdateSoundList reservation, buffer create 2D/3D branch, CopyData, AddSound, SetCurrentPosition, pitch variance rand branch, looping/non-looping Play, RemoveWaiting. Oracle fixture patches the heavy callees (UpdateSoundList, Create2D/3D, CopyData, AddSound, IsSoundWaiting) to controlled recording stubs, plants lists/channels/fake COM buffer, and sweeps the gates/failure returns; compares return + call log. |
| 0x7A9910 | `CSound::ExclusiveStop` | CASEABLE (oracle) | `ExclusiveStop`: RemoveWaiting when sound is waiting, then null-buffer FALSE arm or buffer->Stop + UpdateSoundList return check. Oracle fixture plants palette of waiting list membership, fake COM buffer/vtable, hooks UpdateSoundList; compares return/call log. |
| 0x7A9A20 | `CSound::GetPlayTime` | CASEABLE (oracle) | `GetPlayTime`: Request() on pRes, wave-format pointer null check, size >= 4294967 threshold picks `1000*(size/avg)` else `1000*size/avg`, then Release. Oracle fixture plants CResWave fields and patches CRes::Request/Release to controlled returns; sweeps size threshold/avg bytes/null format. |
| 0x7A9AB0 | `CSound::GetStatus` | CASEABLE (oracle) | `GetStatus`: NULL buffer returns 0; else calls buffer->GetStatus and returns the status DWORD. Oracle fake COM buffer vtable returns chosen status; compares return and call. |
| 0x7A9AD0 | `CSound::GetVolume` | CASEABLE (emu) | `return m_nVolume`; 4-byte field load, emu fixture. |
| 0x7A9AE0 | `CSound::IsSoundPlaying` | CASEABLE (oracle) | `IsSoundPlaying`: NULL buffer FALSE; else GetStatus and tests DSBSTATUS_PLAYING bit 0. Oracle fake COM buffer vtable returns status 0/1/other; compares BOOL. |
| 0x7A9B10 | `CSound::Play` | CASEABLE (oracle) | `Play(BOOL)`: field_C0/mixer/area gates, Lock, looping-list add (scan for existing), channel type 1 queue append + UpdateQueue, type 2 voice-playing scan, type 3 voice removal, then ExclusivePlay. Oracle fixture plants lists/channels/fake voices and hooks ExclusivePlay/UpdateQueue; sweeps mixer flags, channel types and bReplay. |
| 0x7A9DB0 | `CSound::Play` | CASEABLE (oracle) | `Play(x,y,z,replay)`: stores coordinates, mixer-init guard (returns FALSE when initialized; the inverted-looking guard is the exe shape to pin), area gate, looping-list add, listener coordinate/range clamp and distance/pan/range-volume math, buffer SetPan, channel queue/voice arms and ExclusivePlay. Same oracle fixture as 0x7A9B10 plus coordinate/range sweep. |
| 0x7AA110 | `CSound::ResetVolume` | CASEABLE (oracle) | `ResetVolume`: mixer-init gate, pSoundBuffer NULL+looping Play arm, volume/channel-volume stop arm, non-positioned/aligned SetVolume arm, positioned area listener/null/range arms with distance math (`m_tSqrtTable`), pan set, waiting list and UpdateSoundList. Oracle fixture plants fake mixer/channel/buffer COM and hooks waiting/UpdateSoundList/Play; sweeps each branch. |
| 0x7AA4B0 | `CSound::SetChannel` | CASEABLE (oracle) | `SetChannel`: mixer-init gate, area store, channel range clamp to GetNumberSoundChannels()-1, fire-forget channel-type-1 fallback (priority >>= 1, FALSE), else stores channel and priority 25*(channels-channel-1). Oracle fixture uses a fake Chitin vtable slot 0xB8 returning channel count and zeroed mixer/channels; sweeps bounds/fireForget/#channels. |
| 0x7AA5E0 | `CSound::SetCoordinates` | CASEABLE (oracle) | `SetCoordinates`: stores x/y/z; positioned+3D-positioning calls IsSoundPlaying then QueryInterface/SetPosition/Release on a fake 3D buffer; else mixer-initialized calls UpdateSoundPositions. Oracle fake COM + hook UpdateSoundPositions; sweeps positioning flags and QI failure. |
| 0x7AA690 | `CSound::SetLoopingFlag` | CASEABLE (emu) | `SetLoopingFlag`: rejects values other than 0/1 and fire-forget sounds, else stores `m_nLooping`; emu fixture. |
| 0x7AA6C0 | `CSound::SetPriority` | CASEABLE (oracle) | `SetPriority`: clamp >99 to 99 then `n + 100*(channels - channel - 1)` via fake Chitin vtable slot 0xB8. Oracle fixture sweeps 0/99/100/255 and channel values. |
| 0x7AA710 | `CSound::SetRange` | CASEABLE (emu) | `SetRange`: `n > 0 ? n : 1`; emu input sweep 0/1/negative/positive. |
| 0x7AA730 | `CSound::SetVolume` | CASEABLE (oracle) | `SetVolume`: mixer-init gate, GetChannelVolumeFast via channels array, store volume; with buffer sets buffer volume (positioned rangeVolume branch or direct) or stops on volume/channel 0; without buffer and looping+audible calls Play. Oracle fixture plants channel array/fake COM buffer and hooks Play/ExclusiveStop; sweeps volume 0/nonzero, channel volume, positioned and buffer null. |
| 0x7AA910 | `CSound::Stop` | CASEABLE (oracle) | `Stop`: mixer initialized removes looping membership then ExclusiveStop; else removes looping membership if looping and returns FALSE. Oracle fixture plants looping list membership and hooks RemoveFromLoopingList/ExclusiveStop; sweeps init/looping. |

### CSoundChannel (4)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x7AACA0 | `CSoundChannel::~CSoundChannel` | CASEABLE (oracle) | `~CSoundChannel`: walks m_lQueue, removes every node (`GetHeadPosition/GetNext/RemoveAt`). Oracle fixture plants a populated CObList queue with 0/1/3 nodes and compares list state/call order after the dtor. |
| 0x7AAD10 | `CSoundChannel::SetType` | CASEABLE (emu) | `CSoundChannel::SetType`: accepts only channel types 0..3 (stores the field) else leaves unchanged; emu input sweep. |
| 0x7AAD30 | `CSoundChannel::SetVolume` | CASEABLE (emu) | `CSoundChannel::SetVolume`: range-checks 0..100 and stores `m_nVolumeInit * n / 100`; emu sweep including truncation. |
| 0x7AAD60 | `CSoundChannel::SetVolumeInit` | CASEABLE (emu) | `CSoundChannel::SetVolumeInit`: range-checks 0..100, stores the field; emu sweep. |

### CSoundMixer (31)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x7AAD80 | `CSoundMixer::CSoundMixer` | CASEABLE (oracle) | `CSoundMixer` ctor: field zeroing/defaults, `field_C0 \|= 3`, m_sMusicPath ".\music", m_aMusicSlots.SetSize(10), fills the 10001-entry m_tSqrtTable (sqrt), ReleaseAll with empty state. Oracle fixture calls it on zeroed storage with g_pChitin null and compares the fixed fields, string content and table digest. |
| 0x7AAF50 | `CSoundMixer::~CSoundMixer` | CASEABLE (oracle) | `~CSoundMixer`: Lock, CleanUp, m_aMusicSlots.SetSize(0), Unlock. Oracle fixture constructs a mixer (or preloads channels/lists/music flag) with g_pChitin null or initialized CS and compares the teardown state and calls. |
| 0x7AB060 | `CSoundMixer::AddSound` | CASEABLE (oracle) | `AddSound`: when mixer initialized Lock, new CVoice, SetSound, AddHead on voices, Unlock. Oracle fixture plants an initialized mixer and hooks/provides CVoice ctor/SetSound; sweeps initialized false/true and compares the list and call log. |
| 0x7AB130 | `CSoundMixer::TransferBuffer` | CASEABLE (oracle) | `TransferBuffer`: Lock, scan voices for matching m_pSound, clear sound pointer, assert buffer non-null, copy buffer pointer, break, Unlock. Oracle fixture seeds 0/1/3 fake CVoice nodes with match first/middle/none and a CSound with/without buffer; compares voice fields and call log. |
| 0x7AB1E0 | `CSoundMixer::CleanUp` | CASEABLE (oracle) | `CleanUp`: Lock; delete channels 0..m_nMaxChannels and SetSize(0); if music initialized musicClose+soundClose; ReleaseAll; reset flags/fields; Unlock. Oracle fixture plants channels array/music flag and stubs musicClose/soundClose/ReleaseAll; sweeps 0 channels, 2 channels, music true/false. |
| 0x7AB2A0 | `CSoundMixer::GetChannelVolume` | CASEABLE (oracle) | `GetChannelVolume`: Lock, bounds 0..m_nMaxChannels, return channel m_nVolume or 0, Unlock. Oracle fixture plants channels with known volumes and sweeps -1/max/inside. |
| 0x7AB310 | `CSoundMixer::GetListenPosition` | CASEABLE (emu) | `GetListenPosition`: copies the three mixer coordinates to the two out-arguments; emu fixture. |
| 0x7AB6B0 | `CSoundMixer::InitializeChannels` | CASEABLE (oracle) | `InitializeChannels`: Lock, delete old channels up to m_nMaxChannels, SetSize(0), store max, allocate `new CSoundChannel` for 0..n and SetAtGrow, Unlock. Oracle fixture runs with 0/1 old channels and target 0/2, compares count/pointers and channel field defaults. |
| 0x7AB7D0 | `CSoundMixer::ReleaseAll` | CASEABLE (oracle) | `ReleaseAll`: reentry guards; Lock; release 3D listener; Uninit properties/clear EAX; delete voices; release waiting sounds buffers; release primary and DirectSound; clear flags; Unlock. Oracle fixture uses fake COM vtables for all COM objects and plants voice/waiting lists; sweeps guard flags, null/non-null pointers, list contents and compares the Release call sequence. |
| 0x7AB930 | `CSoundMixer::RemoveWaiting` | CASEABLE (oracle) | `RemoveWaiting`: Lock, `m_lWaiting.RemoveAt(m_lWaiting.Find(sound))`, Unlock. Oracle fixture seeds waiting list with sound present/missing and compares list + return state. |
| 0x7AB990 | `CSoundMixer::SetChannelVolume` | CASEABLE (oracle) | `SetChannelVolume`: Lock, bounds, clamp 0..100, channel SetVolume, walk voices matching channel and ResetVolume, Unlock. Oracle fixture plants channels + fake voices and sweeps out-of-range/inside and matching/nonmatching voice channels. |
| 0x7ABA90 | `CSoundMixer::SetListenPosition` | CASEABLE (oracle) | `SetListenPosition`: Lock, stores coords, when 3D listener present calls SetPosition on fake COM vtable, then UpdateSoundPositions, Unlock. Oracle fake listener + hook UpdateSoundPositions; sweeps null/non-null listener. |
| 0x7ABB40 | `CSoundMixer::SetPanRange` | CASEABLE (oracle) | `SetPanRange`: Lock, store field, Unlock. Oracle fixture with initialized CS (or g_pChitin null) checks field and lock calls. |
| 0x7ABBA0 | `CSoundMixer::UpdateSoundList` | CASEABLE (oracle) | `UpdateSoundList()`: field_C0 bit/reentry guards, Lock; voice list cleanup/stop and area mismatches moving looping sounds to waiting; max-voice trim; looping list ResetVolume; waiting list dispatch Play/remove; Unlock. Oracle fixture plants voice/looping/waiting lists with fake objects and stubs CVoice/CSound methods; sweeps each list state. |
| 0x7ABE30 | `CSoundMixer::UpdateSoundList` | CASEABLE (oracle) | `UpdateSoundList(INT priority)`: bit guard, Lock, scan voices playing: track lowest priority; non-playing removed; if at voice cap victim chosen or fail; returning BOOL. Oracle fixture seeds voices with priorities/playing states and compares victim removal + return. |
| 0x7AC030 | `CSoundMixer::UpdateSoundPositions` | CASEABLE (oracle) | `UpdateSoundPositions`: field_C0 and reentry guards, Lock, loop looping list + non-looping playing voices calling ResetVolume, Unlock. Oracle fixture plants lists/fake objects and compares ResetVolume call log + guard flags. |
| 0x7AC150 | `CSoundMixer::UpdateQueue` | CASEABLE (oracle) | `UpdateQueue`: field_C0/reentry guards, Lock, per channel type-1 nonempty queue: if head not playing remove head and play next via ExclusivePlay, Unlock. Oracle fixture plants channels type 1/2 and queue nodes; sweeps playing/not-playing/empty and compares queue + call log. |
| 0x7AC230 | `CSoundMixer::SetMusicPath` | CASEABLE (oracle) | `SetMusicPath`: music-initialized gate, Lock, assert m_nNumSongs==0, copy CString dropping trailing slash/backslash, Unlock. Oracle fixture plants m_bMusicInitialized and CString input variants (trailing slash, backslash, none, empty edge) and compares stored text/assert arm. |
| 0x7AC320 | `CSoundMixer::SetMusicSongs` | CASEABLE (oracle) | `SetMusicSongs`: uninitialized returns 0; Lock; asserts nNumSongs>0,<=75; builds `%s\%s` path array for each song, calls musicSetPath/musicLoadSongList; stores nNumSongs; Unlock. Oracle fixture stubs musicSetPath/musicLoadSongList (or resolves via probes) and sweeps n=0/1/2/75/76. |
| 0x7AC480 | `CSoundMixer::SetMusicVolume` | CASEABLE (oracle) | `SetMusicVolume`: Lock, `musicSetVolume(10000 * n / 100)`, Unlock. Oracle fixture stubs musicSetVolume and compares argument/return for n=0/50/100/out of range. |
| 0x7AC4F0 | `CSoundMixer::StartSong` | CASEABLE (oracle) | `StartSong(nSong,dwFlags)`: 2-arg forwarder calls 4-arg StartSong(width 0 section, -1 position). Oracle fixture patches the 4-arg overload and compares the argument tuple. |
| 0x7AC510 | `CSoundMixer::StartSong` | CASEABLE (oracle) | `StartSong(n,s,p,flags)`: field_C0 bit 1 gate, music init, Lock; section <0 normalization; currentSong change switch over song -1/0 and normal with flags 0..7/default(0x10000 fade ms/stop), musicFade/ForceSection/SetSong/FadeIn calls; current/last song updates; conditional fade-in. Oracle fixture stubs the music primitives and sweeps song states, flags and positions. |
| 0x7AC840 | `CSoundMixer::GetSectionPlaying` | CASEABLE (oracle) | `GetSectionPlaying`: Lock, `musicGetSectionPlaying()`, Unlock. Oracle fixture stubs the music call and compares return/lock log. |
| 0x7AC890 | `CSoundMixer::GetMusicPosition` | CASEABLE (oracle) | `GetMusicPosition`: Lock, `musicGetPosition()`, Unlock; same fixture as 0x7AC840. |
| 0x7AC8E0 | `CSoundMixer::StopMusic` | CASEABLE (oracle) | `StopMusic(bForce)`: music-init gate, Lock, if currentSong != -1 calls musicForceStop (force) or musicStop, moves current to last and sets -1, Unlock. Oracle fixture stubs both music calls and sweeps current -1/valid × force 0/1. |
| 0x7AC970 | `CSoundMixer::Lock` | CASEABLE (emu) | `Lock`: when `g_pChitin` is set and `m_bExitMusicThread` is clear, enters chitin critical section; emu stubs the IAT `EnterCriticalSection` and checks the guard arms. |
| 0x7AC990 | `CSoundMixer::Unlock` | CASEABLE (emu) | `Unlock`: the mirror of Lock over `LeaveCriticalSection`; same emu fixture. |
| 0x7AC9B0 | `CSoundMixer::UpdateMusic` | CASEABLE (oracle) | `UpdateMusic`: field_C0 bit 1 + music-init gates, Lock, soundUpdate(), Unlock. Oracle fixture stubs soundUpdate and sweeps gates. |
| 0x7ACA10 | `CSoundMixer::sub_7ACA10` | CASEABLE (oracle) | `sub_7ACA10`: `musicGetSong() < 0`. Oracle fixture stubs musicGetSong returning -1/0/positive and compares BOOL. |
| 0x7ACA20 | `CSoundMixer::GetSongPlaying` | CASEABLE (oracle) | `GetSongPlaying`: tail-calls `musicGetSongPlaying()`. Oracle fixture stubs musicGetSongPlaying and compares return. |
| 0x7ACA30 | `CSoundMixer::sub_7ACA30` | CASEABLE (emu) | `(field_C0 << 30) >> 31`; pure field arithmetic, emu sweep over field_C0 values. |

### CSoundProperties (5)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x7C20C0 | `CSoundProperties::CSoundProperties` | CASEABLE (emu) | `CSoundProperties` ctor: five null/zero stores, no callees; emu field-init case. |
| 0x7C20E0 | `CSoundProperties::Init` | SKIP | Read-only evidence exemption: EAX property-set path is dead in iwd2r (CChitin::GetEAXActive hard FALSE) and the DirectSound shim has no KSPROPERTY objects; three QuerySupport SET-bit probes already checked against disassembly. |
| 0x7C22D0 | `CSoundProperties::Uninit` | CASEABLE (oracle) | `CSoundProperties::Uninit`: when set, calls pKsPropertySet->Release then nulls it; same for m_pSoundBuffer; zeroes m_dwEAXProperties. Oracle fixture uses fake IKsPropertySet/IDirectSoundBuffer vtables recording Release; sweeps each pointer null/non-null independently. |
| 0x7C2310 | `CSoundProperties::SetEnvironmentPreset` | CASEABLE (oracle) | `SetEnvironmentPreset`: returns FALSE unless EAX-env bit 2; reads preset via `g_pChitin->GetSoundEnvironment` (vtable), calls pKsPropertySet->Set(stru_85E530, ...), failure returns FALSE else stores m_nPreset. Oracle fixture plants fake chitin/GetSoundEnvironment + fake KsPropertySet vtable; sweeps flag/environment and Set failure. |
| 0x7C2370 | `CSoundProperties::SetBufferReverbMix` | CASEABLE (oracle) | `SetBufferReverbMix`: requires EAX-reverb bit 4, clamps mix (>1 -> 1, negative != -1 -> 0), QueryInterface on fake 3D buffer to IKsPropertySet, Set(stru_8BD7E8,1,NULL,0,&mix,4), Release, returns ok. Oracle fake COM vtables cover QI fail/success, Set fail/success and mix values -2/-1/0/0.5/1/2. |

## Findings and notes

- **Already measured/decided.** `0x4CCAB0 CGameTrigger::CGameTrigger` is `kind: trace`
  from emu case `c4ccab0` (8 sets equal) plus the polygon/sprite-action tests; `0x4CFF70
  CGameTrigger::Marshal` has emu case `c4cff70` (3 equal, 3 DIFF only on the sanctioned
  `MarshalPtr` pointer-vs-handle representation, ruling M1-6) and WSO dump-4CFF70 (b009)
  decided ours, so it is SKIP (not evidence-eligible for a trace). `0x7A8E20 ~CSound` is
  covered by tests/test_sound.cpp and the uninitialized-mixer arm of emu case `c503e60`.
- **Existing test exemptions stand.** The 13 read-only/state-mutating rows whose evidence
  files name a Catch2 test (container ctor/CompressTime/Render/FillPoly/CountItemExcept/
  DropInventoryEXExclude/SpellHitEffect, door/trigger renders, CRainStorm::GenerateDrops,
  CSnowStorm::Render, CSound destructor, CSoundProperties::Init, CopyData comment-only) are
  SKIP only because the evidence already pins them; no new case is owed for a cosmetic WSO
  delta. `0x4CED10 CGameTrigger::OnActionButton` was read-only with a test exemption but
  is promoted to REPLAY on `door_effect`'s travel click (the other arms stay test-covered).
- **Layout blockers retired.** `CGameTiledObject`'s ctor now packs to the exe (e4afc9a87)
  and `CGameContainer`'s tail is pinned (b3ac8a563), so the oracle/emu fixtures for
  0x4CC270, 0x4CC810, 0x4CC890 and the container bodies can build each side at its annotated
  offsets; no row is left blocked on layout.
- **Sound fixture caveat (dsound shim vs COM).** The original calls DirectSound through the
  real COM vtables while ours calls the `platform/dsound_shim.h` C++ interfaces; the shim
  omits `GetFormat`/`GetPan`/`GetFrequency` on `IDirectSoundBuffer` and `QueryInterface`/
  `Get` on `IKsPropertySet`, so their slot indices differ. Sound oracle cases must build
  **side-specific fake COM vtables** (separate function-pointer arrays for original and
  ours, as the UI fixtures already do for original/ours layouts), not one shared vtable.
  With that, every DirectSound buffer/listener/3D/property call is a recorded stub and the
  sound bodies run headless; sound stays cased, never replayed (`IWD2R_AUDIO=null`).
- **CWeather/CInfGame fixture.** Weather bodies read `g_pBaldurChitin->GetObjectGame()`
  (`m_cOptions` +0x43EA, `m_worldTime` +0x1B78, `m_pGameAreaMaster` +0x3812), the visible
  area header (`m_areaType & 4`), the world screen's `m_weather`, and `CInfinity`
  (`SetCurrentWeather`/`GetViewPosition`) plus `CNetwork` session flags. All are plain
  fields or entry-patched callees; existing `weather/get_wind` (0x5564F0, not in this
  issue table) already plants the same `CWeather` layout. No weather row falls to
  NEEDS-STATE; the heavier level-machine rows are in batch 9 after the small ones.
- **Render rows.** `CGameContainer::Render`, `CGameDoor::Render`, `CGameTrigger::Render` and
  `CSnowStorm::Render` are SKIP (Catch2 render-surface pins); `CGameStatic::Render` and
  `CRainStorm::Render` have no existing test, so they are oracle-cased with recording
  `CInfinity` FX / `CVidInf` BK / `CGameArea` visibility/`CInfinity` viewport stubs (batch 8).
- **`CGameSpawning::Spawn`** is not in this issue's 154-row table; only the ctor, dtor,
  RemoveFromArea and Marshal are surveyed (all caseable). `CGameTiledObject` and `CGameText`
  likewise have only the four listed rows each.
- **No `src/` change** is included here; each finding/fix lands with the batch case or the
  replay flip as its regression test, as in #203/#219.
