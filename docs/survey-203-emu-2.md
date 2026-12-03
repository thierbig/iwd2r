# Survey: issue #203 emu-lane tier-2 candidates (batch 2)

2026-12-02 · GLM lane (differential emulation, `tools/oracle.py emu`) · sibling of `docs/survey-203-emu-1.md`

Second `kind: read-only` sweep for issue #203: every row of
`~/.local/share/iwd2r/driver-scripts/emu-candidates-2.tsv` (279 tier-2 rows) got one
verdict, decided from the Ghidra decompile in `docs/evidence/<ADDR>.md` (fallback
`~/.local/share/iwd2r/ghidra-exports/decompile/<ADDR>.c`), with the open disassembly
(`parity-venv/bin/python -I tools/parity/annotate.py 0xADDR`) only where ambiguous.
Six parallel readers covered contiguous TSV slices; no row was left unclassified.

Verdict rubric:

- **EMU** — drivable under the case contract (inputs preseedable, callees hookable by
  map name or IAT stub; see `tools/emu/cases/c4029f0.py` / `c514ff0.py` for the shapes).
  Upgrades to `kind: trace` via `python3 tools/oracle.py emu ADDR --build --write-evidence`.
- **TRIVIAL** — EMU whose body is a constant return or single field load/store (≤ ~12
  bytes); these get bulk-cased. **None found in this batch** — nothing to bulk-case.
- **NEEDS-STATE** — needs engine singletons (g_game/chitin/screens), live
  CGameObjectArray GetShare, CNetwork, DDraw/DirectSound surfaces, parsed resources, or
  the TLK; not drivable under the harness.
- **SKIP** — dead/compiler-STL code, already covered by an engine test or an existing
  emu case (named in the reason), or sitting in the rules-math lane (bartschneider's
  eight classes: CRuleTables, CDerivedStats, CGameSprite, CInfGame, CAIObjectType,
  CItem, CStore, CTimerWorld) — those were left untouched.

## Summary

| verdict | rows |
|---|---|
| EMU (non-trivial) | 81 |
| TRIVIAL | 0 |
| NEEDS-STATE | 112 |
| SKIP | 86 |
| **total** | **279** |

EMU rows are grouped into **10 batches** (below), ordered by gameplay value: branchy
behavior first, plain getters/ctors last. Ten rows sit in bartschneider's lane and were
SKIPped untouched (nine tagged `bart's lane:` below, plus 0x45C290 whose PDB class is
CGameSprite); no EMU row touches his eight classes.

## Per-row verdicts (TSV order)

| address | name | verdict | reason |
|---|---|---|---|
| 0x587BD0 | FUN_00587bd0 | SKIP | engine test covers it: tests/test_action_bar.cpp calls sub_587BD0 |
| 0x57CE80 | FUN_0057ce80 | EMU | projectile dtor chain; base dtors hookable by map name |
| 0x57EAD0 | FUN_0057ead0 | EMU | projectile dtor chain (CVidPalette/Cell/CProjectile) |
| 0x70FCF0 | FUN_0070fcf0 | SKIP | needs game object array; tests/test_visual_projectiles.cpp drives RemoveFromArea |
| 0x710550 | FUN_00710550 | SKIP | evidence exemption: object array; covered by test_visual_projectiles |
| 0x56D9B0 | FUN_0056d9b0 | SKIP | needs object array; explosion class driven by test_visual_projectiles |
| 0x712310 | FUN_00712310 | SKIP | evidence exemption: object array; covered by test_visual_projectiles |
| 0x56ECF0 | FUN_0056ecf0 | SKIP | needs object array; explosion-pieces class driven by test_visual_projectiles |
| 0x564460 | CGameEffect_opcode_260_2 | SKIP | covered by tests/test_effects_iwd.cpp [effects] animation remove |
| 0x7C1D70 | CVidPolyEdgeCache::CVidPolyEdgeCache | EMU | ctor field/vtable init; InitializeCriticalSection is IAT stub |
| 0x576D40 | CalculateTurnUndeadFinalSourceRoll_Type1 | SKIP | bart's lane: CGameSprite (GetTurnUndeadLevel, CRuleTables callee) |
| 0x634B60 | CUIControlButtonInventoryHistoryImage::CUIControlButtonInventoryHistoryImage | EMU | button ctor; CResRef copy from rdata |
| 0x536F40 | CProjectile::CompressTime | SKIP | covered by tests/test_compress_time.cpp |
| 0x6A0DC0 | CMemINISection::~CMemINISection | EMU | dtor; empty-list preseed drivable, MFC helpers stubbable |
| 0x710000 | FUN_00710000 | SKIP | evidence: covered by test_visual_projectiles; ours empty body |
| 0x70F770 | FUN_0070f770 | SKIP | CGameChunk dtor twin of 710000; test_visual_projectiles deletes chunks |
| 0x54D130 | sub_54D130 | SKIP | bart's lane: CStore (plus CItem callees) |
| 0x5806C0 | CProjectileLightningBolt::CProjectileLightningBolt | EMU | projectile ctor; field writes, callees hookable by map |
| 0x50D660 | CMessageSpriteUpdate::sub_50D660 | EMU | pure string-compare helper; strcmp/CString CRT-stubbable |
| 0x77DCC0 | CUIControlButton77DCC0::CUIControlButton77DCC0 | NEEDS-STATE | CVidCell frame-size query plus InvalidateRect, video/UI state |
| 0x560140 | IcewindCGameEffectSummon::ResolveSourceSprite | NEEDS-STATE | live CGameObjectArray GetShare/ReleaseShare; exemption says no fixture |
| 0x5306F0 | FUN_005306f0 | NEEDS-STATE | g_game global chain, CSound, object-array delete |
| 0x66EF00 | CUIControlButtonSpellbookClassSelection::OnLButtonClick | NEEDS-STATE | CScreenSpellbook singleton SetClassIndex/UpdateMainPanel |
| 0x5EBC60 | CUIControlButtonCharacter5EBC60::CUIControlButtonCharacter5EBC60 | EMU | 3-state button ctor; CResRef copies from rdata |
| 0x436D40 | CBaldurMessage::OnReformPartyRequest | NEEDS-STATE | multiplayer globals, permissions, CScreenWorld reform |
| 0x595EB0 | FUN_00595eb0 | EMU | five feat checks on arg sprite; CGameSprite callees stubbed |
| 0x5F9580 | CUIControlScrollbarCharacter5F9410::OnPageUp | NEEDS-STATE | writes pCharacter global fields, UpdatePopupPanel |
| 0x5B9BA0 | CInfGame_CheckItemForClassAndKitUsability | SKIP | bart's lane: CInfGame |
| 0x509B80 | CMessage51::Run | NEEDS-STATE | GetDeny/ReleaseDeny global array, virtual on fetched sprite |
| 0x5F6BD0 | CUIControlScrollBarCharacterFeats::OnScroll | NEEDS-STATE | pCharacter global field write plus AdjustScrollBar |
| 0x5F9720 | CUIControlScrollbarCharacter5F9410::OnScroll | NEEDS-STATE | pCharacter global field write plus AdjustScrollBar |
| 0x435040 | CBaldurMessage::OnChapterAnnounceStatus | NEEDS-STATE | multiplayer chapter handler; test_network covers guards |
| 0x4CEBE0 | CGameTrigger::IsOver | NEEDS-STATE | g_game area fields, CAIGroup party leader, poly state |
| 0x5F9640 | CUIControlScrollbarCharacter5F9410::OnPageDown | NEEDS-STATE | pCharacter global field write plus AdjustScrollBar |
| 0x5704E0 | CProjectileArea_TargetEnemy | EMU | CAIObjectType stack build from arg virtual; callees stubbable |
| 0x5703F0 | FUN_005703f0 | EMU | twin of 5704E0; callees stubbable |
| 0x436F50 | CBaldurMessage::WeatherBroadcast | NEEDS-STATE | multiplayer globals plus CNetwork::SendSpecificMessage |
| 0x5EE3F0 | CUIControlScrollBarCharacterHatedRace::OnPageUp | NEEDS-STATE | pCharacter global 0x7f6 field write |
| 0x5EE4F0 | CUIControlScrollBarCharacterHatedRace::OnPageDown | NEEDS-STATE | pCharacter global 0x7f6 field write |
| 0x5778A0 | CProjectileSymbolOfDeath::CProjectileSymbolOfDeath | EMU | pure field-init ctor; base/string/flip callees hookable or CRT-stubbable |
| 0x5663F0 | CGameEffect_opcode_281_2 | SKIP | covered by tests/test_effects_iwd.cpp (needs loaded-area sprite) |
| 0x52E9F0 | CProjectileExplodingFlame::CProjectileExplodingFlame | NEEDS-STATE | derefs game singleton master bitmap at game+0x1C54 |
| 0x573160 | CProjectileHaltUndead::CProjectileHaltUndead | EMU | pure field-init ctor; callees hookable or CRT-stubbable |
| 0x573E90 | CProjectilePowerWordKill::CProjectilePowerWordKill | EMU | pure field-init ctor; callees hookable or CRT-stubbable |
| 0x572830 | CProjectileHoldAnimal::CProjectileHoldAnimal | EMU | pure field-init ctor; callees hookable or CRT-stubbable |
| 0x572B30 | CProjectileHoldMonster::CProjectileHoldMonster | EMU | pure field-init ctor; callees hookable or CRT-stubbable |
| 0x571930 | CProjectileCircleOfDeath::CProjectileCircleOfDeath | EMU | pure field-init ctor; callees hookable or CRT-stubbable |
| 0x4FE3D0 | CMessageEnterDialogMode::MarshalMessage | SKIP | covered by tests/test_message_dialog_store.cpp |
| 0x434D80 | CBaldurMessage::OnChapterRequestToServer | NEEDS-STATE | session globals plus chapter/world screen singletons; tests cover guards only |
| 0x4E28B0 | CUIControlTextDisplay::OnPageDown | SKIP | covered by tests/test_action_bar.cpp paging |
| 0x4E2A00 | CUIControlTextDisplay::OnPageUp | SKIP | covered by tests/test_action_bar.cpp paging |
| 0x447CD0 | FUN_00447cd0 | SKIP | MSVC std::set/shared-nil CRT internals |
| 0x5114D0 | CMessageVisualEffect::Run | NEEDS-STATE | needs standing game and sprite share state; no test drives Run |
| 0x5007F0 | CMessageFireProjectile_Run | NEEDS-STATE | needs object array plus live network session globals |
| 0x42DF50 | CBaldurMessage::DemandCharacterSlotUpdate | SKIP | covered by tests/test_network.cpp |
| 0x4CB820 | CGameText::SetPositionInView | NEEDS-STATE | game singleton viewport plus font/frame virtuals |
| 0x571170 | CProjectileAcidStorm::CProjectileAcidStorm | EMU | pure field-init ctor; callees hookable or CRT-stubbable |
| 0x573460 | CProjectileIceStorm::CProjectileIceStorm | EMU | pure field-init ctor; callees hookable or CRT-stubbable |
| 0x43B7E0 | CBaldurMessage::CanResolveDeleteAreaPoll | NEEDS-STATE | chitin session/host seats plus party share globals |
| 0x5D1890 | CInfinity::SetDawn | SKIP | covered by tests/test_vid.cpp dawn/dusk |
| 0x5D1A40 | CInfinity::SetDusk | SKIP | covered by tests/test_vid.cpp dawn/dusk |
| 0x4CFA60 | FUN_004cfa60 | SKIP | CGameTrigger::Render; covered by tests/test_creature_render.cpp |
| 0x574140 | CProjectileProduceFire::CProjectileProduceFire | EMU | pure field-init ctor; callees hookable or CRT-stubbable |
| 0x6C6320 | CGameAnimationTypeCharacter::ChangeDirection | SKIP | covered by tests/test_gam.cpp (needs helmet sprite) |
| 0x506000 | CMessageSetDialogWait::MarshalMessage | SKIP | covered by tests/test_message_set_dialog.cpp |
| 0x5959A0 | FUN_005959a0 | EMU | disabled-button index; leader/share callees hookable or stubbable |
| 0x4A4FC0 | CGameEffect_CompareTo | EMU | pure fourteen-field compare; CResRef/strcmp callees stubbable |
| 0x593D70 | CAIAction::CAIAction | EMU | field-init ctor; CAIObjectType/CString callees hookable or CRT |
| 0x45F6D0 | CGameAIBase::MoveCursor | EMU | pure scroll math; infinity via this+0x12 chain; GetCursorPos IAT |
| 0x52B6B0 | FUN_0052b6b0 | EMU | pure FX-rect geometry; CVidCell getters hooked, SetRect IAT |
| 0x42ABA0 | CBaldurMessage::OnResourceSuggest | NEEDS-STATE | GetObjectGame plus LoadArea; tests pin guards only |
| 0x57BBC0 | IcewindCProjectileScorcher::InitializeOffsets | NEEDS-STATE | writes static vector globals; MSVC vector internals |
| 0x55B1B0 | IcewindCProjectileWallTargetMap::GatherTargets | NEEDS-STATE | needs live CGameArea object array via GetAllInPoly |
| 0x42ADF0 | CBaldurMessage::OnResourceRequest | NEEDS-STATE | GetObjectGame, LoadArea, CInfGame temp-dir writes; guards-only tests |
| 0x45C290 | CGameAIBase::sub_45C290 | SKIP | case 281/305 arm tests pin it; PDB class CGameSprite (bart's lane) |
| 0x780C00 | CUtil::UtilAssert | NEEDS-STATE | ends process; chitin singleton virtual call |
| 0x566BA0 | CGameEffect_opcode_292_2 | NEEDS-STATE | needs message-handler singleton and live sprite |
| 0x5F8C10 | CUIControlCharacterHotArea778ED0::OnHotAreaClick | NEEDS-STATE | character-screen customize state singletons |
| 0x572080 | FUN_00572080 | SKIP | two-line SetTravelAnimation; covered by tests/test_visual_projectiles.cpp |
| 0x7BF7D0 | CVidPalette::SetRange | NEEDS-STATE | demands master palette bitmap resource |
| 0x432BA0 | CBaldurMessage::OnCharacterPartyOrderReply | NEEDS-STATE | world-screen singleton branch; tests drive guards only |
| 0x594170 | FUN_00594170 | EMU | state field preseedable; GetDeny/leader callees hookable |
| 0x447B60 | RedBlackTree_ConstructFromInit | SKIP | MSVC std::map red-black internals with shared nil |
| 0x5EF9E0 | FUN_005ef9e0 | SKIP | covered by tests/test_ui_misc.cpp [uimisc][character] |
| 0x5EFAA0 | FUN_005efaa0 | SKIP | covered by tests/test_ui_misc.cpp [uimisc][character] |
| 0x5EF920 | FUN_005ef920 | SKIP | covered by tests/test_ui_misc.cpp [uimisc][character] |
| 0x5960E0 | CGameSprite_UpdateTempSelectedWeaponSet | SKIP | bart's lane: CGameSprite |
| 0x5F88D0 | CUIControlButtonCharacterSkillsHotArea::OnHotAreaClick | NEEDS-STATE | UI hot-area handler on engine screen singletons |
| 0x5F6830 | CUIControlButtonCharacterFeatsHotArea::OnHotAreaClick | NEEDS-STATE | UI hot-area handler on engine screen singletons |
| 0x55D2E0 | FUN_0055d2e0 | SKIP | covered by tests/test_visual_projectiles.cpp |
| 0x5886A0 | CGameSprite_B3AUTO_005886a0 | SKIP | bart's lane: CGameSprite |
| 0x5884B0 | FUN_005884b0 | NEEDS-STATE | g_pBaldurChitin GetDeny needs real party sprites |
| 0x588760 | FUN_00588760 | NEEDS-STATE | same singleton/deny state as 0x5884B0 |
| 0x56E580 | FUN_0056e580 | SKIP | covered by tests/test_visual_projectiles.cpp |
| 0x7CCB20 | CVidBitmap::BltBmp8To24 | SKIP | covered by tests/test_vid.cpp |
| 0x5366F0 | FUN_005366f0 | SKIP | covered by tests/test_visual_projectiles.cpp |
| 0x57E490 | CProjectileSpellHit_Construct | EMU | projectile ctor; field stores, allocation hookable |
| 0x43DC40 | CBaldurMessage::OnDemandCharacterUpdate | SKIP | covered by tests/test_message_character_update.cpp |
| 0x466910 | CGameAIBase::LeaveAreaLUAPanic | SKIP | covered by tests/test_ai.cpp case-189 |
| 0x43DE50 | CBaldurMessage::OnCharacterUpdate | SKIP | covered by tests/test_message_character_update.cpp |
| 0x435360 | CBaldurMessage::SendMapWorldCancelRequestToServer | SKIP | covered by tests/test_network.cpp |
| 0x4324E0 | CBaldurMessage::OnCharacterPartyOrderRequest | SKIP | covered by tests/test_network.cpp |
| 0x7AE010 | CVidCell::IsEndOfSequence | SKIP | covered by tests/test_vid.cpp synthetic BAM |
| 0x62D0B0 | FUN_0062d0b0 | SKIP | covered by tests/test_screens_items.cpp |
| 0x7B1520 | CVidMosaic::BltMos8To16 | NEEDS-STATE | CVidPalette::Realize plus CResMosaic resource access |
| 0x7CC9D0 | CVidMosaic::BltMos8To32 | NEEDS-STATE | CVidPalette::Realize plus CResMosaic resource access |
| 0x7CC880 | CVidMosaic::BltMos8To24 | NEEDS-STATE | CVidPalette::Realize plus CResMosaic resource access |
| 0x5581B0 | CSnowStorm::GenerateFlakes | SKIP | covered by tests/test_ui_misc.cpp weather test |
| 0x557C30 | CRainStorm::GenerateDrops | SKIP | covered by tests/test_ui_misc.cpp weather test |
| 0x5820B0 | CProjectileWallOfMoonlight::OnArrival | SKIP | covered by tests/test_wall_projectile.cpp |
| 0x55D690 | FUN_0055d690 | SKIP | covered by tests/test_visual_projectiles.cpp |
| 0x4337D0 | CBaldurMessage::KickOutWaitingForSignal | NEEDS-STATE | needs real CNetwork session; kicks real players |
| 0x43EA70 | CBaldurProjector::~CBaldurProjector | NEEDS-STATE | Bink close plus DirectDraw critical-section teardown |
| 0x4A71B0 | CGameEffectColorLightSolid::ApplyEffect | SKIP | covered by tests/test_effects.cpp [effects][data] |
| 0x4A7000 | CGameEffectColorTintSolid::ApplyEffect | SKIP | covered by tests/test_effects.cpp [effects][data] |
| 0x733050 | CGameSprite_AddEffect | SKIP | bart's lane: CGameSprite |
| 0x4B7770 | CGameEffect_opcode_96_2 | NEEDS-STATE | needs live CGameSprite/CDerivedStats; no covering test |
| 0x573AF0 | CProjectileInsectPlague::CProjectileInsectPlague | EMU | projectile ctor; string assigns plus sub_586A90 hookable |
| 0x5957C0 | FUN_005957c0 | NEEDS-STATE | render path: engine singleton plus vtable draw call |
| 0x557FC0 | CSnowStorm::AsynchronousUpdate | SKIP | covered by tests/test_ui_misc.cpp weather test |
| 0x573600 | CProjectileFieryCloud::CProjectileFieryCloud | EMU | projectile ctor; string assigns plus sub_586A90 hookable |
| 0x430720 | CBaldurMessage::ObjectControlSuggestion | SKIP | covered by tests/test_network.cpp |
| 0x7B0490 | CVidCell::BltBackGroundToFx | NEEDS-STATE | DirectDraw FX-surface blit; needs vidmode singleton |
| 0x4B1700 | CGameEffect_opcode_41_2 | SKIP | covered by tests/test_visual_projectiles.cpp [visualprojectile] |
| 0x48C310 | CGameEffect::CGameEffect | EMU | effect ctor; pure field init from args/ITEM_EFFECT buffer |
| 0x7B06E0 | CVidCell::BltFromFX | NEEDS-STATE | DirectDraw FX-surface blit; needs vidmode singleton |
| 0x4B2F10 | CGameEffect_opcode_55_2 | SKIP | covered by tests/test_effects.cpp [effects][data] |
| 0x4CFF70 | CGameSprite_B3AUTO_004cff70 | EMU | really CGameTrigger::Marshal into caller record; callees hookable |
| 0x4282C0 | CBaldurEngine::OnLeftPanelButtonClick | NEEDS-STATE | engine screen singletons plus vtable dispatch, StartSinglePlayer |
| 0x6E7DF0 | CGameAnimationTypeMonsterIcewind::SetSequence | SKIP | covered by tests/test_combat.cpp |
| 0x405A10 | CAIGroup::GetFormationFaces | NEEDS-STATE | GetShare/ReleaseShare need the live CGameObjectArray singleton |
| 0x57F760 | CProjectileWhirlwind::~CProjectileWhirlwind | EMU | scalar dtor; sound/map callees hookable; sibling dtors emu'd |
| 0x4B4BD0 | CGameEffect_opcode_68_2 | NEEDS-STATE | unsummon ApplyEffect; needs sprite, area, summon-limit singleton |
| 0x634390 | FUN_00634390 | EMU | UI control member teardown; all callees hookable |
| 0x5783E0 | FUN_005783e0 | EMU | projectile member teardown; callees hookable |
| 0x7C0CF0 | CVidPolyEdgeCache::~CVidPolyEdgeCache | EMU | critical sections stubbable IAT; list walk drivable |
| 0x4A08C0 | IcewindCGameEffectProtectionFromEvil::Copy | EMU | Copy family; new+ctor+CopyFromBase; precedent cases |
| 0x4A09B0 | IcewindCGameEffectApplyEffectsList::Copy | EMU | Copy family; precedent cases |
| 0x4A0B90 | IcewindCGameEffectNausea::Copy | EMU | Copy family; precedent cases |
| 0x49FC90 | IcewindCGameEffectSuppressHPDisplay::Copy | EMU | Copy family; precedent cases |
| 0x4A0AA0 | IcewindCGameEffectArmorOfFaith::Copy | EMU | Copy family; precedent cases |
| 0x49FB90 | IcewindCGameEffectVitriolicSphere::Copy | EMU | Copy family; extra arg 1; precedent cases |
| 0x567450 | IcewindCGameEffectHopelessness::ApplyEffect | NEEDS-STATE | sprite flag writes; CInfGame portrait singleton |
| 0x51E9B0 | FUN_0051e9b0 | EMU | CProjectile base dtor; effect-list teardown hookable |
| 0x588300 | FUN_00588300 | NEEDS-STATE | needs selected party sprite; g_game chain GetShare |
| 0x49D8A0 | CGameEffectDisguise::Copy | EMU | Copy family plus one field copy |
| 0x495AD0 | CGameEffectAnimationChange::Copy | EMU | Copy family plus field_18C copy |
| 0x571A60 | CProjectileCircleOfDeath::sub_571A60 | SKIP | covered by tests/test_visual_projectiles.cpp |
| 0x632CE0 | CUIControlScrollBarInventoryGround::OnPageUp | NEEDS-STATE | inventory screen globals and control walk |
| 0x7B0B20 | CVidMosaic::~CVidMosaic | EMU | resource-manager callees hookable; statics zero-init deterministic |
| 0x632C10 | CUIControlScrollBarInventoryGround::OnPageDown | NEEDS-STATE | mirror of OnPageUp; screen globals |
| 0x531BE0 | CProjectileAxe::CProjectileAxe | EMU | projectile ctor family; callees hookable |
| 0x531DF0 | CProjectileSpear::CProjectileSpear | EMU | projectile ctor family |
| 0x580B30 | CProjectileLightningBolt::Fire | NEEDS-STATE | reads g_pBaldurChitin game objectArray chain |
| 0x531360 | CProjectileBolt::CProjectileBolt | EMU | projectile ctor family |
| 0x531790 | CProjectileDart::CProjectileDart | EMU | projectile ctor family |
| 0x531570 | CProjectileBoulder::CProjectileBoulder | EMU | projectile ctor family |
| 0x595C80 | FUN_00595c80 | NEEDS-STATE | g_game chain; GetShare live object; exemption says party sprite |
| 0x5466F0 | CInfGame_B3AUTO_005466f0 | SKIP | bart's lane: CRuleTables; tracking test exists |
| 0x430C50 | CBaldurMessage::ObjectControl | SKIP | covered by tests/test_ui_misc.cpp |
| 0x595D60 | FUN_00595d60 | NEEDS-STATE | g_game chain; GetShare; group spell check |
| 0x436DF0 | CBaldurMessage::SendReformPartyAnnounceStatus | SKIP | covered by tests/test_network.cpp wire-byte pins |
| 0x5F6EA0 | CUIControlButtonCharacterFeatsPlusMinus::OnLButtonDown | NEEDS-STATE | UI handler; g_pBaldurChitin chain; screen UpdateHelp |
| 0x5F84E0 | CUIControlButtonCharacterSkillsPlusMinus::OnLButtonDown | NEEDS-STATE | UI handler; same singleton chain |
| 0x43BA50 | CBaldurMessage::MultiplayerSynchRequest | NEEDS-STATE | chitin session globals; real network send |
| 0x577590 | CProjectileBigBoulder::CProjectileBigBoulder | EMU | projectile ctor family; callees hookable |
| 0x431020 | CBaldurMessage::OnObjectControlStatus | SKIP | covered by tests/test_message_object.cpp |
| 0x54E980 | CTiledObject::SetNewResWED | NEEDS-STATE | needs parsed CResWED resource |
| 0x52CCE0 | CProjectileExploding::CProjectileExploding | EMU | projectile ctor family; callees hookable |
| 0x5601E0 | CGameEffect_opcode_233_2 | SKIP | covered by tests/test_effects_iwd.cpp |
| 0x55D810 | FUN_0055d810 | SKIP | covered by tests/test_visual_projectiles.cpp |
| 0x43B380 | CBaldurMessage::OnDeleteAreaResult | SKIP | covered by tests/test_network.cpp |
| 0x4A5AB0 | CGameEffect_opcode_3_9 | SKIP | covered by effects-core Catch2 berserk test |
| 0x45D560 | CGameAIBase::GetReaction | SKIP | covered by tests/test_ai.cpp Reaction trio |
| 0x529490 | CProjectile_Construct | EMU | pure field-init ctor; callees hookable |
| 0x57F210 | CProjectile85133C::CProjectile85133C | EMU | memberless leaf ctor; sibling 57E1B0 emu'd |
| 0x529CE0 | CProjectile84DAD4::CProjectile84DAD4 | EMU | inlined base ctor; drivable store list |
| 0x530790 | FUN_00530790 | EMU | inlined base ctor; drivable store list |
| 0x7625F0 | FUN_007625f0 | SKIP | bart's lane: CGameSprite; covered by tests/test_ai.cpp |
| 0x7AF060 | CVidCell::Render | NEEDS-STATE | chitin depth global; surface blits; virtual frame |
| 0x4FC390 | CMessageDisplayText::UnmarshalMessage | EMU | classic wire decode; zero global reads despite msg test |
| 0x5EC420 | CUIControlButtonCharacter5EBC60::Render | NEEDS-STATE | renders character icon via screen singleton and master palette |
| 0x436860 | CBaldurMessage::OnMovieRequestToServer | NEEDS-STATE | session guards plus screen singletons; test drives guards only |
| 0x4369E0 | CBaldurMessage::MovieAnnounceStatus | NEEDS-STATE | sends via CNetwork::SendSpecificMessage |
| 0x4313E0 | CBaldurMessage::OnObjectDelete | NEEDS-STATE | remote array walk plus GetDeny/Delete/ReleaseDeny |
| 0x56AC20 | CGameEffect_opcode_434_2 | SKIP | covered by tests/test_effects_iwd.cpp |
| 0x4AB370 | FUN_004ab370 | NEEDS-STATE | damage-type names fetched from TLK |
| 0x5EE930 | CUIControlButtonCharacterHatedRaceSelection::OnLButtonClick | NEEDS-STATE | character screen singleton and panel state |
| 0x50B9A0 | CMessageSpriteEquipment::UnmarshalMessage | SKIP | covered by tests/test_message_sprite_update.cpp round trip |
| 0x710330 | FUN_00710330 | SKIP | covered by tests/test_visual_projectiles.cpp cloud piece |
| 0x4FB800 | CMessageContainerItems::UnmarshalMessage | SKIP | covered by tests/test_message_container.cpp round trip |
| 0x62D4B0 | CUIControlButtonItemSlot_TimerAsynchronousUpdate | NEEDS-STATE | pInventory singleton plus CVidCell frame state |
| 0x7BF150 | CVidPalette::Realize | NEEDS-STATE | palette realize touches DDraw/surfaces |
| 0x52F9E0 | CProjectileSkullTrap::AIUpdate | NEEDS-STATE | g_game gate, sparkle new, audio, object array delete |
| 0x56EA90 | FUN_0056ea90 | SKIP | covered by tests/test_visual_projectiles.cpp Fireball |
| 0x70FA90 | FUN_0070fa90 | SKIP | covered by tests/test_visual_projectiles.cpp chunk |
| 0x431CA0 | CBaldurMessage::SwapItemReply | NEEDS-STATE | marshal then network send wrapper |
| 0x5EDAB0 | CUIControlButtonCharacterAbilitiesPlusMinus::OnLButtonDown | NEEDS-STATE | character screen singleton and control siblings |
| 0x5EDD50 | CUIControlButtonCharacterAbilitiesPlusMinus::AdjustValue | NEEDS-STATE | screen singleton, deny bytes, point pool global |
| 0x46E130 | CGameArea_0046e130 | NEEDS-STATE | live sprite-list walk, g_game gate, effect queueing |
| 0x6C5FB0 | CGameAnimationTypeCharacter::CalculateFxRect | SKIP | covered by tests/test_sprite_actions.cpp |
| 0x4808A0 | CGameContainer::Marshal | EMU | record built from this fields; callees hookable/stubbable |
| 0x51C330 | FUN_0051c330 | SKIP | covered by tests/test_visual_projectiles.cpp particle path |
| 0x633CA0 | CUIControlEditInventoryRequesterAmount::KillFocus | NEEDS-STATE | pInventory singleton and requester panel update |
| 0x4361D0 | CBaldurMessage::OnMapWorldRevealArea | NEEDS-STATE | session guard plus world map singleton mutation |
| 0x5F8B50 | CUIControlButtonCharacterInformationFolder::OnLButtonClick | NEEDS-STATE | screen singleton, panel/control lookups, UpdateMainPanel |
| 0x65F350 | CUIControlButtonSavePopupDone::CUIControlButtonSavePopupDone | EMU | field init and SetText; TLK Fetch stubbable |
| 0x530010 | CProjectile84DE94::Fire | SKIP | covered by tests/test_visual_projectiles.cpp searing light |
| 0x530300 | FUN_00530300 | SKIP | covered by tests/test_visual_projectiles.cpp SPBOOM |
| 0x568930 | IcewindCGameEffectArmorOfFaith::ApplyEffect | NEEDS-STATE | SpellStates_Set, portrait updates, TLK display string |
| 0x711CB0 | FUN_00711cb0 | SKIP | covered by tests/test_visual_projectiles.cpp |
| 0x5300E0 | FUN_005300e0 | NEEDS-STATE | palette range set from master bitmap singleton; untested |
| 0x4DAA10 | CUIControlEditMultiLine::GetText | SKIP | covered by tests/test_action_bar.cpp |
| 0x43B680 | CBaldurMessage::DeleteArea | NEEDS-STATE | live arm needs loaded area and world screen; test guards only |
| 0x56B240 | CGameEffect_opcode_447_2 | SKIP | covered by tests/test_effects_iwd.cpp |
| 0x681690 | CUIControlButtonStoreStoreItem::OnRButtonClick | NEEDS-STATE | store screen singleton, critical section, SummonPopup |
| 0x4E3E70 | CUIControlTextDisplay::GetItem | SKIP | covered by tests/test_action_bar.cpp |
| 0x588570 | CGameSprite_sub_588570 | SKIP | bart's lane: CGameSprite |
| 0x43B080 | CBaldurMessage::OnDeleteAreaPoll | NEEDS-STATE | yes arm needs loaded area and vote send |
| 0x59ADD0 | CGameRemoteObjectArray::~CGameRemoteObjectArray | SKIP | covered by engine-shutdown tests and test_message_object.cpp buckets |
| 0x5170F0 | FUN_005170f0 | NEEDS-STATE | needs global object array, sprites and effect lists |
| 0x52E230 | CProjectileExplodingWeapon::CProjectileExplodingWeapon | NEEDS-STATE | palette range from master bitmap singleton |
| 0x43DD20 | CBaldurMessage::SendCharacterUpdate | NEEDS-STATE | marshal then CNetwork::SendSpecificMessage wrapper |
| 0x576BA0 | CProjectileDBFireball::AIUpdate | NEEDS-STATE | OnArrival and GetAllInRange walk live area |
| 0x6813C0 | CUIControlButtonStoreStoreItem::OnLButtonClick | SKIP | covered by tests/test_screens_items.cpp |
| 0x57C510 | IcewindCProjectileChainLightning::IcewindCProjectileChainLightning | EMU | field init; base ctor and set internals hookable/stubbable |
| 0x54E830 | CTiledObject::Initialize | NEEDS-STATE | needs parsed CResWED resource |
| 0x558310 | CSnowStorm::Render | SKIP | covered by tests/test_creature_render.cpp |
| 0x511BA0 | CMessage84::UnmarshalMessage | SKIP | covered by tests/test_network.cpp round trip |
| 0x5117F0 | CMessage83::UnmarshalMessage | SKIP | covered by tests/test_network.cpp round trip |
| 0x634430 | CUIControlButtonInventoryAbilitiesAbility::Render | NEEDS-STATE | render reads party/sprite ability state via engine globals |
| 0x5779A0 | CProjectileSymbolOfDeath::ApplyToTargets | NEEDS-STATE | effect delivery needs live area/projectile state |
| 0x436050 | CBaldurMessage::SendMapWorldRevealArea | NEEDS-STATE | network send through network singleton state |
| 0x573FC0 | CProjectilePowerWordKill::ApplyToTargets | NEEDS-STATE | effect delivery needs live area/projectile state |
| 0x56A5A0 | CGameEffect_opcode_429_2 | NEEDS-STATE | opcode effect needs live target/game state |
| 0x508BA0 | CMessageStartTextScreen::UnmarshalMessage | EMU | wire decode into this fields; Find stubbable |
| 0x505DC0 | CMessageSetDialogResRef::UnmarshalMessage | EMU | wire decode into this fields; Find stubbable |
| 0x439FB0 | CBaldurMessage::AnnounceJournalEntryChange | NEEDS-STATE | network announce through network singleton state |
| 0x4B8E70 | CGameEffect_opcode_143_2 | NEEDS-STATE | opcode effect needs live target/game state |
| 0x439A80 | CBaldurMessage::AnnounceJournalUserEntry | NEEDS-STATE | network announce through network singleton state |
| 0x65E9B0 | CUIControlButtonSaveScreenShot::Render | NEEDS-STATE | screenshot render touches primary surface and file output |
| 0x508320 | CMessageSetPath::UnmarshalMessage | EMU | wire decode, new LONG[] CRT; Find stubbable |
| 0x503CB0 | CMessage112::UnmarshalMessage | EMU | wire decode into this fields; Find stubbable |
| 0x511640 | CMessage83::MarshalMessage | EMU | pair via stubbed GetShare; CString temps; block writes |
| 0x5089E0 | CMessageStartTextScreen::MarshalMessage | EMU | pair via stubbed GetShare; CString temps; block writes |
| 0x5119E0 | CMessage84::MarshalMessage | EMU | pair via stubbed GetShare; CString temps; block writes |
| 0x505C00 | CMessageSetDialogResRef::MarshalMessage | EMU | pair via stubbed GetShare; CString temps; block writes |
| 0x77B530 | CUIControlButtonActionbar_Render | NEEDS-STATE | renders actionbar from engine button/sprite globals |
| 0x4FB060 | CMessageContainerAddItem::UnmarshalMessage | EMU | owning class not bart's lane; CItem callees hookable |
| 0x436690 | CBaldurMessage::SendMovieRequestToServer | NEEDS-STATE | network send; exemption: 13 of 24 assertions fail on stubs |
| 0x5073C0 | CMessageSetLastAttacker::UnmarshalMessage | EMU | wire decode into this fields; Find stubbable |
| 0x5079B0 | CMessageSetLastObject::UnmarshalMessage | EMU | wire decode into this fields; Find stubbable |
| 0x4022E0 | CResCHR::Parse | EMU | version-gated field parse; CString temps stubbable |
| 0x5EE000 | CUIControlButtonCharacterAbilitiesHotArea::OnHotAreaClick | NEEDS-STATE | click handler reads character/party engine state |
| 0x43A5C0 | CBaldurMessage::AnnounceAreaMapNote | NEEDS-STATE | network announce through network singleton state |
| 0x657D80 | CUIControlButtonOptionsRadio::OnLButtonClick | NEEDS-STATE | drives sibling controls and option stores via globals |
| 0x46D140 | CGameArea::GetAllInRange | NEEDS-STATE | area sprite-list walk needs live area |
| 0x46D590 | CGameArea::GetAllInRangeBack | NEEDS-STATE | area sprite-list walk needs live area |
| 0x45C030 | CGameAIBase_GetTargetShareAIType | NEEDS-STATE | target-chain GetShare walk needs real sprites |
| 0x42DCF0 | CBaldurMessage::BroadcastUpdateCharacterSlot | NEEDS-STATE | network broadcast through network singleton state |
| 0x45BDD0 | CGameAIBase_GetTargetShareType | NEEDS-STATE | target-chain GetShare walk needs real sprites |
| 0x52F760 | CProjectileSkullTrap::Explode | EMU | no exe globals; sound/chunk callees stubbed; rand CRT |
| 0x70F800 | FUN_0070f800 | NEEDS-STATE | chitin time-stop globals and area search/height state |
| 0x710090 | FUN_00710090 | NEEDS-STATE | same family: time-stop gate and area state |
| 0x56FAF0 | CProjectile_AIUpdate | NEEDS-STATE | time-stop guard and area object lists |
| 0x4319C0 | CBaldurMessage::OnSwapItemRequest | NEEDS-STATE | blocking gate; swap arms need live party/item arrays |
| 0x7AD520 | CVidCell::GetCurrentCenterPoint | EMU | BAM bytes preseeded; Demand stubbed; GetFrame mapped |
| 0x7AD800 | CVidCell::GetCurrentFrameSize | EMU | BAM bytes preseeded; Demand stubbed; GetFrame mapped |
| 0x77FF50 | CResCellHeader::Parse | EMU | synthetic BAM bytes; outputs are written this fields |
| 0x578ED0 | CProjectileSingleTarget_UpdateBasedOnTargetPoint | EMU | GetDeny stubbed c512830-style; rand CRT; this-field math |
| 0x46D7E0 | CGameArea::GetAllInPoly | NEEDS-STATE | area list walk, GetShare plus virtual dispatches |
| 0x588CB0 | FUN_00588cb0 | EMU | pGame gate setup-writable; GetDeny stubbed; block writes |
| 0x507640 | CMessageSetLastObject::MarshalMessage | EMU | stubbed share; CString temps; block writes only |
| 0x507050 | CMessageSetLastAttacker::MarshalMessage | EMU | stubbed share; CString temps; block writes only |
| 0x7D1EE0 | preloadBuffers | NEEDS-STATE | DirectSound buffer lock plus module music globals |
| 0x437950 | CBaldurMessage::OnLeaveAreaLuaRequestToServer | NEEDS-STATE | session guard; sprite feedback; live area transition |
| 0x50D290 | CMessageSpriteUpdate::UnmarshalMessage | EMU | mask-driven wire decode; Find stubbed; new CRT |
| 0x56E650 | FUN_0056e650 | NEEDS-STATE | area search-map LOS walk plus time-stop game state |
| 0x42D860 | CBaldurMessage::UpdateDemandCharacters | NEEDS-STATE | network wait loop needs live session and object array |

## TRIVIAL rows

None. No row in this batch decompiles to a constant return or a single field
load/store, so there is nothing to bulk-case; every EMU row below goes through a
normal per-address case.

## EMU batches (81 rows, 10 batches, gameplay-value order)

| # | theme | rows | members |
|---|---|---|---|
| B1 | projectile targeting / party-state behavior | 8 | 0x5704E0 CProjectileArea_TargetEnemy · 0x5703F0 (twin) · 0x52F760 CProjectileSkullTrap::Explode · 0x578ED0 SingleTarget_UpdateBasedOnTargetPoint · 0x588CB0 · 0x595EB0 five-feat checks · 0x594170 · 0x5959A0 |
| B2 | geometry / AI / compare helpers | 6 | 0x45F6D0 CGameAIBase::MoveCursor · 0x52B6B0 FX-rect geometry · 0x4A4FC0 CGameEffect_CompareTo · 0x593D70 CAIAction::CAIAction · 0x50D660 · 0x6A0DC0 CMemINISection dtor |
| B3 | projectile ctors — ammo & bolts | 9 | 0x531BE0 Axe · 0x531DF0 Spear · 0x531360 Bolt · 0x531790 Dart · 0x531570 Boulder · 0x577590 BigBoulder · 0x52CCE0 Exploding · 0x5806C0 LightningBolt · 0x57C510 ChainLightning |
| B4 | projectile ctors — storms & clouds | 9 | 0x571170 AcidStorm · 0x573460 IceStorm · 0x574140 ProduceFire · 0x571930 CircleOfDeath · 0x573160 HaltUndead · 0x573AF0 InsectPlague · 0x573600 FieryCloud · 0x573E90 PowerWordKill · 0x5778A0 SymbolOfDeath |
| B5 | projectile ctors — holds & base | 7 | 0x572830 HoldAnimal · 0x572B30 HoldMonster · 0x529490 CProjectile_Construct · 0x57E490 SpellHit · 0x57F210 CProjectile85133C · 0x529CE0 CProjectile84DAD4 · 0x530790 |
| B6 | teardown dtors | 8 | 0x57CE80 · 0x57EAD0 · 0x57F760 CProjectileWhirlwind dtor · 0x5783E0 · 0x51E9B0 CProjectile base dtor · 0x634390 · 0x7C0CF0 CVidPolyEdgeCache dtor · 0x7B0B20 CVidMosaic dtor |
| B7 | CGameEffect Copy family (one shape ×8) | 8 | 0x4A08C0 ProtectionFromEvil · 0x4A09B0 ApplyEffectsList · 0x4A0B90 Nausea · 0x49FC90 SuppressHPDisplay · 0x4A0AA0 ArmorOfFaith · 0x49FB90 VitriolicSphere · 0x49D8A0 Disguise · 0x495AD0 AnimationChange |
| B8 | UnmarshalMessage wire decodes | 9 | 0x4FC390 DisplayText · 0x508BA0 StartTextScreen · 0x505DC0 SetDialogResRef · 0x508320 SetPath · 0x503CB0 CMessage112 · 0x5073C0 SetLastAttacker · 0x5079B0 SetLastObject · 0x4FB060 ContainerAddItem · 0x50D290 SpriteUpdate |
| B9 | MarshalMessage encodes | 8 | 0x511640 CMessage83 · 0x5089E0 StartTextScreen · 0x5119E0 CMessage84 · 0x505C00 SetDialogResRef · 0x507640 SetLastObject · 0x507050 SetLastAttacker · 0x4CFF70 CGameTrigger::Marshal · 0x4808A0 CGameContainer::Marshal |
| B10 | resource parse / BAM / vidcell / UI & effect ctors | 9 | 0x4022E0 CResCHR::Parse · 0x77FF50 CResCellHeader::Parse · 0x7AD520 GetCurrentCenterPoint · 0x7AD800 GetCurrentFrameSize · 0x7C1D70 CVidPolyEdgeCache ctor · 0x634B60 InventoryHistoryImage button · 0x5EBC60 Character 3-state button · 0x65F350 SavePopupDone button · 0x48C310 CGameEffect ctor |

Shared-fixture notes: B3/B4/B5/B6 share the projectile ctor/dtor fixture shape
(allocation stub + hooked base callees, per c4029f0/c514ff0); B8/B9 share the
marshal-fixture shape (stubbed GetShare, CString CRT temps, output-block compare);
B7 is one CopyFromBase shape eight times.

## Survey notes worth carrying forward

- 0x5704E0 / 0x5703F0 (B1): the decompiles build a stack CAIObjectType then destroy it
  with no visible store to `this` — likely a hidden ECX-write Ghidra dropped. The emu
  cases must confirm outputs against the listing, not the decompile.
- 0x4CFF70 (B9): the TSV/Ghidra name `CGameSprite_B3AUTO_004cff70` is wrong — the
  evidence file shows it is CGameTrigger::Marshal, so it is lane-legal and cased in B9.
- 0x4808A0 (B9): exe stores raw heap pointers at record 0x40/0x50 where ours uses
  MarshalPtr handles — a real representation diff the emu run will surface (expect a
  parity waiver or an ours-side fix).
- 0x52E9F0: the one projectile ctor that breaks the family EMU pattern — it derefs the
  game singleton's master bitmap at game+0x1C54, hence NEEDS-STATE.
- 0x50D290: evidence corrects the survey name — vtable slot 0x14 is UnmarshalMessage;
  its Marshal half (0x50C550) is unexported and unported.
- 0x5300E0: its evidence file claims "Tested by tests/test_projectile.cpp", but no test
  there drives the SPFIREBL ctor (it appears only in test_visual_projectiles.cpp for
  types 104/204) — the NEEDS-STATE verdict stands; the evidence note is stale.
- 0x4AB370: exe fetches its own string address as strref for unknown damage types where
  ours uses -1; both render empty, cosmetic-only.
- Many NEEDS-STATE evidence files cite dangling WSO "case dump-…/readout-…" fixtures
  that do not exist under tools/emu/cases/ — names to avoid when writing new cases.
- 0x436690's own exemption says 13 of its 24 assertions fail against stubs — another
  reason the network-send rows stayed NEEDS-STATE.
