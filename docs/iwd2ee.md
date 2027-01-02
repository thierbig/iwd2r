# The IWD2EE build option

IWD2EE support is a compile-time patch. Vanilla stays vanilla: the CMake option `IWD2R_IWD2EE` is OFF by default, and a default build compiles none of the IWD2EE code and behaves exactly as without it. The plan and its phases are in [status.md](status.md#iwd2ee); the IWD2EE Lua is in [mod/iwd2ee/](../mod/iwd2ee/README.md); the grant is in [THIRD_PARTY.md](THIRD_PARTY.md#iwd2ee-and-ieex).

## Building with it

```
cmake --preset linux-gcc-iwd2ee
cmake --build --preset linux-gcc-iwd2ee
ctest --preset linux-gcc-iwd2ee
```

The `linux-gcc-iwd2ee` presets are `linux-gcc` with `-DIWD2R_IWD2EE=ON` and their own build folder, `build/linux-gcc-iwd2ee`, so both builds can stand side by side. Any other preset takes the option on the command line, for example `cmake --preset windows-msvc-x86 -DIWD2R_IWD2EE=ON` (then that preset's folder holds an IWD2EE build until it is configured again with `OFF`).

### Windows

`windows-msvc-x64-iwd2ee` is the same for MSVC, with the folder `build/windows-msvc-x64-iwd2ee`. LuaJIT is built there by `third_party/luajit/msvc.cmake`: the steps of its own `msvcbuild.bat` as CMake targets, static, with the CRT the rest of iwd2r uses. x86 has the same steps but was not built.

To build it and play, from WSL:

```
IWD2R_DESKTOP_OK=1 python3 tools/play.py --iwd2ee --fullscreen --sound
```

The first run copies the IWD2EE install to `%USERPROFILE%\iwd2r-iwd2ee\game` (about 1.9 GB; without its cache). The install is `$IWD2R_IWD2EE_INSTALL`, else `C:\Games\Icewind Dale II`, and is only read. A run with a window plays in the copy itself: saves and options stay there, and the original game does not see them. A finished copy is never written again by the tool, so a save made later in the original has to be copied by hand, its folder from one `mpsave` to the other. Every other option of `play.py` works as for the vanilla build ([running.md](running.md)).

With `--headless` the game gets a private view of the copy, so tests leave the saves alone. `tools/iwd2ee_boot.py --windows` and `tools/iwd2ee_rules.py --windows` run their checks that way on the Windows build. `--env IWD2R_NAME=VALUE` hands the game one of the variables below.

The offset tables of the rules runtime are worked out by each compiler for its own layout. The test "the layout tables hold in this compiler's layout" checks what that rests on for every member of every class.

With the option ON, CMake defines the preprocessor symbol `IWD2R_IWD2EE` for every target (the engine, the tests, the oracle runner), so they all see the same declarations. IWD2EE code sits between `#ifdef IWD2R_IWD2EE` and `#endif`, with no `#else`: a default build compiles exactly what it compiled before.

## What it does today (P1: IWD2EE saves load)

- **Opcodes 500, 501 and 502.** IWD2EE adds three effect opcodes, which IEex hooks into `CGameEffect::DecodeEffect`'s default case (exe `0x48C882`, `mod/iwd2ee/ieex_override/IEex_Opcode_Patch.lua`): 500 InvokeLua, 501 ModifyData, 502 ScreenEffects. Without the option, a save, creature or item that carries one stops at the engine's "Unknown effect id" assertion, as the original exe does. With it, they decode into `CGameEffectInvokeLua`, `CGameEffectModifyData` and `CGameEffectScreenEffects` (`src/CGameEffect.h`), which are inert: `ApplyEffect` does nothing and returns what IEex's `ApplyEffect` returns. For 500 and 502 that is TRUE (`mov eax, 1` on both IEex's normal path and its `IEex_Debug_DisableOpcodes` path). For 501 it is FALSE: `IEex_Opcode_Patch.lua` gives ModifyData only `OnAddSpecific` and `OnRemove`, so `IEex_WriteOpcode` (`IEex_Common_State.lua`) leaves its `ApplyEffect` slot (vtable `+0x8`) at the exe's `0x799E20` (`xor eax, eax; ret 4`). `CGameEffect::ResolveEffect` returns that result, and `CGameEffectList::HandleList` (`0x4C0FA0`, `src/CGameEffectList.cpp`) stops resolving the list's later effects for that pass once one returns FALSE (it still removes finished ones and reports the FALSE to its caller), so an active 501 cuts the pass short in iwd2r exactly as it does under IEex. They are built the way IEex builds them (the `CGameEffect` constructor, `Copy` through `CopyFromBase`), so a save's effect record comes back from the save it was loaded from. When the rules do not run (`IWD2R_IWD2EE_LUA=off`, `IWD2R_IWD2EE_OPCODES=none`, no install), the first one decoded prints `iwd2r: IWD2EE content detected, rules not active` on stderr.
- The rules' runtime starts (P2, below) and the rules run where they were checked (P3, below): of opcode 500's and 502's functions the ones in `kReadyFunctions` (`ieex/engine_host.cpp`), and opcode 501. A function that is not in that list does nothing, and is counted (`opcode-inert`).

### What a load and a save keep

Every field of an effect record that the engine keeps for any effect comes back unchanged. Two things do not, for every opcode, in the original exe as in iwd2r:

- The last 0x3C bytes of the 0x108-byte record (`CGameEffectBase::m_pad`). `CopyFromBase` (`0x48C670`) copies a saved record only up to `m_secondaryType`. IEex keeps a random effect ID in the first of those dwords; it does not survive a load in either engine.
- The `SetLocalVariable` (187) records. The engine writes a creature's local variables as fresh 187 records on every save; IEex stamps `m_effectAmount4/5` (the source's constant ID, the game tick) on every effect it sees added, which iwd2r also does once the rules run.

## The rules runtime (P2)

IWD2EE's rules are Lua, written by Bubb and OlvynChuru, on top of Bubb's script extender IEex. IEex's Lua reads and writes the original game's memory by address and calls its functions by address. `ieex/` gives that Lua what it expects inside iwd2r: a 32-bit address space whose exe offsets are translated to our classes (generated tables, `tools/ieex/gen_layout.py`), and one adapter per engine function it calls. Nothing of the mod's machine code runs: the `*_Patch.lua` files, the assembler and the debug tracer are never loaded.

When it starts: the build has the option, and the game folder is an IWD2EE install (`override/M__IEex.lua` is there). With a vanilla folder no Lua starts. `IWD2R_IWD2EE_LUA=off` switches it off on an IWD2EE folder.

What it loads: iwd2r's copy of the Lua, which the build puts beside the executable (`iwd2ee/ieex_override`, from `mod/iwd2ee`; `IWD2R_IWD2EE_DIR` names another place), started by iwd2r's own `iwd2ee/iwd2r/iwd2r_Boot.lua`; and from the install only the three files its installer writes, `IEex_INI.lua`, `IEex_WEIDU.LUA` and `IEex_TRA.LUA`. iwd2r's changes to the copy are listed in `mod/iwd2ee/EDITS.tsv` (`tools/ieex/check_edits.py` compares).

| When | IEex's hook | What runs |
|---|---|---|
| `CBaldurChitin::Init`, before the `CInfGame` is made | `0x421E40`, `0x59CC58` | the sync state (the main thread's) loads; `IEex_Extern_Stage0Startup`, `Stage1Startup` |
| `CBaldurChitin::Init`, at its end | `0x421BA9` | `IEex_Extern_Stage2Startup` |
| `CChitin::InitInstance`, before the game thread starts | `0x7901FE` | the async state (the game thread's) loads, on the main thread |
| the game thread's start | `0x7928E0` | the thread takes the async state's number |
| `CGameEffectInvokeLua::ApplyEffect` (opcode 500) | `IEex_Opcode_Patch.lua:104` | the async state's function named by `m_res`, with the effect and the creature |

A seam is one `IWD2EE_SEAM(...)` (`src/Iwd2eeSeam.h`) in the engine function, in its own `#ifdef IWD2R_IWD2EE` block.

An address in Lua stands for a live object only while the engine is in the call that gave it out. A view of an object is therefore good for one entry into Lua: an address kept from an earlier one reads zero and is counted (`view-stale`), never followed. The same object keeps the same address, because IEex uses addresses as keys.

Environment variables for testing: `IWD2R_IWD2EE_LOG` (a file: every address, call or name the Lua used that has no counterpart, with counts), `IWD2R_IWD2EE_ECHO` (the Lua's own output), `IWD2R_IWD2EE_EVAL` (expressions evaluated at a script's checkpoints), `IWD2R_IWD2EE_DUMP` (a folder: every creature's state, read from the engine's classes, at each checkpoint), `IWD2R_IWD2EE_OPCODES` (`none`: no rule runs; `ready`, the default: the checked functions; `all`: also the unchecked ones).

```
python3 -I tools/iwd2ee_boot.py --game /path/to/an/IWD2EE/install
```

loads a save headless and asks the Lua for the name of every party member; the answers must match the save's own party table, and the list of gaps must be empty. As a test it runs when `IWD2R_TEST_IWD2EE` names an install.

## The rules (P3)

iwd2r always runs the final release's Lua, whatever version is installed. When the install's own Lua is older, the game says so on stderr at start-up: the rules are then those of the final release, the data (items, spells, texts) that of the older one.

### Seams

IEex writes a jump into the exe at an address; iwd2r calls the same handler (`ieex/engine_rules.cpp`) at the matching point of its own function. Lines are of the patch files in `mod/iwd2ee/ieex_override`; those files' own memory writes stay switched off (`mod/iwd2ee/EDITS.tsv`).

| Exe address | Lua site | In iwd2r | What it is for |
|---|---|---|---|
| `0x59A4FE` | `IEex_Creature_Patch.lua:19` | `CGameObjectArray::Add`, end | an object got its number |
| `0x59A530`, `0x59A9D0` | `:57`, `:92` | `CGameObjectArray::Delete`, `Clean` | IEex forgets the object |
| `0x72DAC7` | `:160` | `CGameSprite::ProcessAI`, after `ProcessEffectList` | the derived values after all effects |
| `0x72E754` | `:175` | `CGameSprite::ProcessAI`, after `HandleEffects` | the rules of every tick |
| `0x5ADBAE`, `0x594831`, `0x6F2967`, `0x724610` | `:191`, `:204`, `:194`, `:228` | `CInfGame::SelectToolbar`, `CInfButtonArray::OnRButtonPressed`, the sprite's constructor, `ResetQuickSlots` | the action bar's own buttons |
| `0x757E5F` | `:292` | `CGameSprite::Hide` | hiding in plain sight |
| `0x443B30`, `0x4440F0`, `0x445330`, `0x5D6650` | `:298`, `:317`, `:338`, `:359` | `CDerivedStats`: made, reloaded, copied, destroyed | IEex keeps its own values beside each |
| `0x6F296D` | `:378` | the sprite's constructor, end | a new creature's fields |
| `0x72DF5A` | `:397` | `CGameSprite::ProcessAI`, the new saving throw rolls | no new rolls while time stands still |
| `0x5B9D20`, `0x5B8334` | `:412`, `:438` | `CInfGame::CheckIfSpriteCanUseItem`, `SwapItemPersonal` | who may use or wear what |
| `0x73EA38` | `IEex_Opcode_Patch.lua:18` | `CGameSprite::Damage` | an item's effects on a hit |
| `0x51E8B0`, `0x51E926` | `:44`, `:54` | the persistent effects of the derived stats, start and end | their own marks |
| `0x4B524C` | `:74` | the damage effect's bonus | no upper limit |
| `0x4A30A9` | `:89` | `CGameEffect::ResolveEffect` | the effect's start time |
| `0x733137` | `:329` | `CGameSprite::AddEffect`, both ways | opcode 502 and the rules every new effect goes through |
| `0x55F787`, `0x55FE99` | `:406`, `:475` | the summon effects | the summoning limit |

The action hook, the projectile hooks and the feats (P4):

| Exe address | Lua site | In iwd2r | What it is for |
|---|---|---|---|
| `0x733FE0` | `IEex_Action_Patch.lua:5` | `CGameSprite::SetCurrAction`, start | the rules every new action goes through; they may change it |
| `0x44DC87` | `IEex_Action_Patch.lua:44` | `CGameAIBase::ExecuteAction`, start | the action 326, a line of Lua |
| `0x453933` | `IEex_Trigger_Patch.lua:41` | `CGameAIBase::EvaluateStatusTrigger`, start | the trigger 0x40F9, a question in Lua |
| `0x4830B4`, `0x4832E7`, `0x48358E` | `IEex_Action_Patch.lua:117` | `ReadDialogScript` (`CGameDialogSprite::Unmarshal`) | a `)` in quotes does not end a line |
| `0x4210E0` | `IEex_Action_Patch.lua:139` | `CAIUtil::RemoveAllWS`, start | spaces in quotes stay |
| `0x51EAF0`, `0x528E5E` | `IEex_Projectile_Patch.lua:5`, `:39` | `CProjectile::DecodeProjectile`, start and end | another projectile type; the finished projectile's speed, size, delay |
| `0x46146D`, `0x46210C`, `0x73A073`, `0x73A934`, `0x73A968`, `0x7424B3`, `0x74439F`, `0x746F61`, `0x747B0D`, `0x52D6CD`, `0x530AC3`, `0x56A7AC`, `0x5702E6`, `0x571808` | `IEex_Projectile_State.lua:67` | the calls of `DecodeProjectile`: `ForceSpell`, `ForceSpellPoint`, `Swing` (three), `Spell`, `SpellPoint`, `UseItem`, `UseItemPoint`, `CProjectileExploding::AreaEffect`, the constructor of `CProjectile84E030`, `IcewindCGameEffectProjectile`, `CreateSecondary` (two) | who asked: IEex tells them apart by the return address |
| `0x51EAA4`, `0x51EAE0`, `0x52D745`, `0x530086`, `0x530EEE`, `0x533F9E`, `0x581025` | `IEex_Projectile_Patch.lua:85` | `CProjectile::AddEffect`, `AddEffect2`, and the copies in `AreaEffect`, `CProjectile84DE94::Fire`, `CProjectile84E030::Fire`, `CProjectileFollowUp::Fire`, `CProjectile851554::OnArrival` | every effect a projectile is given |
| `0x762890`, `0x762E20`, `0x7630A0`, `0x763200`, `0x763A40`, `0x765D24` | `IEex_Core_State.lua:839` to `:1002` | `CGameSprite::SetFeatValue`, `GetFeatValue`, `GetMaxFeatValue`, `sub_763200` (requirements), `sub_763A40` (one more allowed), `DisplayFeats` | IWD2EE's own feats, numbered from 75 |
| `0x763156` | `IEex_Core_State.lua:1030` | `CGameSprite::sub_763150` | the engine keeps 96 bits of feats; a higher number has only its count |
| `0x71E4D2` | `IEex_Core_Patch.lua:533` | `CGameSprite::sub_71E240` | the feats' own spells after a level is taken |

`CGameSprite.h`'s number of feats is a variable in this build (`g_nFeats`, 75 until the Lua has read `FEATS.2DA`), so the engine's own loops and the two feat screens go over IWD2EE's as well. The copy at `0x5343C3` (`0x534140`) has no hook in IEex, so it has none here.

Not needed: `0x59A0F0` (only keeps an argument for `0x59A4FE`), `0x724637`, `0x724686`, `0x70C8E6` (inside or behind `ResetQuickSlots`), `0x444C31` (our function has the check), `0x72E1F9` and `0x733179` (the handler is empty).

One more block has no address: `CGameEffect::CheckSave`. IWD2EE keeps flags of its own in `m_savingThrow`, so most of its effects reach the saving throw without a save type. There the exe compares a dword of which it wrote one byte. Our default build takes the other three as zero, which turns the effect away on a roll of 20; with an IWD2EE install they are taken as set, and the roll no longer matters.

### Creatures that join the party

IWD2EE has companions to recruit, some of them goblins, trolls or fiends. The original knows only the races a character is made of and stops with an assertion on the character record of any other. With IWD2EE, `B3RACE.2DA` gives the name and the favoured class of the others (`0x544DFA`, `0x7645A9`), they may take levels in every class their alignment allows (`0x5E8CE1`), and a level-up and the inventory leave a creature's animation as it is (`0x5E676C`, `0x62EFA1`). Whoever joins gets the action bar of its class and is saved with the party, whoever leaves is not (`0x72958F`, `0x7295F7`). The scripts of the slots SPECIAL_1 and TEAM are saved too (`0x71DB62`, `0x71DBB3`).

### A creature that dies before it is in its area

IWD2EE has a creature's effects processed at the end of its constructor (`IEex_EnsureSpriteEffectListProcessed`), before the creature is in an area. One that was shattered as the party left an area dies at that moment when the party comes back, and the original then stops with the assertion of `CGameObject::AddToArea` (`0x4C7BE0`): the pieces have no area to go to. Here the death waits for the engine's first pass in the area, which is when it comes without IWD2EE (`DeathWaits` in `ieex/engine_rules.cpp`, asked by `CGameEffectDeath::ApplyEffect` `0x4AB510`).

### Rules the mod keeps in its input listeners

IEex calls some of its Lua on every key and every frame of the input. iwd2r asks for the same results where the engine needs them:

- The words for a creature's condition in its tool tip. IWD2EE's texts have tokens there (`EXHPSTATE1` to `5`), so without this the tool tip shows no condition at all; a party member with Deathwatch sees hit points (`0x706720`).
- Tab lists the spells on the creature under the pointer for a party with Arcane Sight (`0x6872D0`), and shows a tool tip wherever the pointer is (`0x6873D5`, `0x687AFB`).
- Character creation: the skill points and feats of the race as the installer set them (`0x60C700`, `0x60CA10`), the animation IWD2EE uses instead of four of the original's (`0x611AF0`), and the effects of the feats chosen (`FE_<feat>_<level>`, `0x614EF0`), which a level-up already had.
- A `UseItem` order stops when the slot no longer has the item it was given with (`0x728F80`).

Two fixes of the engine come with them: taking an item off ends its effects properly (`0x4E8F04`; a state an item had set could stay), and a point left of or above the map is no place in the line of sight (`0x547A09`).

The ability scores of a new character are part of the interface, below ([Ability scores](#ability-scores)).

### Lines of Lua in scripts and dialogs

IWD2EE's scripts and dialogs call its Lua in two ways: the action 326, `IEex_Lua("...")`, and the trigger 0x40F9, `IEex_LuaTrigger("return ...")`. The final release does so in about 1,500 places: banters between companions, the wishes of Wish, the Soul Gem, party AI, area spells of enemies, disarmed traps. No other action, trigger or object of its scripts and dialogs is new. They work as in IEex: the line runs in the Lua state of the calling thread, `IEex_Lua_ActorID` is the number of the object whose script it is, the action is done after it, and an action of a dialog's reply takes its turn among the others. A line that fails is logged once (`lua-error` or `lua-syntax`, "script line: ..."); the action then counts as done and the trigger as false.

A dialog's text is read as in IEex too: a `)` in quotes does not end the line, and spaces in quotes stay. With an odd number of quotes, where IEex cannot open the dialog, iwd2r reads it as the original does. The rules of the text are in `ieex/script_text.h`, the rest in `ieex/engine_script.cpp`.

### The installer's four choices

IWD2EE's installer writes one small Lua file per choice into the install. iwd2r reads the values from there (`InstallOptions`, `src/Iwd2eeSeam.h`; they are printed at start-up as `iwd2ee-options:`).

| File | Exe address | In iwd2r |
|---|---|---|
| `EX_XPCAP.lua` | `0x543893`, `0x544C70`, `0x5DCD47` | the level and experience caps: `CRuleTables::GetNextLevel`, `GetXPCap`, the record screen's "Next Level" line |
| `EX_LVADJ.LUA` | `0x764531` | no level adjustment: `CGameSprite::GetEffectiveCharacterLevel` |
| `EX_FAVCL.LUA` | `0x7645AF` | the best class is the favoured one: `GetRacialFavoredClass` |
| `EX_SKLPT.LUA` | `0x5E2152` | how many skill points may be kept for the next level: `CScreenCharacter`, the done button |

And from `IEex_WEIDU.LUA`: with `ex_enable_druid_spontaneous_casting` a druid turns a memorized spell into the summoning spell of its level with Shift, as a cleric turns one into healing (`0x5915F4`, `0x7167BB`, `0x7167D9`, `0x716841`; the spells are in `SPONCAST.2DA`). Without any choice, temples raise elves (`0x67E7E2`).

### Switching a function on

`tools/iwd2ee_rules.py` loads a save, puts one effect after another on the party, and compares the creatures before and after in the engine's own dump. The cases, one or more for each function in the list, are in `tools/iwd2ee_rule_cases.py`; its docstring describes them. A function goes into `kReadyFunctions` when its case is right with `--opcodes all`, and must stay right with `--opcodes ready`.

```
python3 -I tools/iwd2ee_rules.py [--opcodes all] [FUNCTION...]
```

Still off, and why:

- MESNEAKA and MEGRAPP2: broken in IWD2EE's own Lua, in the original too. MESNEAKA stops with an error (`savingthrow` is never set), MEGRAPP2 gives its effect to nobody (`sourceID` is never set).
- MEERUPT3, MEBARRAM, MEBARRAA, MERESCOD, MEPICKPO and B3STSPAM: nothing in IWD2EE uses them.
- IEex_DuelHide: only acts during a duel, which IWD2EE's MEGLOBEF never starts.

On, but without effect until an install asks for them: METIMESL (`ex_time_slow_speed_divisor` is 0x7FFFFFFF: slowed time stands still) and MEGENTOE and MEGENTOK (`ex_enable_dynamic_gender_tokens` is false). Their cases set these values.

IWD2EE's Lua sometimes goes on reading an effect or a creature that the engine has freed during the same call. In the original that memory is still as it was, so the view keeps what the object held until the call ends (`view-last` in the log).

## The interface (P5)

IWD2EE's interface features are C++ in `ieex/ui_*.cpp` against our own classes, not the mod's Lua. Each has a key in icewind2.ini's `[Program Options]`, on unless it says `off`, read once at start. They only exist in the IWD2EE build with an IWD2EE install; the art and the texts come from that install.

### Quickloot

`Quickloot` (default on). A button at the lower right of the round dial (`USGBTNQL`) opens a strip of ten slots above the toolbar with the items lying on the ground. As in IWD2EE:

- It shows every pile on the ground (not chests or barrels) that the looter sees from where he stands: within sight, with nothing in between. There is no other distance limit, and nobody has to walk there. The nearest pile comes first; a pile keeps its own order. With the mouse on an item its pile lights up in the world.
- The looter is the first selected character, or the first of the party.
- A click takes the whole stack into the first free slot of his backpack. Gold goes to the party's gold. With the backpack full nothing happens and the item stays where it is.
- The arrows turn the page by ten; the last page is always full. The strip is back at its start when the looter moves.
- It stays open through a load and until the game is closed; the setting is not saved. A dialog, a container and the death screen take its place while they are up.

What is different here: IEex lays the strip over the world. iwd2r shortens the world's view by it instead, as the engine's own panels do, so nothing of the world is hidden behind it, and UI scaling, wide screens and the camera zoom treat it as one more panel. When an item of the last page is taken, the page keeps its place (IEex goes one item back). A dead character is not the looter.

The key left of 1 opens and closes it too, as in IWD2EE. Another one is chosen in the options (see "Keys").

### Levels one by one, and split between classes

`Choose Levels` (default on). With experience for several levels, the class panel of the level-up takes as many as the player wants, as in IWD2EE: the first click on a class is one level, each further click on it one more, up to what the experience is enough for. A click on another class starts again at one. The number beside the class is the level it will have. Quick clicks all count. Next goes on with that many levels; the others stay, so Level Up can be pressed again at once, for the same class or another. With `off` the engine takes them all in one class, as the original does.

IEex lowers the creature's experience while the panel is up. Here the experience is never touched: the engine's own count of new levels is cut to the choice. Everything after it (hit points, saving throws, skill points, feats, spells) is the engine's own code, which counts level by level. A saved character is the same after three levels at once and after three times one, but for two rules of the original that look at the level-up as a whole: a point put into Intelligence counts for the skill points of every level it takes, and the Stunning Fist feat gives its use for the 4th, 8th and so on character level again when the next level-up starts from it.

### Spells and skill points of a level-up

What the installer chose, there is no key of ours (`ieex/ui_learn.cpp`, the names are those in `IEex_WEIDU.LUA`):

- Wizards learn spells (`ex_wizard_spell_learning_on_level_up`): after the level-up a panel offers every spell the wizard could write into the book, of all spell levels with a slot, two for each level taken (`ex_wizard_spells_learned_per_level_up`). Alignment and school are the scroll's; 24 spells a level are the most. Done waits until all are chosen, or nothing is left to choose.
- Bards and sorcerers exchange spells (`ex_bard_...`, `ex_sorcerer_spell_replacement_on_level_up`): at the levels of the installer's progression a known spell can be given up for another one of its level. The spell levels are those the class had 6 or 4 levels ago. A click on a spell opens the list of the others, a click on an exchanged one takes it back. Nothing has to be exchanged. Uses of the day stay, and quick buttons go over to the new spell.
- An effect `MESKLPTC` gives more or fewer skill points for each level of a class, never fewer than one a level (a human two).
- A paladin or monk may take the class again after another one (`ex_disable_order_multiclass_restrictions`).

Several levels at once count as many times. Different from IWD2EE: a quick button of an exchanged spell gets the new spell's name too, and Enter is Done. Esc does nothing in the panel, as there.

### Dialogs without waiting

`Quick Dialog` (default on). The original ignores a choice made less than 0.6 seconds after the last one, by mouse and by number key. With this it counts at once, and the space bar presses Continue and End Dialogue like Enter does. As in IWD2EE; beyond it, the second of two quick clicks on a reply is a click as well.

### Scrolls the wizard can learn

`Learnable Scrolls` (default on). A scroll whose spell the shown character can still write into the spellbook is tinted green, in the inventory, the stores, the container panel and the quickloot strip, with IWD2EE's own overlay (`B3TINTG`). The rules are IWD2EE's: the character has a wizard level and can use the scroll, the spell is not known yet, the character's Intelligence is enough for the spell's level, the school is not forbidden, and fewer than 24 spells of that level are known. Whether the wizard's level already allows casting the spell does not count.

### Descriptions of spells and abilities

`Spell Descriptions` (default on). While the action bar lists spells or innate abilities, to use one or to choose one for a quick button, a right click on an entry shows its name, icon and description in a panel over the world. Another right click changes the entry. Done and Esc close it; Esc does nothing else then. The mouse wheel scrolls the text while the panel is open. As in IWD2EE, the game goes on behind it, and the world beside the panel and the action bar take their clicks as before.

The panel is as large as the panels at the bottom, or smaller where it would not fit above them (at 1920x1080 with `Scale=2` and `World Scale=1`, for one; the classic presenter only scales by whole numbers and shows it at 1 there). It is the only panel that lies over the world: `iwd2r::SetFloatingPanel` (`src/ScreenLayout.h`) tells the presenters and the camera zoom, and the world gets no clicks, tooltips or wheel turns through it. Different from IWD2EE: it closes when a dialog or a cut scene starts.

### Skipping cut scenes

`Skip Cut Scenes` (default on). Esc ends a cut scene that IWD2EE can end. These are the ones IWD2EE's final release has a script for (`USSKP01` to `USSKP17`), which leaves the game as the whole scene would; during any other scene Esc does nothing, as in the original. The scene itself names its script with a line of Lua in the area's own scripts. iwd2r reads the name itself; every other line of that kind runs as Lua (see "Lines of Lua in scripts and dialogs"). An install of version 3.3.3 has no such scripts.

### Scrolling with the middle mouse button

`Middle Button Scrolling` (default on). While the middle button is held, the world follows the mouse, at every camera zoom; the edges of the screen and the arrow keys do not scroll then. Over the panels the world stands still (IWD2EE goes on there).

### Keys

`Custom Keys` (default on). Options, Keyboard has a second page with IWD2EE's twenty keys. They are kept where IWD2EE keeps them, in the section `[IEex]` of Keymap.ini, so one file serves both games.

- Scrolling: two keys for each of the eight directions, the arrows and the keypad to begin with. Held keys scroll evenly, a third of the option's keyboard speed every 1/40 second, and two of them scroll diagonally; the original moves in steps.
- `[` starts and ends a recording of spells: every spell a party member casts on another, on itself or on the ground meanwhile is noted. `;` casts all of them again, `]` forgets them. The mod's own Lua does this (`IEex_ToggleBuffRecording` and the two after it). A recording is part of the save, as effects of the casters; one made in IWD2EE is cast here and the other way round.
- The key of the quickloot strip.

A key is a letter, a digit, a sign of a US keyboard, `Up`, `Left`, `Down`, `Right`, or `Keypad 0` to `Keypad 9`, with `CTRL-` in front for Ctrl. The original's own keys can be any of these too. An empty entry is no key; one that is missing is IWD2EE's preset. With the cheat keys on, a key with Ctrl is the cheats'. With `off` the page is gone, the arrows scroll as in the original and only the quickloot key stays.

Different from IWD2EE: the column of the page is too narrow for `Keypad 8`, which reads `KP 8` there (IWD2EE's reads `Keypad` for all ten), and `^KP 8` with Ctrl. One of the original's functions on an arrow or a keypad key works (IWD2EE shows the key but swallows it). The note about an older recording names the two keys (IWD2EE leaves them out).

### Ability scores

`Ability Rolls` (default on). Character creation sets the ability scores the way the installer was told (`ex_new_ability_score_system` in `IEex_WEIDU.LUA`; `ieex/ui_abilities.cpp`, the rules in `ieex/ui_logic.h`):

1. Roll and give out. Each score is the sum of the installer's dice without the lowest ones (4d6 without the lowest); a set of six is rolled again until its total and its best score reach the installer's minimums (60 and 14). The race's bonus comes on top, between 1 and 40; the minimums and maximums of race and class do not count. Plus gives a score the highest number left, minus takes its number back, Reallocate takes all six. Next is grey while numbers are left.
2. Roll and adjust: the same roll, then the original's plus and minus. No Reallocate.
3. Buy: the installer's points (20), and a step to a high score costs more of them (`ex_new_ability_score_increase_cost`, counted without the race's bonus).

Store keeps the roll, Recall brings it back, both with 1 and 2. As in IEex the stored roll follows what is moved until the next Reroll, and another race or class forgets both. The dice are `math.random` of the game thread's Lua state, as in IEex, which seeds it with the time at start.

Two things differ from IEex. A number given out never makes a score lower than 1 (there a deep gnome's Charisma of 3 becomes 255), and Enter does not leave the panel while numbers are left. With `Ability Rolls=off` the original's points are back; the panel's label then still says "Next Ability Score", a text the installer changed.

| Exe address | Lua site | In iwd2r | What it is for |
|---|---|---|---|
| `0x6071B8` | `IEex_Key_State.lua:1750` | `CScreenCreateChar::EngineInitialized` | the four buttons |
| `0x608AF8`, `0x608B1D` | `:805`, `:681` | `CScreenCreateChar::ResetPopupPanel` | a race or class panel forgets the roll; the scores' panel makes one |
| `0x6103A0` | `:1424` | `CScreenCreateChar::UpdateHelp` | which description is shown |
| `0x615B70` | `:757` | `CScreenCreateChar::IsDoneButtonClickable` | not while numbers are left |
| `0x6194CA` | `:720` | `CUIControlButtonCharGenAbilitiesPlusMinus::AdjustValue` | plus and minus |

### Cleric spells at character creation

Spell Revisions gives a cleric 18 first-level spells. The original's two rows of six on the Memorize Divine Spells page leave out Summon Monster I, Reflect Attack, Shortening, Deathwatch, Guidance and Lesser Entropy Shield. When there are more than 12 choices, iwd2r adds a third row in spellbook order. The domain page keeps its own choices.

This is an addition to iwd2r without an IEex patch or a separate setting. `ResetClericRow` in `ieex/ui_abilities.cpp` continues the numbering of GUICG panel 17 with buttons 14 to 19 so the same clicks select spells and show their descriptions.

### Reform Party

`Reform Party Button` (default on). A button below Level Up on the character record makes the character shown leave the party, once the world goes on. As in IWD2EE there is no question first, the character stays where it stands, and whoever talks to it can ask it back while the party has a free place. The first character cannot leave: the button is grey then (in IWD2EE it can be pressed and does nothing).

### Cheat keys

`Cheat Keys` (default on). With the console enabled (`Cheats=1` in `[Game Options]`), the engine's Ctrl cheat keys work from the start of a game, without typing `CtrlAltDelete:EnableCheatKeys()` first. Without `Cheats=1` nothing changes.

### Lua in the console

A line typed into the console (`Cheats=1` in `[Game Options]`, Ctrl+Tab) that is no `CtrlAltDelete:` cheat is run as Lua, as in IWD2EE, for example `IEex_DisplayString("hello")`. An error is shown in the message window. Without IWD2EE the answer stays "Nice try cheater!".

### The IEex Options menu

A button on the options screen of a running game opens IWD2EE's own menu. Its switches are kept where IWD2EE keeps them, in icewind2.ini's section `[IEex Options]`, and count as soon as Done is pressed. A row whose text the install does not have is not shown, and its switch is off.

| Key | Default | What it does |
|---|---|---|
| `Action Indicators` | 1 | a small picture above each portrait of what the character is doing: the weapon, spell, item, song or skill |
| `Highlight Empty Containers in Gray` | 1 | the outline of a container with nothing in it is gray |
| `Transparent Fog of War` | 0 | the fog of war without the dither, see below |
| `Prevent Equipping Armor During Combat` | 0 | armor cannot be put on during combat |

As in IWD2EE, a click on a row's name shows its help. Different: Enter is Done. The indicators stand on the upper edge of the toolbar, 3 pixels higher than IWD2EE's, and above the quickloot strip while it is open; they are not drawn where the interface is drawn smaller than the world. The code is `ieex/ui_options.cpp` and `ieex/ui_indicators.cpp`.

### Fog of war without flicker

With `Transparent Fog of War`, what the party does not see is darker by the same share as in IWD2EE and what it never saw is black, both with a soft edge that stands still while the view scrolls. The original draws both as a pattern of dots, which flickers then. Different from IWD2EE: the edges fade instead of going in steps, texts over the world are not darkened, and creatures, containers and animations in the fog are not drawn with dots; the chunks of a killed creature still are. It works at every camera zoom, with the HD maps and with both presenters (`ieex/ui_fog.cpp`; for the HD maps `platform/map_layer.*`).

### A game saved without IWD2EE

IWD2EE does not convert a game that was saved without it, and says nothing when one is loaded: its rules simply work on characters that were made without them. iwd2r asks first, on the load screen: "This game was saved without IWD2EE, whose rules will not fit its characters. A new game is better. Load this one all the same?" Cancel goes back; Load loads it as IWD2EE would. The start screen's Quick Load opens the load screen when the quick save is such a game; the quick load key in the world does not ask. Such a save is known by its variables: IWD2EE counts in the global variable `EX_CONSTANT_ID` (`IEex_Creature_State.lua:286`) from the first creature it sees, so every game saved with it has the variable. The file itself is not touched until the player saves over it.

### Small things

These have no switch (`ieex/ui_screens.cpp`):

- The second of two quick clicks counts on the action bar, on the items of a container and on a dialog's Continue.
- A tooltip stays when the effects of the selected character change.
- Portraits and their health bars are not drawn over a window of the inventory.
- The start screen's picture is shown without the gamma correction.
- A creature looks around every second tick instead of every eighth, so one that comes into sight shows sooner, and one that leaves it is gone sooner.
- The record screen shows the numbers IWD2EE's rules give: attacks a round, damage, turning, class names, resistances. The mod's own Lua corrects the lines (`iwd2r_RecordLines` in `iwd2r_Boot.lua`, `CorrectRecord` in `ieex/engine_rules.cpp`).

## Testing with real IWD2EE saves

`tools/iwd2ee_saves.py` loads every save of an IWD2EE install in the ON build, headless, saves it again and compares the effect lists; its docstring explains the run and the table. A save passes the IWD2EE-record check only when every original 500/501/502 record comes back unchanged (or expired); an original creature that carries one and is missing from the re-save fails it. It never writes the install: each save runs on a private data view under `~/.cache/iwd2r-iwd2ee-scratch`.

```
python3 -I tools/iwd2ee_saves.py --game /path/to/an/IWD2EE/install
```

`tests/test_iwd2ee_effects.cpp` is the unit test of the inert round trip (catch2, `[iwd2ee]`); it is built only with the option, and needs `IWD2_DATA` (a vanilla install is enough).

## Evidence and structural parity

The IWD2EE code has no counterpart in the original exe. `tools/check_evidence.py` and the structural parity audit (`tools/parity/run.py`, which uses the same list of touched functions) compare a function by its default-build text: a change made only of `#ifdef IWD2R_IWD2EE` ... `#endif` blocks does not touch the function (`check_evidence.without_iwd2ee`). A block with an `#else` or `#elif`, or with another conditional nested inside, still counts: part of it may be compiled in the default build. The new IWD2EE functions carry no `// 0xADDR` marker, so the address-based tools do not see them.
