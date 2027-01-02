# WeiDU mod tests

Tested 104 configurations on separate copies of Icewind Dale II. The original Windows game and iwd2r both crashed on the same three actions. The table summarizes only the checks below.

| Mod | Status | Result |
| --- | --- | --- |
| [Ease of Use v16](https://github.com/Pocket-Plane-Group/iwd2_ease_of_use/releases/tag/v16) | Crash in `#18` | Buying the Tower Shield at Henghelm's Goods crashed both engines. The other 21 choices showed changes in iwd2r. |
| [Bonus Merchant v5](https://github.com/Pocket-Plane-Group/iwd2_bonus_merchant/releases/tag/v5) | Passed* | Ribald sold The Equalizer. It stayed equipped after reload, and returning to the depot didn't duplicate the merchant. |
| [Tweaks Anthology v18](https://github.com/Gibberlings3/Tweaks-Anthology/releases/tag/v18) | Crashes in `#2390` and `#2400` | At level six, the Heart of Winter spell tables crashed both engines. Paladins and rangers reached six and reloaded with the BG2-style alternatives `#2391` and `#2401`. |
| [IWD2 NPC Project v7](https://github.com/Gibberlings3/IWD2_NPC_Project/releases/tag/v7) | Passed* | Five companions, Nord's gifts and one journal entry persisted after reload. The inn banter didn't immediately repeat. |

**Passed\*** means the checks succeeded with a macOS installer workaround. On Apple silicon, these two installers needed FFmpeg to convert Ogg to WAV because their bundled PowerPC SoX couldn't run. Audio playback remains untested.

## Component checks

The numbers below are WeiDU component IDs. Across the Mac runs, 91 configurations showed a change in play, on screen or in a save. Three crashed, four behaved contrary to their descriptions, three changed no files and three lacked a test that could distinguish them from the unmodded game.

<details>
<summary>Ease of Use v16 · 22 configurations</summary>

- **`#18` Forgotten Armor and Shields.** At Henghelm's Goods (AR1003), the Tower Shield appeared for 1,451 GP. Clicking Buy with 50,036 GP crashed both engines before delivery. Buying the 6 GP Buckler worked with and without the mod, including after reload.
- **`#21` Skip Battle Square.** The Ice Golem Champion in AR4102 offered a new completion reply. In iwd2r, XP rose from 15,000 to 22,425 and persisted with both completion flags. Of 60 reward entries, 23 fit in the pack and 37 landed on the floor, including the key. On Mac the reply disappeared after reload. The original game showed victory and ammunition, but the party died before saving. Key use remains untested.
- **Characters.** `#6` started a Deep Gnome fighter at 9,000 XP instead of 5,000. Both values survived reload, with the next level at 10,000 XP. `#10` allowed Lawful Good for a bard on Mac and a druid on Windows. `#8` changed the monk's displayed unarmed critical range from 20 to 19–20.
- **Spells and songs.** `#2` raised AC from 15 to 17 with War Chant of the Sith out of combat. Full HP prevented a healing check. `#5` kept the staff during Iron Body. `#19` added Burning Hands to a new druid's spellbook. `#20` changed the shapeshifted form and allowed reversion. Saving while transformed was blocked on Mac with or without the mod.
- **Weapons and armor.** `#4` required removing the shield to wield Cera Sumat two-handed. `#11` raised the displayed Black Blade of Disaster attack bonus from +13 to +19 with Weapon Finesse. With `#17`, a leather-clad fighter kept 9 HP instead of falling to 8 on one iwd2r hit. We didn't get a comparable hit in the original game.
- **Item descriptions.** With `#3`, the Holy Avenger listed +2d6 damage against chaotic creatures and dispelling on hit. `#7` changed Moonblade damage from 1d8+2 to 1d12+4. `#14` raised the Icy Bastard Sword's listed enchantment and added cold resistance. These checks don't establish the combat effects.
- **Inventory and loot.** `#1` merged 121 arrows into one stack. `#15` identified a previously unidentified sword. `#9` set the Collector's Edition bonus flags. With `#13` (Heart of Fury items in normal mode), five console requests yielded five named items instead of one on iwd2r. `#22` gave the starting staff the properties of a halberd in one shuffle. Natural drops weren't tested.
- **Travel and crafting.** With `#16`, T → 1 → 4 reached AR1104 and reloaded there. With `#23`, Oswald's winter wolf boots timer had expired after reload while the unmodded timer was still running. Collection remains untested.

</details>

<details>
<summary>Bonus Merchant v5 · 1 configuration</summary>

- **`#0` Bonus Merchant for IWD2.** Ribald was absent from the unmodded Gallaway Trade Depot (AR1102). With the mod, reply 4 opened his shop. The Equalizer cost 236,731 GP and remained equipped after reload with 263,305 GP left. On return, the shop still listed the Flail of Ages. Special effects on hit remain unverified.

</details>

<details>
<summary>Tweaks Anthology v18 · 76 configurations</summary>

### Crashes and unexpected results

- **Spell progression.** The Heart of Winter tables crashed on advancing from level five to six for a paladin (`#2390`, 21,000 XP) and a ranger (`#2400`, 15,000 XP). Both engines rejected V1 spell files `CDTAPALS.SPL` and `CDTARANS.SPL`, respectively. Unmodded characters and the BG2-style paladin (`#2391`) and ranger (`#2401`) reached six and reloaded. Later spell tiers remain untested.
- **High-level caster save penalties.** At caster level seven, `#2310` (arcane) let the target save against Burning Hands at a Reflex total of 15. `#2311` (divine) let the target save against Frost Fingers at 12 and avoid slowing. `#2312` (arcane and divine) reproduced both results. The same totals failed unmodded in both engines. In iwd2r the −1 modifier lowered the difficulty class, making the saving throw easier.
- **`#3310` Start with party AI off.** Both engines started with AI on. Turning it off manually stopped an iwd2r bard from singing at first. On Mac the bard sang again on seeing a new enemy after reload, even without the mod.
- **Maximum creature HP.** WeiDU reported success for `#3010` (all), `#3011` (non-joinable) and `#3012` (joinable). None changed any game files. The installer skipped the HP calculation.

### Characters and combat

- **Hit points.** `#2999` matched the existing level-one maximum. A level-six paladin reloaded in Windows iwd2r with 35 HP unmodded, 66 with `#3000` (maximum), 59 with `#3001` (NWN-style) and 43 with `#3002` (average). The samples can't establish roll distributions.
- **`#2620` Sneak attack immunity.** After reload, the rogue hit a Lemure on 9 + 6 in iwd2r. Damage fell from 9 to 8 and the one-point sneak bonus disappeared. No qualifying sneak attack was recorded in the original game.
- **Magic.** With `#2170`, a level-one caster's Magic Missile scroll hit once instead of multiple times. With `#2220`, a granted Shillelagh weighed 3 lb less. With `#3030` (100% learning) and `#3031` (also removes the cap), an INT 11 wizard learned Magic Missile in iwd2r after failing unmodded. The trials didn't verify a guarantee or the cap.
- **Cast warnings.** `#3410` (mage and priest), `#3411` (also innate) and `#3412` (all spells) warned on Burning Hands. Only the latter two warned on Wild Shape on Mac.

### Inventory and shops

- **Stack sizes.** Within each range, the IDs select unlimited, 40, 80 and 120 in order. We tested ammunition (`#3080`–`#3083`), jewelry and miscellaneous items using gems (`#3090`–`#3093`), potions (`#3100`–`#3103`) and scrolls (`#3110`–`#3113`). With 121 items, unlimited held one stack, 80 split into 80 + 41 and 120 into 120 + 1. Unmodded arrows reloaded as 40 + 40 + 40 + 1. With a cap of 40, throwing weapons split at 40 and gems stacked to 40. Potion and scroll stacks grew, but we didn't reach 40 or test the unlimited ceiling.
- **Installer warnings.** The eight choices in `#3090`–`#3093` and `#3110`–`#3113` produced WeiDU dialogue warnings. Inventory checks worked. The affected conversations, cutscenes and hand-ins remain untested.
- **Identification and storage.** A Fire Agate and healing potion both needed identification under `#1140`, only the gem under `#1141` and only the potion under `#1142`. `#3020` identified a fresh sword. A Bag of Holding reopened after reload with 51 entries under `#3040` versus 50 unmodded.
- **Purchases.** `#1120` supplied 120 arrows in three stacks instead of 40 in one purchase. At reputation 3, a 72 GP shortbow cost 27 GP with `#3070` (low reputation discount) and 36 with `#3071` (fixed 100%). At starting reputation, `#3072` (80%) and `#3073` (60%) quoted 29 and 22 GP respectively instead of 36.
- **Sales.** The shop accepted two previously refused items, a quarterstaff for 1 GP under `#3200` and `00MISC20` for 200 GP under `#3205`. Selling two longswords with `#3320` (no depreciation) paid 7 + 7 GP instead of 4 + 3.

### Exploration and dialogue

- **Locks and traps.** Five staff bashes failed on the unmodded AR6602 barrel. All three options reduced difficulty from 90 to 0 and let the party open it. `#3130` removed the trap flag. `#3131` (remove harmful effects) and `#3132` (also suppress alarm summons) kept it. Damage and summons remain untested.
- **Rest.** `#3190` allowed rest where the game refused it before. `#3191` (disable non-hostile spawns) had no eligible creature in any of the 69 changed records.
- **Hostile rest encounters.** In AR5005, `#3194` (disable) and `#3195` (halve) changed both day and night chances from 50% to 0% and 25% respectively. A 30% cap reduced both chances to 30% under `#3196` (+50%), `#3197` (double) and `#3198` (quadruple). In AR6800 those options raised daytime chances but lowered nighttime chances. These are data values. The rest trials were too short to measure rates.
- **`#130` Pause all dialogue.** Unmodded dialogue already paused. In iwd2r a Lemure attacked only after the conversation ended in both tests.

### Appearance

- **Equipment.** `#10` hid the equipped helmet. `#90` removed an equipped item's portrait icon. `#200` removed blur. `#2010` changed the fire/cold resistance icons. Resistances weren't tested.
- **Character colors.** Helmet and shield colors changed together under `#190` and `#191`, helmets alone under `#192` and `#193`, shields alone under `#194` and `#195`. In each pair the first option included magical gear and the second left it unchanged.
- **Animation and glow.** `#60` changed quarterstaff swing poses and `#160` changed the magic shield highlight in iwd2r. Frames in the original game didn't line up for comparison.
- **`#72` Baldur's Gate casting graphics.** Burning Hands showed white sparks instead of a green ring. The first installation omitted audio. A separate FFmpeg retry produced 48 WAV files.

</details>

<details>
<summary>IWD2 NPC Project v7 · 5 configurations</summary>

- **`#0` Joinable NPCs.** With a custom leader and five imported companions, Sir Nord's scene played at Targos Docks. The unmodded solo run lacked the scene. The six-person party kept one sword, one ring and one Sir Roederic journal entry after reload and return. Nikosh and Jaemal spoke at the inn (AR1104). The exchange didn't immediately repeat after reload. Later banters and romances remain untested.
- **Female gnome mage avatars.** Compared with `#0` alone, adding `#1` (female elf mage) or `#3` (male dwarf mage, game default) changed Peony's avatar. `#2` (female halfling thief) matched Peony's existing avatar but changed a new female gnome wizard player character. The player avatar wasn't checked for the other choices.
- **`#4` NWN-style portraits.** All five imported companions had different portraits on Mac. Windows checks sampled Peony.

</details>

## How we tested

- **Installation.** WeiDU 251.00 on Apple silicon installed each choice on a fresh copy of English GOG Icewind Dale II Complete 2.01 with IWD2EE off. We tested the NPC base alone, then each optional component separately with the base. After the audio retry, 96 installs finished without warnings and eight with warnings. We didn't test Windows or Linux installers in this batch.
- **Builds.** We tested iwd2r `ffab632f3` on Apple silicon, Windows x64 and Linux x86-64, with the original GOG x86 game as the Windows reference. Mac follow-ups used `f5f0efb2e` for 35 configurations and three further checks, and `a1fc649ba` for the crashes and controls only.
- **Comparisons.** We used unmodded controls, scripted input, prepared saves, console grants and accelerated travel. Detailed Windows comparisons ran under emulation on Windows 11 on Arm. The Windows Deep Gnome and 120-arrow comparisons came from earlier tests. Some checks measured only text, graphics or saved values. A reload could precede the action or use another character.
- **Additional runs.** Both engines ran on native Windows 11 on Intel, and iwd2r ran headless on Ubuntu 26.04.1 x86-64 under WSL2. All three runs used the same 104 Mac-prepared configurations. Each reached gameplay and saved in all 104, with 102 reloads at the intended point. Only `#2390` and `#2400` needed an earlier level-five reload. Linux matched selected Windows x64 reload fields and reproduced all three crashes, including the separate Tower Shield purchase. These totals don't establish identical behavior in every case.

The 104 configurations above covered one mod at a time. That batch didn't test full campaigns or rendering on physical GPUs.

## Combined mod testing

**For stacks of 120 arrows, use Tweaks Anthology `#3083` without Ease of Use `#1` (Infinite Stacking).** With Ease first, WeiDU skipped `#3083`. With Tweaks first, both installed but Ease overrode the 120-arrow limit.

Both orders merged 121 arrows into one stack in all four environments. Only iwd2r on Windows x64 and Linux x86-64 was tested with 10,000 arrows. Both orders gave 9,999 + 1.

Tested the same 22 cases in four environments. WeiDU 251 installed the mods on fresh copies of English GOG Complete 2.01 on macOS, using the FFmpeg workaround above. Windows and Linux used the same data without running installers. All iwd2r runs in this batch used `fa537ac9a` with IWD2EE off.

| Game | Environment | Result |
| --- | --- | --- |
| iwd2r | macOS on Apple silicon (arm64) | 22/22 checks passed |
| iwd2r | Windows 11 on Intel (x64) | 22/22 checks passed |
| iwd2r | Ubuntu x86-64 under WSL 2 | 22/22 checks passed |
| Original GOG 2.01 (x86) | Emulated on Windows 11 Arm in Parallels | 22/22 checks passed |

Each check covered saving and reloading one configuration and verifying the applicable effects listed below. The count excludes timed combat and the extra arrow stack limit tests.

### Install orders

- **12 pair orders.** Tested each pair in both directions.
  - Ease of Use `#6` with Bonus Merchant `#0`, Tweaks Anthology `#3083` or IWD2 NPC Project `#0`
  - Bonus Merchant `#0` with Tweaks Anthology `#3083` or IWD2 NPC Project `#0`
  - Tweaks Anthology `#3083` with IWD2 NPC Project `#0`
- **Two four-mod orders.**
  1. IWD2 NPC Project `#0` → Bonus Merchant `#0` → Ease of Use `#6` → Tweaks Anthology `#3083`
  2. Ease of Use `#6` → Bonus Merchant `#0` → IWD2 NPC Project `#0` → Tweaks Anthology `#3083`
- **Two overlap orders.** Ease of Use `#1` and Tweaks Anthology `#3083` in both directions.
- **Six controls.** The unmodded game and each of the five components alone.

### What survived reload

The checks below matched the original game wherever the component applied. Both four-mod orders retained all four effects together.

- **XP and arrows.** The Deep Gnome fighter kept 9,000 XP with Ease `#6` (5,000 unmodded). Without Ease `#1`, Tweaks `#3083` split 121 arrows into 120 + 1, compared with 40 + 40 + 40 + 1 unmodded.
- **Shop.** In all nine Merchant cases, The Equalizer stayed equipped and Ribald no longer offered it. Starting gold varied, but the purchase cost 250,204 GP each time.
- **Companions.** All nine NPC cases kept five companions, one sword and one ring from Sir Nord, and one Sir Roederic journal entry. Nikosh and Jaemal spoke at the inn with the party together. The exchange didn't immediately repeat after quickload.

On Windows and Linux, iwd2r also completed 21 follow-ups and three stack limit checks per platform. Console commands supplied gold and arrows and moved the party. Timed combat ran only in iwd2r, and kill counts varied even in the controls. These results cover only the listed choices and orders.

## Installed by the launcher

On Linux x86-64 (WSL2) the launcher, run without its window, built the 16 orders above, twelve pairs, two with four mods and two that overlap, on the original game. WeiDU listed every part that was asked for, in order, with one exception: Tweaks `#3083` after Ease `#1` was left out by the mod, as above. With the first four-mod order on the Enhanced Edition, Ease `#6` left itself out because of the chosen parts of the Enhanced Edition; the other three were installed. The two that overlap were built on the Enhanced Edition too, with the same outcome as on the original game. This checked the installation.

Two games built by the launcher were played further, headless and driven by a script: the original game with Merchant `#0`, NPC `#0`, Ease `#6` and Tweaks `#3083`, and the Enhanced Edition with Merchant `#0` and a small test mod. Each went through the first fight, a rest at the inn, Ribald's shop, a save, a load, the journey from Targos to Shaengarne Ford, a second area there and another rest, and ended normally. The same tour without mods differed only by what the mods add. The Equalizer, the gold and the arrows were right after the load.

Two things showed up. Sir Nord of the NPC mod says the names of items: the mod uses fixed text numbers that belong to its author's own `dialog.tlk`. And the Enhanced Edition printed one line, `[ASSERT FAILED] Not in Async THREAD`, once per session, with and without mods and without a visible effect. The two games with overlapping orders were only built, not played.

## Seven more WeiDU mods

Tested 50 configurations on fresh copies of English GOG 2.01 (48 single-mod setups and two installation orders for the same pair). WeiDU 251 on macOS recorded 48 installs, including one with no file changes. Of these, 47 reached gameplay and reloaded at least once without editing the installed data. That count includes basic save checks and the missing character below.

| Mod | Status | Result |
| --- | --- | --- |
| [Undead Targos v6](https://weidu.org/iwd2.html) | New reply worked | With `#0` and Diplomacy 0, choosing the third reply to Reig earned a mace at INT 11 and a mace plus leather armour at INT 12. At INT 12, talking again after reload didn't repeat the gift or journal entry. Skeletons replaced warehouse goblins. A forced Torak encounter with `#1` had five more creatures than usual. |
| [Almateria's IWD2 Fixpack v7](https://github.com/Spellhold-Studios/Almateria-IWD2-Fixpack/releases/tag/v7) | Missing character | In these tests, Phaen's random loot with `#0` included `11STAFPI` instead of the usual `00STAF01`. The staff stayed in the pack after reload and a return visit. With `#1` alone, Ubchug Babblemug was in the area file but missing from `AR6600` in both games at normal difficulty, even after reload and a return visit. |
| [Better IWD Pregen v9.3](https://github.com/D2-mods/Better-IWD-Pregen/releases/tag/v9.3) | Weapon Sack worked | With `#81`, a bow taken from the sack stayed in the pack after reload. The sack allows withdrawals only, as described. With `#50`, one Animate Dead summon blocked saving in a prepared game (see below). |
| [KC IWD2 ModPack v1](https://www.krcgames.com/mods/kciwd2-modpack) (readme 1.03) | Equipment checked | `#1` added five items. The 9 GP Fur Cloak stayed equipped after reload. With `#4`, the Tower Shield gave AC 15 instead of 13. Also equipped items from `#0`, `#2`, `#3` and `#5`. Cold protection and the exact regeneration rate remain unverified. |
| [Infinity Collection Portrait Pack v2](https://github.com/Gibberlings3/Infinity_Collection_Portrait_Pack/releases/tag/v2) | Portraits persisted | A small and large portrait pair survived reload with each of `#100`, `#200`, `#300` and `#400`. Extra `#400` portraits were only counted. |
| [1pp v4.2.1](https://github.com/SpellholdStudios/1pp/releases/tag/v4.2.1) | Two initial installs stopped | `#112` alone rolled back 437 files after failing to find `cdff4a1.bam`. The 3D support check stopped `#114` with exit code 0, no files changed and no component installed. `#101` with `#102` changed palette files, but individual colours weren't checked. `#113` changed how leather armour looked in the inventory. |
| [Icewind Dale Graphical Overhaul v1.1](https://github.com/Spellhold-Studios/Icewind-Dale-Graphical-Overhaul/releases/tag/v1%2C1) (installer reports v1.0) | First area failed to load | Native Mac WeiDU installed `#0` with colon-separated paths. iwd2r couldn't open `data:goAR1000.bif`. Replacing colons with backslashes in 43 new `CHITIN.KEY` paths let a diagnostic copy reach the docks and reload. At night, Windows and Linux both reloaded that copy at 9 HP. Later combat outcomes differed. |

**Both shop orders worked.** With Pregen `#81` and KC `#1` in either order, Deirdre at Gallaway Trading Depot sold both the Fur Cloak (9 GP) and Worn Garment (3 GP). Both purchases survived reload. Reopening the shop showed three of four cloaks left and unlimited garments.

<details>
<summary>More checks from the 29 single-mod Pregen configurations</summary>

- **Scripts and shops.** `#10` installed three scripts. Adding `#9999`, `#10000` or `#10001` assigned the chosen script to a new character. AI behaviour wasn't tested. GOG already included the bonus pack, so `#40` changed no files. With the bonus flag forced on for both checks, Nym sold the Avarine Decanter with `#40` as in the unmodded game. `#41` removed it.
- **Inventory.** `#80` gave a fighter a sword and bow. Bags opened and persisted with `#90–92`. Sample pairs stacked manually and stayed merged with `#110–113`. Bag and stack limits weren't tested.
- **Animate Dead.** In a prepared Mac save, a level 17 wizard already had −7/17 HP before casting. With `#50`, the game refused a save after a Festering Drowned Dead appeared. Two delayed casts each summoned a 184 HP Apocalyptic Boneguard instead and allowed a save and reload. The first Mac casts with `#51` and with no mod each summoned an 88 HP Greater Boneguard. These samples don't establish summon probabilities.
- **Burning Hands.** The spell left Hedron at 37/37 HP with `#140`, `#141`, `#144` and `#145`, versus 36/37 with `#142`, `#143`, `#146` or no mod. Stun effects weren't measured.
- **Character creation.** `#170–173` allowed lawful good for a bard. `#174` and the unmodded game disabled it. Only the selection screen was checked for bards. Reloads used a fighter.

</details>

**Initial batch.** Tested iwd2r `4d1b2353f` with IWD2EE and HD off on macOS arm64, Windows x64 and Ubuntu x86-64 under WSL 2. Windows and Linux used the Mac-prepared data. The 99 selected scripted runs per system included unmodded controls and the diagnostic copy. Each system had 87 verified reloads, 10 observations without a save request, one refused save and one failed area load.

In the initial 15 comparison runs, the original GOG x86 game in Parallels on Windows 11 Arm matched selected checks for Reig, the warehouse, Phaen, Ubchug, the Weapon Sack and the shop orders.

**Separate original GOG follow-ups.** These checks are outside the initial totals.

- **Almateria `#1`.** At normal difficulty, Ubchug appeared and stayed after reload only when a test copy changed both his difficulty mask and expiry. Neither change alone worked.
- **Graphical Overhaul `#0`.** The original game asked for a CD with the Mac-generated `CHITIN.KEY`. A diagnostic copy with only the 43 path separators changed reached the docks, saved and reloaded.
- **Pregen `#50`.** The original game refused to save after one Animate Dead summon. The creature's identity and the reason for the refusal remain unconfirmed.

**Separate Mac follow-ups.** Another 45 runs covered selected cases on `4d1b2353f`, `3ab53e5e4` and `7a65d7a6c`.

- **1pp.** Installing `#101` → `#107` → `#112` worked on Mac without patching the executable. A fighter given a thief animation showed the new sprite after reload. Enabling 3D acceleration in a test copy let `#114` register, but it's an IWD2 placeholder and changed no game data.
- **Pregen.** The Festering Drowned Dead's aura (`SPIN992`) blocked saving even when the creature was spawned in unmodded iwd2r. With `#50` and a wizard at 83/83 HP, saving stayed blocked while the summon lived. Removing just the summon allowed saving and reloading.
- **Graphical Overhaul.** Mac WeiDU also wrote a colon in a test archive path without this mod. Changing just one original archive path to use a colon reproduced the load failure in iwd2r.

Tests used assisted travel, spawned creatures, quest flags, gold and prepared saves. They didn't cover full campaigns, executable patches, Windows or Linux installers, audio or rendering on physical GPUs.

## Ogg sounds

A mod's sounds may be Ogg Vorbis files that are named `.wav`, as the Enhanced Editions of the other games take them: for lines of dialogue (the sound of a text in `dialog.tlk`) and for every other sound, but not for music. One or two channels, any sample rate; they need about an eighth of the room of a plain WAV. This works from iwd2r 0.1.3 on. The original program is silent for them.

## Portraits for speaking creatures

iwd2r shows the portrait of whoever speaks in the dialogue window. A mod only has to:

1. put the picture in `override`, as an uncompressed BMP with 24 or 8 bits per pixel. Any size up to 2048x2048 works, and it's scaled to fit with its shape kept. The space is about 91x147 at 1x, so 169x266 or 210x330 fills it. At larger interface scales the extra detail is visible;
2. write the picture's name (without `.BMP`, at most 8 letters) at offset `0x3C` of the creature file (the large portrait). Offset `0x34` (the small portrait) is used when there is no large one.

Without a name, or without a file of that name, the HD pack's picture of that creature is shown (`portraits/*_T.BMP` in the pack, listed in its `speakers.txt`), so a mod's choice always wins. Without either, the window looks as in the original. Creatures already in a saved game keep the names they had when it was saved; the HD pack's pictures show for them too.
