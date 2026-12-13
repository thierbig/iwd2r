# Survey: issue #203 scope 1 — read-only evidence to oracle (rules math)

2026-12-03 · `bartschneider` lane (Windows oracle runner on the rig) · issue #203

Area sixteen closed the porting backlog, so area seventeen is verification: rows whose evidence is
`kind: read-only` ("checked against the disassembly") become `kind: oracle` when a runner case drives
both the original and ours. Per the issue, scope 1 is the rules math and tables — the maintainer's
"about 70 rows by name" — and scope 2 (other classes, emulated) is GLM's `docs/survey-203-emu*.md`.

## What was surveyed

Every `kind: read-only` evidence row at `origin/main` `10a1f29d` whose function belongs to one of the
eight scope-1 classes: **148 rows** — exactly the 70 outside `CGameSprite` (the maintainer's count)
plus `CGameSprite`'s 78, of which only the rules calculations are scope 1 and the rest are scope 2.

Each row was decided by reading, in this order: its `docs/evidence/<ADDR>.md` (the porter's Notes
record what the function reads and writes), our body in `src/`, and the case contract
(`oracle/runner/registry.h`, `compare.h`, `tables.cpp`, `rules.cpp`, `ai.cpp`, `items.cpp`).
The decisive question is always the fixture: can a case build the original's input from hand — zeroed
blocks from its `operator new`, fields seeded, 2DA text laid into its `C2DArray` layout, engine
singletons pointed at hand-built blocks, callees hooked — and compare an honest result? Rows that need
a live area, live sprite shares, resources, TLK text, rendering, sound, files or threads cannot.

## Summary


| Class | read-only rows | CASEABLE | NEEDS-STATE | SKIP |
|---|---:|---:|---:|---:|
| CRuleTables | 8 | 4 | 3 | 1 |
| CDerivedStats | 3 | 3 | 0 | 0 |
| CTimerWorld | 1 | 0 | 1 | 0 |
| CInfGame | 32 | 5 | 27 | 0 |
| CAIObjectType | 4 | 2 | 1 | 1 |
| CItem | 7 | 3 | 3 | 1 |
| CStore | 15 | 10 | 4 | 1 |
| CGameSprite | 78 | 9 | 9 | 60 |
| **Total** | **148** | **36** | **48** | **64** |

## Batches

One PR per batch: the case file(s), the flipped evidence, and the rig run in the PR body.
A batch is listed in the order it will be opened.

| # | Case file | Rows | Notes |
|---|---|---|---|
| 1 | `oracle/cases/rule_tables.cpp` (extend) | 0x544BF0, 0x5457F0, 0x545890, 0x545DD0 + flip 0x543770 | evidence-only flip: the `rule_tables-543770` case already exists and passes (8 inputs) |
| 2 | `oracle/cases/rules.cpp` (extend) | 0x445330, 0x445E40, 0x4478C0 | reuses the file's 0xE58-block / ctor 0x443B30 recipe |
| 3 | `oracle/cases/inf_game.cpp` (new) | 0x45B610, 0x5BDBA0, 0x5F6800, 0x5AF540 | zeroed `CInfGame` fixtures; 0x5AF540 needs the MFC `CPtrList` + zeroed handler |
| 4 | `oracle/cases/combat.cpp` + `items.cpp` (extend) | 0x763200, 0x71E760, 0x71CEA0, 0x71CC90 | feat prerequisites, magic resistance, weapon specialization, per-hand damage bonus |
| 5 | `oracle/cases/spell_list.cpp` (extend) | 0x7256B0, 0x727720 | domain-spell membership, memorised-spell lookup |
| 6 | `oracle/cases/ai.cpp` (extend) | 0x40AFE0, 0x40D450 | `OfType` alignment masks from #197, `Read` spec parser |
| 7 | `oracle/cases/rules.cpp` (extend) | 0x764520, 0x764590, 0x764310 | sprite level/race rules; 0x764310 has a sign-extension finding (below) |
| 8 | `oracle/cases/item_ctors.cpp` (new) | 0x4E7900, 0x4E7B60, 0x4E7E90 | the three item constructors: use-count roll, randomize, lore/flag bits |
| 9 | `oracle/cases/store_rules.cpp` (new) | 0x54B0E0, 0x54BDC0, 0x54CA80, 0x54C080 | store ctor, sell price, acceptability, item lookup |
| 10 | `oracle/cases/store_lists.cpp` (new) | 0x54C1D0, 0x54C230, 0x54C460, 0x54C5B0, 0x54C5F0, 0x54C770 | add/remove item and bag entries |
| 3b | `oracle/cases/inf_game.cpp` (extend) | 0x5CAAD0 | deferred: the exe reads the four spell lists through `g_pBaldurChitin`'s game, ours through `this` — the only in-tree call shape passes the game, so the case pins the normal call and the qualification difference is reported for a decision |



## Rows by class


### CRuleTables (8)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x543770 | `CRuleTables::GetMaxDruidShapeshifts` | SKIP | Already pinned by `ORACLE_CASE("rule_tables-543770")` in `oracle/cases/rule_tables.cpp`; only the evidence flip (`kind: oracle`, `oracle_case: rule_tables-543770`) remains. |
| 0x544500 | `CRuleTables::GetScriptDescription` | NEEDS-STATE | Two `CTlkTable::Fetch` calls and a TLK-token assignment into the global token map: the runner has no TLK text, and the original would assign CStrings that live in its snapshot-era `.data`. |
| 0x544BF0 | `CRuleTables::GetStartingReputation` | CASEABLE | Direct REPSTART 2DA read at +0xB80 through the label-based `GetAt(VALUE, alignment)`: both sides can be handed the same synthesized table, and the nine alignment cases are the sweep. |
| 0x5457F0 | `CRuleTables::GetSoundReverbMix` | CASEABLE | Two hand-buildable tables (channel col 2 × reverb col 4) through atof to a rounded float; the whole branch structure is the two out-of-range checks. |
| 0x545890 | `CRuleTables::GetSoundEnvironment` | CASEABLE | Reverb-table rows + three atof cells + one CAIIdList lookup that a zeroed/empty list answers NULL; the wrap by the reverb table's `m_nSizeY` is the row's fix, worth pinning. |
| 0x545DD0 | `CRuleTables::GetSkillDescription` | CASEABLE | Walks the SKILLS rows by CPoint lookups and sscanf; both tables are hand-buildable and the return is a plain DWORD, so the row search and the 0→-1 rule pin. |
| 0x5468B0 | `CRuleTables::CheckUseMagicDevice` | NEEDS-STATE | Needs a real CGameSprite with item slots, a CItem whose `Demand` goes through the resource manager, a CResSpell load, `rand()` and a sprite `FeedBack`; already a pending case in rule_tables.cpp. |
| 0x546B60 | `CRuleTables::sub_546B60` | NEEDS-STATE | Virtual `GetDerivedStats`/`GetAIType` through a live sprite plus equipment item demands and the three BAAT tables; no hand-built object can answer the vtable call at `*(*pSprite+0x10)`. |

### CDerivedStats (3)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x445330 | `CDerivedStats::operator=` | CASEABLE | Member-wise copy whose operand lists the original's own ctor (0x443B30) can construct: poison the source's scalars and the two 8-byte arrays, copy, compare by offset — the container half only runs empty. |
| 0x445E40 | `CDerivedStats::BonusInit` | CASEABLE | Field-reset probe: the original's ctor supplies the valid (empty) list sentinels the ~30 clears dereference; poison the scalar members and the +0x328/+0x378 arrays, call it, compare the cleared offsets. |
| 0x4478C0 | `CDerivedStats::SumSorcererWizardLevels` | CASEABLE | Pure: reads only m_classMask (+0x42) and the 11 level bytes (+0x47), no callees and no state, so a raw block pins the floor-of-1 and the BYTE return. |

### CTimerWorld (1)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x54F1D0 | `CTimerWorld::GetCurrentTimeString` | NEEDS-STATE | MONTHS/YEARS are fakeable but the body is eight `CTlkTable::Fetch` calls and eleven token-map assignments into global `CMapStringToString`s in `.data` — TLK data and the `.data`-CString-assignment hazard. |

### CInfGame (32) — rule lookups, not the session/game functions

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x45B610 | `CInfGame::sub_45B610` | CASEABLE | Two loads and a compare on `this` only: `return m_characters[n]` for `n < 6`, else the `INVALID_INDEX` .rdata dword 0x851878 (-1); a zeroed CInfGame block with `m_characters[]` seeded drives both arms, and the `nodec` row's own `## Listing` gives the exact bytes. |
| 0x59FB50 | `CInfGame::DestroyGame` | NEEDS-STATE | Tears down a whole live game: areas, stores, object array delete/clean, weather cancel, VRAM detach, TLK close, directory-list and critical-section teardown plus two `sub_59FA00` waits — nothing observable from a hand-built block, and it must run against a fully constructed engine. |
| 0x5A04B0 | `CInfGame::CachingRequirements` | NEEDS-STATE | Loads an ARE through the original's `CResHelper`/`CResRef` (KEY/BIF lookup, `GetResID`/`GetResFilePtr`, CD-drive classification) and the multiplayer walk needs a connection, the pre-existing in-tree FALSE stub `GetFileName` 0x78A0F0 and populated linkage rows — real install resources, not fixture data. |
| 0x5A0950 | `CInfGame::CacheResFileWithResource` | NEEDS-STATE | Mutates the static `CResCache` transfer record and calls `LoadCache`/`UnCache` on real WED BIF entries; on this CD-resident install the non-refcount arms would perform real cache copies (tests must never trigger), and the multiplayer arm again needs `GetFileName`/linkage rows. |
| 0x5A0F50 | `CInfGame::ImportCharacter` | NEEDS-STATE | Real CHR/RES resources through the resource manager (1018/1022 helpers, temporary keys, `Demand`), a CGameSprite constructed from the creature file, TLK-override user strings, party gold and the sounds directory list — 43 callees, none reachable from fixture data. |
| 0x5AC430 | `CInfGame::SaveGame` | NEEDS-STATE | Needs a whole game and writes files: disk-free-space checks (kernel32), progress-bar targets, per-area/per-store `Marshal` into the save folder, TLK override save/compress and the screenshot pass through SynchronousUpdate; only a fully populated CInfGame can reach any of it. |
| 0x5ADAE0 | `CInfGame::SelectToolbar` | NEEDS-STATE | Needs the live object-array share of the single selected sprite, the `CAIGroup` selection, the `CInfButtonArray` singleton and `CScreenWorld`'s active panel (container close) — screen/selection state. |
| 0x5AF160 | `CInfGame::SwapCharacters` | NEEDS-STATE | Swaps `m_characterPortraits` ids and refreshes their world-screen portrait tooltips through `GetDeny`/`FetchCommonStrings`/`GetNameRef` on live sprites, then posts a `CMessagePlaySound` to the live handler. |
| 0x5AF540 | `CInfGame::TakeFamiliarResRef` | CASEABLE | Level clamp, alignment grid fold, empty-pool default from `m_defaultFamiliarResRefs` and the seeded `m_familiarResRefs` list pop all read only `this` (`nodec` row: checked against the disassembly); `sResult` is written (`CString&`, not sret) and the message post needs only a zeroed handler block (target -1 → `GetShare` early-out). |
| 0x5B75C0 | `CInfGame::GetGroundPile` | NEEDS-STATE | Takes a sprite share from the live object array, dispatches virtual `GetArea`/`GetPos` on it, calls `CGameArea::GetGroundPile` on a real area and constructs a `CGameContainer` there when the pile is absent. |
| 0x5B7730 | `CInfGame::CanTakeContainerItem` | NEEDS-STATE | `GetDeny` of a container in the live object array plus `CGameContainer::GetItem`, then `CInfGame::InventoryInfoPersonal` over the looter's real personal-inventory grid (through `g_pBaldurChitin`'s game) — no hand-built container/looter answers either call. |
| 0x5BA080 | `CInfGame::CheckItemUsable` | NEEDS-STATE | The three `CItem` getters `Demand` the ITM resource and read its header (`pRes->m_pHeader`), so a hand-built CItem can only answer type 0 (the immediate-return arm); the class-mask/specialization matrix needs a real item resource (the sprite side, +0x962/+0x9C2, is hand-buildable). |
| 0x5BAD70 | `CInfGame::SwapItemPersonalInventory` | NEEDS-STATE | Live looter sprite + real CItem/CResRef items in the equipment array, bag `CStore` resources through `AddItemToBag`, `UpdatePersonalItemStatus` on the engine vtable, and the session round-trip/`CMessageSpriteEquipment`. |
| 0x5BB980 | `CInfGame::UseMagicOnGround` | NEEDS-STATE | Spell-casting path: game object, object array, caster/target sprites, three `CAIObjectType` locals and the message handler (evidence: "needs the game object, the object array and a sprite"). |
| 0x5BC450 | `CInfGame::UseMagicOnObject` | NEEDS-STATE | Needs a caster whose spell is already known/demanded plus a target share from the object array and the live message handler (evidence: "needs a caster with a demanded spell and the message handler"). |
| 0x5BD070 | `CInfGame::AddCharacterToParty` | NEEDS-STATE | Real sprite share (`GetDeny`, name, footstep channel, dead-state flags), the party arrays, `EnablePortrait`, and `CUIManager`/`CUIPanel::InvalidateRect` on the world screen. |
| 0x5BD530 | `CInfGame::ClearCharacterSlot` | NEEDS-STATE | A `m_characters` slot holding a live sprite id: `RemoveCharacterFromParty`, the party/ally `CPtrList` at +0x384C, `CVisibilityMap::RemoveCharacter` on the sprite's area and its virtual `GetArea`/`GetPos`. |
| 0x5BDBA0 | `CInfGame::sub_5BDBA0` | CASEABLE | Pure `this` arithmetic with no callees: stores `(SHORT)(a1*10)` to `m_nReputation` (+0x387A) and, when `a2`, clamps to 10..200 through the exe's three separate WORD stores — a zeroed CInfGame block per side and the field read-back is the whole fixture. |
| 0x5BE900 | `CInfGame::SynchronousUpdate` | NEEDS-STATE | Video/file pass: DDraw-mode brightness/gamma reset, area VRAM pool and FOGOWAR surfaces, `CScreenWorld::SaveScreen`, `PrintSurfaceToBmp` writing ICEWIND2.BMP/PORTRT*.BMP, and CopyFileA/DeleteFileA on the save folders — rendering + files. |
| 0x5C1160 | `CInfGame::RestParty` | NEEDS-STATE | Network flags (`CNetwork::m_bConnectionEstablished`/`m_bIsHost`, g_pChitin+0x1032/+0x1033), the world screen's `SetPendingRest`/`StartRestMultiplayerHost`/hard-pause, the handler (per-member CMessage101 announce) and `RestPartyPrivate`'s party. |
| 0x5C1350 | `CInfGame::RestPartyPrivate` | NEEDS-STATE | Party sprites in areas through `GetShare`, the visible area's `CheckRestEncounter` (rand rolls and spawning), `CTimerWorld::AddCurrentTime`, the heal/action/trigger messages and the group fade action — party, areas, clock and handler. |
| 0x5C1E30 | `CInfGame::CanRestParty` | NEEDS-STATE | Walks the party's live sprite shares: virtual `GetArea`/`GetPos` per member, area header flags/resref/dungeon bit, `CGameSprite::Animate`, `CanSaveGame` (save state), `AnySpriteIsDiseased` over the object array and the leader-permission byte in `g_pBaldurChitin`'s game. |
| 0x5C3240 | `CInfGame::GetImportCharacters` | NEEDS-STATE | Enumerates the Characters folder through kernel32 `FindFirstFileA`/`FindNextFileA`/`FindClose` and opens each .CHR — filesystem, no fixture. |
| 0x5C3790 | `CInfGame::ChangeBiography` | NEEDS-STATE | Sprite share for the biography slot, TLK-override `Fetch`/`Remove`/`AddUserEntry` on `g_pBaldurChitin+0x1D06`, the network announce (`SendBiographyToServer`/`AnnounceBiography`) and the character screen popup. |
| 0x5C4AD0 | `CInfGame::sub_5C4AD0` | NEEDS-STATE | The host's whole-party area transition: session state, auto-save (SaveGame), `LoadArea`, per-member/familiar sprite shares and area moves with `CMessageSpriteUpdate`, weather, progress bar and signals — 70 callees. |
| 0x5C7440 | `CInfGame::PutBackItem` | NEEDS-STATE | Looter sprite share plus its real equipment `m_items[]` (CItem flags need the ITM resource), the game's disposable list and a `CMessageSpriteEquipment` to the live handler. |
| 0x5C76B0 | `CInfGame::MultiplayerSetCharacterCreationLocation` | NEEDS-STATE | Six fixed-order character ids through the object array, each sprite's area/position and `CMultiplayerSettings::SetCharacterCreationLocation`; the row itself is a comment-only change (the exe's null-area share leak documented as a NOTE). |
| 0x5C8190 | `CInfGame::FindItemInStore` | NEEDS-STATE | Builds a real `CStore` from its STO resource and walks `GetNumItems`/`GetItemId`/`GetItem`; a session first demands the server store — resources and session. |
| 0x5C8C30 | `CInfGame::RemoveItemFromBag` | NEEDS-STATE | Real `CStore` STO resources, `RemoveItemExt` + store marshal to the temp dir, and the server-store demand/release/invalidate message machinery (only the disconnected path is test-covered; the client/session arms need a peer). |
| 0x5C9C90 | `CInfGame::ChangeStoreMarkup` | NEEDS-STATE | Even the single-player arm builds a real `CStore` from its resref and re-marshals it to the temp folder (STO resource + file write); the session arms add the server-store table and `CMessageStoreMarkup`/`CMessageStoreDemand` broadcasts. |
| 0x5CAAD0 | `CInfGame::GetSpellType` | CASEABLE | Four flat `CSpellResRefList`s checked in the exe's order (songs→3, shapeshifts→4, innate→2, spells→1) and 0 with a formatted-and-dropped CString; `nodec` row checked against the disassembly — lists are `{CResRef* pList; UINT count}` at +0x4BF8/+0x4C00/+0x4C08/+0x4C10, hand-buildable as CResRef arrays. |
| 0x5F6800 | `CInfGame::GetShapeshifts` | CASEABLE | One `lea eax,[ecx+0x4C10]`; the case compares `ret - this` against `offsetof(CInfGame, m_shapeshifts)` on both sides, which is exactly the wrong-member bug (`&m_innateSpells`) this row records as fixed. |

### CAIObjectType (4)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x40AFE0 | `CAIObjectType::OfType` | CASEABLE | Pure const member comparing two hand-buildable CAIObjectType blocks (enemy/ally axis, general/race/subrace/class/classmask/specific/gender, the partial alignment nibbles, instance and the space-stripped name); the only other inputs are the four static CAIObjectTypes in `.data`, which the runner restores. |
| 0x40CED0 | `CAIObjectType::sub_40CED0` | NEEDS-STATE | Resolves a cause id through a live CGameArea — GetNearest, GetAllInRangeBack, sub_46DAE0 on the area's object lists, plus the caller's vert-list vcall and CGameObjectArray shares — none of which a zeroed block can stand in for. |
| 0x40D050 | `CAIObjectType::sub_40D050` | SKIP | Already covered by tests/test_ai.cpp [ai][data] (the LOS arm resolves through it, including the NOONE early return at 0x40D062 and the post-fix NULL deref); the passing paths also need live object-array shares, so no oracle case is added. |
| 0x40D450 | `CAIObjectType::Read` | CASEABLE | Spec-string parser with no state: `_sscanf` (13 `%ld` + literal `[x.y.w.h]`, then `%d %d` after the quoted name), CAIUtil::ReadBetween, CRect::NormalizeRect, and only CAIObjectType field writes; pure input→output. |

### CItem (7)

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x4E7900 | `CItem::CItem(const CItem&)` | CASEABLE | Copies six fields then runs the whole resref pipeline (sub_4EA4A0 roll, sub_5463E0, no_drop, MISC07 roll, SetResRef, ability count, lore flag); with the prepared resource every written field compares. |
| 0x4E7B60 | `CItem::CItem(const CCreatureFileItem&)` | CASEABLE | Same pipeline from a plain CRE record, plus MakeUpper and the stackable-count clamp; input is 0x14 bytes of plain fields, so the copy ctor's fixture covers it. |
| 0x4E7E90 | `CItem::CItem(CResRef, WORD×3, int, DWORD)` | CASEABLE | Same pipeline from plain parameters; this is the ctor the store/removal rows and CRE unmarshal build and the one WSO diverged on twice — worth pinning. |
| 0x4E8180 | `CItem::~CItem` | SKIP | Its own stores are five field resets visible only to a use-after-free; the teardown that could differ (CSound array, ~CResHelper's CancelRequest/ReleaseResObject) is resource-manager state. |
| 0x4E8860 | `CItem::Equip` | NEEDS-STATE | Reads a live CGameSprite's CGameAnimation (and its animation types) and effect lists and adds decoded effects through the sprite's vtable — a case cannot build a sprite with an animation. |
| 0x4E8DF0 | `CItem::Unequip` | NEEDS-STATE | Same sprite/animation/effect-list dependency plus CGameEffectList::RemoveMatchingEffect and the world-timer gate in CInfGame. |
| 0x4EA580 | `CItem::sub_4EA580` | NEEDS-STATE | Writes the item's description into a live CUIControlTextDisplay through CBaldurEngine::UpdateText and fetches TLK strings — screen/TLK state, outside the contract. |

### CStore (15) — pricing and the list operations

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x54B0E0 | `CStore::CStore()` | CASEABLE | Straight line: zeroes the 0xE8 header, constructs the empty inventory list, zeroes the pointer/count/version block; a fill-byte ctor comparison pins it with no engine state. |
| 0x54B150 | `CStore::CStore(const CResRef&)` | NEEDS-STATE | Ends in SetResRef, which loads a .STO image through the resource manager (CResStore demand + directory list) — file access. |
| 0x54B1E0 | `CStore::~CStore` | SKIP | Only frees the inventory nodes and the three arrays; the observable is heap bookkeeping, and the arrays' ownership belongs to SetResRef's state a case cannot build. |
| 0x54B2A0 | `CStore::SetResRef` | NEEDS-STATE | Reads the whole .STO image from the resource manager and parses header/inventory/buy types/drinks/spells; needs resource and file state. |
| 0x54B9A0 | `CStore::Marshal` | NEEDS-STATE | Builds a correct .STO buffer but the observable — CRes::Write of that buffer through a CResStore — needs the resource manager (and a temp dir). |
| 0x54BDC0 | `CStore::GetItemSellValue` | CASEABLE | Pure pricing math over the header mark-downs + inventory list + CItem getters; zeroed store, hand-wired lines and prepared resources reach every branch, and nothing today pins it. |
| 0x54C080 | `CStore::GetItem` | CASEABLE | Copies one line into a CItem (resref, wear, flags, usage counts) and derives the identified/lore bits; a pre-seeded destination CItem keeps SetResRef a no-op, so both sides run resource-free. |
| 0x54C1D0 | `CStore::RemoveItemExt` | CASEABLE | Two guards and a store-type dispatch; driving both callees compares the return, the removed flag and the list left behind. |
| 0x54C230 | `CStore::RemoveItemFromStore` | CASEABLE | The most branch-heavy row here (index match, identification bit set before the compare, infinite supply, stack vs stock arithmetic, delete at zero) and pure list arithmetic once the internal CItem's resource is emulated. |
| 0x54C460 | `CStore::RemoveItemFromBag` | CASEABLE | Bag variant: stackable count decrement vs whole-line delete, and no identification-bit side effect — the pair with the store variant is exactly what the port has to get right. |
| 0x54C5B0 | `CStore::AddItemExt` | CASEABLE | Empty-resref guard and the bag/store dispatch, plus the fact that `storeFlags` is never read; cheap to add next to the two callees' cases. |
| 0x54C5F0 | `CStore::AddItemToBag` | CASEABLE | Line merge by resref + dynamic flags + count, max-stack clamp, capacity test at header+0x94, new-line append; result index and list compared. |
| 0x54C770 | `CStore::AddItemToStore` | CASEABLE | The sell path's merge/split arithmetic (infinite supply, stock++, type-set stock add, overflow with a carried remainder and a second split line); most ways to be wrong and has a WSO delta. |
| 0x54CA80 | `CStore::IsItemAcceptable` | CASEABLE | Bag-in-bag refusal plus the buy-type walk and `(~fileFlags >> 11) & 1`; a zeroed store, a buy-type array and a prepared CItem pin it in a handful of inputs. |
| 0x54CCB0 | `CStore::InvalidateStore` | NEEDS-STATE | Demands the store resource, compares its directory ID with the resolved temp dir and writes the 8-byte `STOOV9.0` header back through CRes::Write — resource and file state. |

### CGameSprite (78) — only the 9 rules calculations are scope 1

The scope-1 rows (rules calculations):

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x71CC90 | `CGameSprite::sub_71CC90` | CASEABLE | Pure derived-stat arithmetic at the tail of the stats recompute: weapon/off-hand damage bonus from wspec.2da rows plus the (dead in the shipping exe) style arms; reads only hand-seedable sprite fields and two CItems. |
| 0x71CEA0 | `CGameSprite::sub_71CEA0` | CASEABLE | One weapon's specialization damage bonus: item ability/launcher/proficiency resolution then a wspec.2da column-1 cell parsed with atol and added to m_DamageBonusRight/Left — table + item fixture is constructible. |
| 0x71E760 | `CGameSprite::sub_71E760` | CASEABLE | The level-diff magic-resistance tail (drow/svirfneblin gain 1% per level gained, BYTE level subtraction, lost level adds nothing) is pure field math with every class level zero; the eleven ApplyClassAbilities arms stay guards. |
| 0x7256B0 | `CGameSprite::sub_7256B0` | CASEABLE | Domain-spell membership lookup with the nLevel−1 end-level quirk: needs only the game's CSpellResRefList and the sprite's domain/innate lists, both hand-buildable. |
| 0x727720 | `CGameSprite::sub_727720` | CASEABLE | Spell list/level/class resolution for a memorised spell: reads the game's spell resref list, the sprite's per-class/domain lists and the spellcaster index tables; deterministic lookups, constructible lists. |
| 0x763200 | `CGameSprite::sub_763200` | CASEABLE | The feat prerequisite table (75 feats: ability scores, class-level thresholds, race/subrace gates, class-mask level sum, feat counters) is a pure boolean rules function over hand-seedable base/derived-stat fields (the case already drives it for blind fight). |
| 0x764310 | `CGameSprite::GetSkillCost` | CASEABLE | Rules math over SKILCOST.2DA cells (inline GetAt at 0x764371), the derived class levels (HasClass/GetClassLevel) and the base skill byte; fixture is a synthetic 11×16 table laid out as the original C2DArray plus zeroed game/chitin and a zeroed sprite. |
| 0x764520 | `CGameSprite::GetEffectiveCharacterLevel` | CASEABLE | Pure rules math: returns the byte derived level plus 0/1/2/3 by a race+subrace switch; three bytes read (race, subrace, level), no callees, no globals. |
| 0x764590 | `CGameSprite::GetRacialFavoredClass` | CASEABLE | Pure rules math: race/subrace/gender switch plus CDerivedStats::GetBestClass (0x447AD0) class-level scan and the gnome specialization 0x400 written through the out-parameter. |

Every other `CGameSprite` read-only row is scope 2 (GLM's emulation lane) or was judged not worth a case; listed so the sweep is complete:

| Address | Function | Verdict | Reason |
|---|---|---|---|
| 0x6F3B80 | `CGameSprite::sub_6F3B80` | NEEDS-STATE | Placement helper: writes the sprite's area/position then reads the live area's search/visibility maps, the game's options/portrait state and the network session; no zeroed-block fixture can stand in for them. |
| 0x6FB630 | `CGameSprite::AIUpdateFly` | SKIP | Scope 2: animation/movement (fly arc, CRT cos/sin, GetMoveScale) needing a live sprite and animation; the Catch2 [ai][data] test pins one tick of ours only. |
| 0x6FBAD0 | `CGameSprite::ChangeDirection` | SKIP | Scope 2: animation/movement turn gating against the world timer and the animation's move scale; needs a live sprite/animation, Catch2 covers the gate. |
| 0x7010A0 | `CGameSprite::CanSpeak` | SKIP | Scope 2 (dialog/sound gate): reads the animation object at +0x50F0, derived-state flags and live game/object-array state; no rules math. |
| 0x703700 | `CGameSprite::Render` | SKIP | Renderer (visibility/fade/dither/tint/animation blit); render lane = scope 2 (GLM emulation), not rules math. |
| 0x704D40 | `CGameSprite::RenderPortrait` | SKIP | Renderer (portrait panel, HP number colour thresholds, marker/selection borders); scope 2 render lane. |
| 0x706C80 | `CGameSprite::SetDirection` | SKIP | Scope 2 animation/turn driver: only computes the turn sense and half-turn skip on the sprite's direction/animation fields. |
| 0x707FB0 | `CGameSprite::SetTargetFly` | SKIP | Scope 2 movement/animation driver: fly target, GetMoveScale, SetSequence and position-old copy; already covered by the [ai][data] SetTargetFly test. |
| 0x708280 | `CGameSprite::StartSpriteEffect` | SKIP | Scope 2 animation/render: allocates the sprite-effect arrays and loads VEF/BAM resources through CVidCell/SetResRef; no standalone input/output pair. |
| 0x708FC0 | `CGameSprite::RenderDamageArrow` | SKIP | Renderer (off-screen damage locator arrow from the locator-feedback option, viewport bounds and `LOCATER.BAM`); scope 2 render lane. |
| 0x7093E0 | `CGameSprite::RenderSpriteEffect` | SKIP | Renderer (sprite FX splash/particle cells, clipping and blit flags); scope 2 render lane. |
| 0x709B60 | `CGameSprite::UpdateSpriteEffect` | SKIP | Scope 2 animation/render: steps the VEF sequence and particles (CalculateFxRect, CVidCell frames) against the sprite's visual-effect bits; covered by the [combat][data] blood-splash test. |
| 0x70AFD0 | `CGameSprite::Marshal` | SKIP | Save/load serialization of the area-creature record (allocates and zeroes its 0x110-byte block, clamps the position to the area; the marshalled CRE pointer lands at the record's +0x88): not rules math, and it reads the whole sprite; the `Unmarshal` twins are the trace/emu lane (they were just upgraded to `kind: trace (emu)`). |
| 0x70B2F0 | `CGameSprite::Marshal` | SKIP | Serialization of the entire CRE (7x9 spell lists, domain/innate/song/shape lists, equipment with loaded `CItem`s, effect lists, local variables): not rules math; needs a fully populated sprite, so no hand-built fixture is honest. |
| 0x70BEE0 | `CGameSprite::Marshal` | SKIP | Party-creature Marshal (writes the `iwd2r::MarshalPtr` handle in the packed 32-bit `m_creatureOffset`): serialization, needs a party sprite in a live game; not rules math. |
| 0x70C600 | `CGameSprite::Unmarshal` | NEEDS-STATE | Save/load (`Marshal`) stream: needs a saved party creature plus the rule tables/resources it re-creates; outside the rules-math scope and not constructible from a zeroed block. |
| 0x70CF90 | `CGameSprite::Unmarshal` | NEEDS-STATE | Save/load (`Marshal`) stream (the game/rule-table/resource/animation re-read arm): needs a saved creature and loaded resources; out of rules-math scope and unconstructible. |
| 0x719180 | `CGameSprite::ReadySpell(CString)` | SKIP | World-screen keymap spell readying (sole caller `CScreenWorld::OnKeyDown` 0x6894A5): needs a demanded `CSpell` (resource manager = file access, not allowed by the contract) and the button array; the caster-level clamp is inline glue, not a rules calculation. |
| 0x71B9C0 | `CGameSprite::AddSpecialAbility` | NEEDS-STATE | Walks the game's CSpellResRefList and CDimmKeyTable (key table and spell lists loaded from game data) to add innate spells; not constructible from hand-built zeroed blocks. |
| 0x71BC60 | `CGameSprite::RemoveSpecialAbility` | SKIP | Effect-driven removal of a song/shapeshift/innate entry (the `GetMasterSongLookup`/`GetShapeshifts`/`GetInnateSpells` ladder to a `CGameSpriteSpellList::Remove`, then `CheckQuickLists`): a spell-list mutation, not a scope-1 calculation; the 2DA lookups are separate `CInfGame` rows. |
| 0x71C0C0 | `CGameSprite::CheckStatsChange` | NEEDS-STATE | 3 KB derived-state recalculation (spell-list maxima, SPIN970, CON HP delta, ability save modifiers, XP cap/level-up, FeedBack) needing a fully populated character probe; its only caller range is still TODO in our tree, and Catch2's test_check_stats_change.cpp drives ours. |
| 0x71D310 | `CGameSprite::FindItemPersonal` | SKIP | Scope 2: equipment scan over real CItem resrefs; Catch2 covers the found and missing cases. |
| 0x71F480 | `CGameSprite::GetLightLevel` | SKIP | Scope 2: render/light (area tint, CVidMode global tint, day/night flags, luminance) needing an area and a video mode. |
| 0x71F860 | `CGameSprite::ApplyProjectileEffects` | SKIP | Scope 2: combat/effect action driven by real ITM ammunition and launcher abilities, dispatching into the message queue, the projectile's effect list and the area's sprite lists; Catch2 pins the trivial arms. |
| 0x71FC00 | `CGameSprite::SetModalState` | SKIP | Scope 2 modal-action driver: feats, the song list, a demanded spell, area object lists and the message handler (bard song targeting/effects) — no rules calculation to pin. |
| 0x722740 | `CGameSprite::DropItemFromBag` | SKIP | Scope 2: AI/item action needing real bag and item resources; the Catch2 action-9 data test covers the drop and no-match paths. |
| 0x722D50 | `CGameSprite::ApplyClassAbilities` | NEEDS-STATE | Class-ability rows keyed off class level and specialization, with the FA/GA/RA/AP arms needing the full rule-table, special-ability and spell-data stacks; the evidence records no oracle case for exactly that reason. |
| 0x7337D0 | `CGameSprite::ClearAI` | SKIP | Scope 2: AI state reset; the row was only realigned by git diff and the decompile is unchanged. |
| 0x734550 | `CGameSprite::HandleEffects` | NEEDS-STATE | Recomputes derived stats from the equipped/timed effect lists and touches the game, the active engine and the button array; needs live effect lists, not a hand-built block (tests/test_cre.cpp drives it). |
| 0x734720 | `CGameSprite::ComputeWaypoint` | SKIP | Scope 2: path/movement math over a live CPathSearch grid; not exercised in WSO and no deterministic waypoint fixture. |
| 0x7349A0 | `CGameSprite::FeedBack` | SKIP | Scope 2 (UI feedback): message-handler/world-screen path; Catch2 [combat][data] covers it, and only its FEEDBACK_ATTACKS compare changed in-tree. |
| 0x737990 | `CGameSprite::CheckReputation` | NEEDS-STATE | Rules math (saves, effective level, class shift), but the fall path needs a party member, the rule tables' full 2DA stack, RemoveInnateSpell's spell list, FeedBack's message queue, ProcessEffectList and portrait/network state; the in-tree [gam][data] test is the only honest driver. |
| 0x7446F0 | `CGameSprite::OneSwing` | SKIP | Combat-animation handler: picks the idle sequence and a random animation speed (speed 5 + `rand()%6` - 3, one draw) with the frame type from the animation vtable; animation lane = scope 2, not rules math. |
| 0x744C00 | `CGameSprite::RunAwayFrom` | SKIP | AI actions 29/184 (flee): three `rand()%200` sweeps with LOS, the 15th-call mirror point, `GetNearest`/`Swing` and the Sanctuary guard on a live share; scope 2. |
| 0x746480 | `CGameSprite::UseItem` | SKIP | Scope 2 AI-action driver: item-use handler needing a live sprite, shared target, equipment, area/path state and the message/game services. |
| 0x7473E0 | `CGameSprite::UseItemPoint` | SKIP | Scope 2 AI-action driver: ground-target item use (LOS, terrain table, area effect lists, messages); unmeasured WSO import. |
| 0x747F80 | `CGameSprite::RandomWalk` | SKIP | AI actions 85/130: `rand()` draws, the viewport/AI-rate gates, the search bitmap cost and the queued `MoveToPoint`/`Wait`/`Face` actions; scope 2. |
| 0x748CA0 | `CGameSprite::RandomWalkContinuous` | SKIP | AI action 200: random walk with the hunting-range box, `GetNearest` + live share and `GetCost` on the real search bitmap; scope 2. |
| 0x7496E0 | `CGameSprite::ProtectPoint` | SKIP | AI action 27 (combat): `ResolveTargetPoint`, `GetNearest`, return-path queuing and `Swing` over a live area/object array; scope 2. |
| 0x749FC0 | `CGameSprite::ProtectObject` | SKIP | AI action 87 (combat): weapon-ability scan, alignment-based attacker resolution with one `rand()` draw, `CountSquares`/`MoveToObject`/`Swing` on live shares; scope 2. |
| 0x74A7C0 | `CGameSprite::Follow` | SKIP | Scope 2: AI movement action over path temp lists and the LOS gate; unexercised in WSO and needs live path/search state. |
| 0x74C0D0 | `CGameSprite::LeaveArea` | SKIP | AI action 91 (world-map travel): needs a party, an area edge and the world screen (`StartWorldMap`, sounds, gather-your-party feedback); scope 2. |
| 0x74F6D0 | `CGameSprite::MoveGlobal` | SKIP | Area-movement handler (`CMessageMoveGlobal::Run`, `CMessageHandler::AsynchronousUpdate`): reads area resref/position/flags and calls `JumpToPoint`/`Unselect`/`RemoveFromArea`; scope 2. |
| 0x74F830 | `CGameSprite::SelectWeaponAbility` | SKIP | Scope 2 equipment/action driver: unequips/equips weapons, feeds back cursed items, tests InControl/session and posts CMessageSpriteEquipment; needs a live sprite item set, session and message handler, no rules math of its own. |
| 0x74FF10 | `CGameSprite::Help` | SKIP | AI action 17 (`ExecuteAction` call 0x729563): needs a populated area, the object array and the live `CMessageHandler` (`GetAllInRange` + queued `CMessageSetTrigger`s); AI-action lane = scope 2, not a rules calculation (covered in-tree by the `[ai][data]` data test). |
| 0x751CD0 | `CGameSprite::LeaveParty` | SKIP | AI action 21 (party bookkeeping): needs a live party, the area character count, the object array, network host portrait slots and the corpse timer; scope 2. |
| 0x7526D0 | `CGameSprite::RandomFly` | SKIP | AI action 100: three `rand()` draws per try, the area's `CInfinity` bounds, `JumpToPoint` and two queued `CAIAction`s; scope 2. |
| 0x7543B0 | `CGameSprite::StartDialog` | SKIP | Scope 2 dialog action: needs the world screen's dialog UI, a populated area with a DLG resource and a party member; covered by the [ai][data] StartDialog test. |
| 0x754D70 | `CGameSprite::DropItem(SHORT)` | SKIP | Scope 2: AI/item action needing real item resources and a ground-pile object share; Catch2 action and combat tests cover the paths. |
| 0x7555F0 | `CGameSprite::UseContainer` | SKIP | Scope 2 AI-action driver: configures/opens a container from the current action (UI, message triggers, familiars); unmeasured WSO import. |
| 0x756930 | `CGameSprite::sub_756930` | SKIP | Scope 2 animation/sound: reads the animation, item sounds and TLK names, drawing rands; covered by tests/test_combat.cpp. |
| 0x757540 | `CGameSprite::GiveItem` | SKIP | Scope 2: AI action needing sprites with items and the message handler; tests/test_combat.cpp and the read-only bag-miss test cover it. |
| 0x757720 | `CGameSprite::GiveEquipmentToParty` | SKIP | Scope 2: AI action 224 needing a live party, equipped CItems with real ITM flags and object-array shares; the Catch2 [ai][data] case covers it. |
| 0x7586E0 | `CGameSprite::PickPockets` | SKIP | AI action 25: live sprites, LOS, the shared object array, `CItem` copy/removal, random skill checks and feedback messages drive it; scope 2. |
| 0x759240 | `CGameSprite::RemoveTraps` | SKIP | AI action 28: the Disarm Trap check (`sub_763E40` + `rand()%20+1` vs the trap difficulty) is embedded in a handler that needs a live trap object, pathing, feedback/status messages and sound; scope 2 (kernel callee `sub_763E40` is its own row). |
| 0x75A4B0 | `CGameSprite::Berserk` | SKIP | Scope 2: AI action whose live arms call rand() and the area's GetNearest, so a capture cannot pin which arm ran; Catch2 covers the deterministic head. |
| 0x75B280 | `CGameSprite::EscapeArea` | SKIP | Scope 2: AI action needing a live area, animation, visibility/search maps and the object/message arrays; three Catch2 [ai][data] cases cover it. |
| 0x75BC70 | `CGameSprite::PickLock` | SKIP | AI action 145: the Open Lock check (`m_derivedStats.m_nSkills[10] * 7` vs the door/container lock difficulty) is only the middle of a handler that needs a live door/container, `IsVisibleToCaller`, pathing, `FeedBack`, sound and the message handler; scope 2 (the pure skill-modifier query `sub_763E40` 0x763E40 has its own evidence row and is the caseable kernel). |
| 0x75C980 | `CGameSprite::RemoveSpell` | SKIP | AI action 147: needs a live caster's spell lists plus `CInfGame::GetSpellType`'s SPELL-resource data before the four list removals; action lane = scope 2, not a rules calculation. |
| 0x75DFD0 | `CGameSprite::EquipMostDamagingMelee` | SKIP | Scope 2: AI action over real weapon items, weapon sets and the action bar; needs item data, not rules math. |
| 0x75E330 | `CGameSprite::sub_75E330` | SKIP | Scope 2 equip/action driver: scans the quiver slots, selects the best ammo, writes quick-weapon buttons and falls back to EquipMostDamagingMelee; needs items, quick lists and CGameSprite_CheckQuickLists. |
| 0x75E630 | `CGameSprite::StartStore` | SKIP | Scope 2 store action: opens the store UI off the current action's store resref; unmeasured WSO import. |
| 0x75E930 | `CGameSprite::sub_75E930` | SKIP | Dead/stub: the shipped exe implements it as `xor eax, eax; ret 4`, so every branch over its rank is dead; our body is the verbatim `return 0`. |
| 0x75EC50 | `CGameSprite::ChangeAnimation` | SKIP | Scope 2: builds a whole sprite from a CRE, joins it to the area and moves timed effects/messages through the live handlers — not a buffer the runner can build; Catch2 [ai][data] covers it. |
| 0x75F800 | `CGameSprite::SetAtOffset` | NEEDS-STATE | Its only non-trivial arm is the DEX mod that writes m_baseStats.m_DEXBase/m_derivedStats.m_nDEX and then calls ProcessEffectList (0x72DE60), which needs the sprite's effect lists, derived stats and the game to roll its saves; the remaining arms are plain field stores. |
| 0x761650 | `CGameSprite::sub_761650` | SKIP | Scope 2 polymorph re-equip sweep: clears the action's specific id and walks personal-inventory item sleeps (FindItemPersonal/Unequip/Equip); needs a live personal inventory and polymorph items. |
| 0x7624F0 | `CGameSprite::SpellHitEffect (export CGameAIBase_SpellHitEffect)` | SKIP | Scope 2 AI-action consequence (ExecuteAction 290/291 arms): decodes a projectile and posts the secondary-projectile message; already driven by tests/test_ai.cpp. |
| 0x766140 | `CGameSprite::JumpToArea` | SKIP | Movement/transition handler (`ExecuteAction`, and `CGameEffectJumpToArea::ApplyEffect` 0x4BED10): queues `CMessageMoveGlobal`/`CMoveListEntry` and needs a live area plus the game's limbo/move lists; scope 2. |
| 0x766380 | `CGameSprite::MoveOntoArea` | SKIP | Movement helper of `JumpToArea`/`CMoveList`: needs a loaded area, the search bitmap (`GetNearestOpenSquare`) and the variable hash, and queues `CMessageSpriteUpdate`; scope 2. |

## Findings and notes from the survey

Things the reading turned up that are not simply "flip the evidence":

- **0x543770 `CRuleTables::GetMaxDruidShapeshifts` — the case already exists and is green.** The
  `rule_tables-543770` case in `oracle/cases/rule_tables.cpp` passes on the rig (8 inputs, 0
  failures), and commit `df03cac2` made ours read row `nLevel - 1` (`GetAt(CPoint(0, nLevel - 1))`),
  which is the original's `m_pArray[sizeX * (nLevel - 1)]`; both sides read the same cell. The file's
  header comment still describes the 3x3 synthesized-table diagonal as a "mismatch finding", which is
  stale and will be corrected in batch 1. The evidence row is the only thing left: `kind: oracle`,
  `oracle_case: rule_tables-543770`.
- **0x764310 `CGameSprite::GetSkillCost` — a real divergence (signed vs unsigned skill byte).** At
  `0x7644EA` the exe does `movsx ecx, BYTE PTR [edi+eax+0x7B4]` before `cmp ecx,esi; jl`, i.e. it
  treats `m_baseStats.m_skills[i]` as a signed byte; our body compares it as an unsigned `BYTE`. For
  skill bytes 0x80-0xFF the two return different values. The case will sweep that range and fail
  there; the fix (sign-extend like the exe) goes in its own PR with the case as the regression test,
  and 0x764310's evidence is flipped there.
- **0x40AFE0 `CAIObjectType::OfType` — suspected case sensitivity.** The exe's name comparisons at
  `0x40B45F`/`0x40B559` go through `CompareStrings` 0x7E8182, which the tree's own asm notes identify
  as case-insensitive (`lstrcmpi`/`_stricmp`), while our body uses case-sensitive `CString`
  comparison. Batch 6 sweeps names differing only in case; if it disagrees, it is a finding, not a
  flip.
- **0x545DD0 `CRuleTables::GetSkillDescription` — possible divergence.** Ours reads uninitialized
  `DWORD id` (`src/CRuleTables.cpp:3428`, in `GetSkillId`) and `str` (`:3439`) when the `sscanf` fails;
  the original reuses its own `param_1` (the sought id). With an empty table the original's
  `param_1 == iVar4` guard also returns the default cell's number where ours returns -1. Batch 1's
  edges cover a non-numeric and a missing row; a mismatch is a finding.
- **0x5CAAD0 `CInfGame::GetSpellType` — qualification divergence.** The exe overwrites ecx with
  `g_pBaldurChitin->m_pObjectGame` and reads the four spell lists off that object, while
  `src/CInfGame.cpp` reads `this->m_spells/...`; every in-tree caller passes the game object, so no
  behaviour differs today, but it is not line-faithful. Deferred to batch 3b for a decision.
- **0x7256B0 (domain-spell membership) — input hazard.** `nLevel == 0` loops `0..0xFFFFFFFF` unless
  domain level 0 already holds the id; the case must use the found form, never that one.
- **0x71CC90 — fixture note.** The exe constructor never initializes `m_equipment.field_128`
  (sprite+0x4B00) and no writer is ported; the fixture seeds it on both sides.
- **Stale pending reason (fixed 2026-12-13).** `rules/dstats_ctor_zeroes_decrementing` said ours could
  not hold the `+0x328..+0x3C7` state until `CDerivedStats.h` declares the decrementing arrays; the
  area-15 layout fix declares `field_328[10]`/`field_378[10]` (`src/CDerivedStats.h:620-621`) and our
  ctor zeroes and empties them where the exe does (`src/CDerivedStats.cpp:21-24`, `:47-49`). The case's
  pending text now names the one thing actually missing — the ours-side half of the comparison — instead
  of a blocker that no longer exists (`oracle/cases/rules.cpp`, `docs/evidence/443B30.md`).
- **CItem getters without an evidence row.** `src/CItem.cpp` has early returns on `cResRef == ""` /
  `pRes == NULL` (lines 266, 823, 981, 1094, 1115, 1136) that no evidence row records — `#guess`-shaped
  port additions; the `GetItem` empty-id input in batch 9 tests the shape directly.
- **0x744C00 stale evidence (out of scope 1; fixed 2026-12-13).** `docs/evidence/744C00.md` had claimed
  the landed 0x760C50 port's cornered tail returns `ACTION_DONE`; commit `68329efd` fixed body, test and
  `760C50.md`, and `744C00.md` now records that fix instead of the deviation. Our body was correct all
  along — the note was the stale part.

## Not in this survey

- `CGameSprite`'s 60 non-rules rows (animation, render, AI actions, serialization, UI) and every
  non-rules class are scope 2 — GLM's emulation lane (`docs/survey-203-emu.md`, `-emu-2.md`).
- Rows already `kind: oracle/replay/trace` were not re-examined; this survey is only about upgrading
  `read-only`.
- No `src/` change is included here; findings will come as their own PRs with the case as the
  regression test.

