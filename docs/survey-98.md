# Survey 98 — the 106 large unrecovered game functions (>= 300 bytes)

Task 98 triage: classify every row of
`~/.local/share/iwd2r/driver-scripts/task-98-big-unwritten-rows.txt` (the
unrecovered game functions of 300 bytes or more; library code, SEH stubs, the
MP screen and Bart's classes already filtered out) and port the rows that are
real game code with no body in src/. Dispositions: PORT (real game code, no
body in src/), COVERED (already in src/ under another marker, inlined, or
compiler/template/library output of a ported class), DROP (multiplayer-only
under ADR 0002, or dead), UNSURE.

Listings land in `/tmp/task98/<ADDR>.txt` via
`$HOME/.local/share/iwd2r/parity-venv/bin/python -I tools/parity/annotate.py
0xADDR`. This table is committed as triage proceeds; "—" marks rows not yet
classified in list order. Bart-class rows (CInfGame, CDerivedStats, CScreen*)
are dispositioned only, never touched (task rule).

| Address | Size | Name | Disposition | Reason |
|---|---|---|---|---|
| 0x48B8E0 | 2551 | ConstructHardcodedStrings | COVERED | survey-170: MSVC static initializer building CGameEffect::EFFECT_NAME[]; the table is ported at src/CGameEffect.cpp:40 — compiler output of ported data. |
| 0x5017E0 | 2036 | CMessageInsertResponse::MarshalMessage | PORT | the marshal half of the InsertResponse network codec — real game code, and the src convention keeps all 232 CMessage Marshal/Unmarshal bodies (src/CMessage.h:1717-1719 omits only the two ADR-0002 MP asks); ported whole (bc89bd992, evidence 5017E0.md) with the three live UTIL_ASSERTs; the round-trip test lands with the paired 0x501FE0 Unmarshal port. |
| 0x7A4780 | 1547 | CNetwork_AttemptToSetDirectPlayLobbyObject | DROP | DirectPlay lobby-object configuration (name); survey-170 part D drops the 0x7Axxxx DirectPlay cluster under ADR 0002. |
| 0x4ECC70 | 1447 | FUN_004ecc70 (CtrlAltDelete_AddSpell) | PORT | 85-series port complete (src/CtrlAltDelete.cpp, evidence docs/evidence/4ECC70.md); unrecovered only because its marker line carries prose — restandalone committed (cb9510cfa). |
| 0x501FE0 | 1411 | CMessageInsertResponse::UnmarshalMessage | PORT | the unmarshal half of the InsertResponse codec — completes the pair with 0x5017E0 (bc89bd992); ported whole (8ea52e771, evidence 501FE0.md) with both fail arms kept and asserts at __LINE__ 13769/13981; the round-trip test that 5017E0.md's exemption promised lands with it (84 assertions, pins the CAIResponse::Set-only-copies-m_weight wire quirk). |
| 0x4EC390 | 1243 | CtrlAltDelete_CreateCreature | PORT | port complete with evidence 4EC390.md; prose-marker fix committed (cb9510cfa). |
| 0x4373E0 | 1387 | FUN_004373e0 | DROP | survey-190: CBaldurMessage multiplayer ask, omitted per ADR 0002 (SP branch unreachable; note at src/CGameSprite.cpp:26884). |
| 0x57B210 | 1385 | IcewindCProjectileScorcher::AIUpdate | DROP | parked import, batch i058 (docs/wso/import-parked/57B210.json): the life-span-0 exit is `delete this` through the scalar deleting dtor 0x57B080 and "AIUpdate cannot link without that dtor defined"; the class deliberately leaves slots 0x0000/0x000C undeclared so the vtable still emits against the 0x57AEB0 ctor's store (src/CProjectileSingleTarget.h:121-129). Verified this round: the dependency is still missing — no 0x57B080/0x57B0A0 marker anywhere in tree (survey-163.md:610's "0x57B0A0 (297, ported)" is stale), so the survey-170 park-retirement precedent (0x402940, retired once its dependency landed) does not apply, and porting AIUpdate would first require the dtor plus the declared-dtor vtable restructure the header warns against. Honest divergence note: this is not MP-only — a fired Scorcher runs AIUpdate per-tick in SP, and the in-tree class runs the inherited base AIUpdate instead of this Scorcher-specific body (34-call walk: CGameObjectArray GetDeny/ReleaseDeny over the effect list, sprite SetDirection, CUtil::Hypotenuse distance gate, CSound::SetCoordinates). |
| 0x7BE5A0 | 1239 | CVidInf::PrintSurfaceToBmp 3d variant | DROP | the 3d-accelerated twin of PrintSurfaceToBmp 0x79EC20 — reads the OpenGL frame buffer instead of locking the surface; omitted in tree per spec 4.3 (iwd2r refuses the 3d mode): the port's 3d branch keeps the omission with the in-code NOTE "The original calls its 3d variant (0x7BE5A0) here … so it is not ported" and returns FALSE (src/CVidInf.cpp:2026-2028; evidence 79EC20.md:347 records the same omission, review-verified), so the body is unreachable in every supported configuration. Call scan agrees: GL entry points through 0x907610/0x907820/0x9078C4/0x9078C8, operator_new for the output buffer, and the already-ported CVidMode::CheckResults3d 0x7BEA80 (src/CVideo3d.cpp:2365). |
| 0x431560 | 1112 | FUN_00431560 | DROP | CBaldurMessage item-swap ask (assert path "…\CBaldurMessage.cpp" and the "cnt == dwSize" assert in listing 431560.txt; CNetwork::SendSpecificMessage 0x7A84F0 + FindPlayerLocationByID/ByName 0x7A7320/0x7A7360). Its only callers are CInfGame::SwapItemGround 0x5B7850 / SwapItemPersonal 0x5B81C0 / SwapItemPersonalInventory 0x5BAD70, and each reaches it behind `m_bConnectionEstablished == TRUE` — the tree marks the client's ask omitted at all three sites (src/CInfGame.cpp:6849, :14224, :14942, ADR 0002), the same family as the survey-190 CBaldurMessage ask 0x4373E0. |
| 0x449ED0 | 1061 | UnknownContainerDerived_Remove | COVERED | Task 84n cluster doc (docs/evidence/cluster-440000-44C3FF.md): `_Tree::erase(iterator)` + rebalance for the nil-0x8D13E8 flavor (0x20-byte nodes, TString value via TString::ConstructCopy 0x44BA90), twin of 0x449400 — compiler output of the std::set/std::map members the tree spells in CDerivedStats.h et al. |
| 0x784470 | 1036 | CResourceManager_CopyMPTempFiles | DROP | the sole caller is CScreenMultiPlayer_OnMainDoneButtonClick 0x64C600 (callgraph): it copies the MP game's temp files (CAliasList::ResolveFileName, CDimm::WriteSetUp, the "foo.bar" scratch name in listing 784470.txt) when the MP setup screen commits — multiplayer-screen path, omitted per ADR 0002. |
| 0x4FD930 | 1022 | CMessageContinueDialog::MarshalMessage | PORT | the marshal half of the ContinueDialog codec — ported whole (11848f013, evidence 4FD930.md): four GetShare 0x599A50 blocks with the target hard gate (`*dwSize=0; return`) and tolerant 0/INVALID_INDEX arms for sprite/talker/character, size `nameLen + 0x20 + nextDialogLen + 0x15`, dead `*dwSize=0xA` store kept exe-faithful, asserts __LINE__ 9814/9849/9960; its round-trip test landed with the paired 0x4FDD30 unmarshal port. |
| 0x582270 | 1017 | FUN_00582270 | COVERED | 1017-byte ×6 cluster verdict (base of the byte diff): one MSVC `_Tree::erase(iterator)` + rebalance template — all six members are the same 363-instruction skeleton (operator_delete + UnknownLock_Enter/Leave + one per-flavor prev-node walker + 24 in-function jumps), and a diff with rel32/immediates masked shows only the flavor walker (0x55B590 here) and the node value offset +0x18 (vs +0x10 in the 0x44 flavors) differ. Compiler output of the std::map/std::set members the tree spells (src/CProjectileArea.h:115, src/CDerivedStats.h:558); callers 0x57D4E0-0x581DD0 (projectile/effect cluster, callgraph). |
| 0x570780 | 1017 | FUN_00570780 | COVERED | 1017 cluster (see 0x582270): same erase skeleton, flavor walker 0x570CC0, value offsets +0x18/+0x14 — callers include CProjectileArea::GetTargets 0x56FED0 (callgraph). |
| 0x55C040 | 1017 | FUN_0055c040 | COVERED | 1017 cluster (see 0x582270): masked diff to the 0x449400 base is 4 lines — header + flavor walker 0x55BAF0 only; callers 0x55A7A0/0x55B830/0x5751B0/0x57B0A0/0x57B210 (callgraph). |
| 0x4C5010 | 1017 | FUN_004c5010 | COVERED | 1017 cluster (see 0x582270): masked diff to the 0x449400 base is 4 lines — header + flavor walker 0x4C4B20 only; callers 0x4C48D0/0x529BF0/0x5370C0/0x57C680 (callgraph). |
| 0x44A550 | 1017 | FUN_0044a550 | COVERED | 1017 cluster (see 0x582270): masked diff is 4 lines — flavor walker 0x44B280; already classified (b) by the 84n cluster doc — `_Tree::erase` + rebalance, nil 0x8D13F0 (docs/evidence/cluster-440000-44C3FF.md). |
| 0x449400 | 1017 | FUN_00449400 | COVERED | 1017 cluster (see 0x582270): the 84n cluster doc's representative (b) row — `_Tree::erase(iterator)` + rebalance, nil 0x8D13F4, 9 refs, all eight callers 0x44xxxx container glue (docs/evidence/cluster-440000-44C3FF.md). |
| 0x43D8D0 | 876 | FUN_0043d8d0 | DROP | the CBaldurMessage object-handoff ask inside CInfGame::SaveGame (sole caller 0x5AC430, callgraph; CNetwork::PeekSpecificMessage ×2 / SendSpecificMessage / GetPlayerName in listing 43D8D0.txt): hands an object held by another player to that player's machine and waits — the tree's own note says it "returns at once when there is no session or the provider is the null one (0x43D8F3, 0x43DA22), so a single-player host session never sends; it needs a remote player, so the helper is not ported and the ids are fetched and dropped" (src/CInfGame.cpp:1989-1993) — multiplayer-only per ADR 0002. |
| 0x56DB30 | 836 | FUN_0056db30 | COVERED | MSVC `std::vector<CProjectileAreaPoints::Point>::insert` grow instantiation: (end−begin)/10 element counts (0x66666667 magic ×7), new(count×10) at 0x56DBB4, three 10-byte-stride copy loops (4+4+2 — LONG x, LONG y, BYTE m_bTaken), delete(old _Myfirst) at 0x56DC70, then _Myfirst/_Mylast/_Myend fixup — the shape of the 84n-documented vector inserts 0x449110/0x449B80 at element size 0xA. Its user is the `push_back` in the ported CGameObject84F0DC::AIUpdate (src/CGameObject84F0DC.cpp:319-321; sole caller 0x56D0A0, callgraph), and Point is spelled with its 10-byte layout at src/CProjectileArea.h:38-45. |
| 0x449B80 | 835 | FUN_00449b80 | COVERED | 84n cluster doc: `std::vector<0x24-struct>::insert` out-of-line instantiation — element copy ctor 0x44B8A0, move glue 0x445240, assignments 0x44BF20/0x44C0C0 (docs/evidence/cluster-440000-44C3FF.md). |
| 0x4218F0 | 776 | WinMain | COVERED | the exe PE entry's game content is the ported chain: stack CBaldurChitin (0x421E40, src/CBaldurChitin.cpp:154) → CBaldurChitin::Init (0x423800, :873) → CChitin::WinMain (0x7926B0, src/CChitin.cpp:762 — called at 0x421BCE in listing 4218F0.txt) → ~CBaldurChitin (0x422EB0, :677); src/main.cpp replays exactly this sequence (baldurChitin.Init + WinMain at main.cpp:171-172). The residue is Win32-only process scaffolding — OS-version probe 0x421820 ("Service Pack %d" sscanf, NT4 SP5 gate), "Operating System Not Supported" dialog, Global\Icewind2 mutex, reg32.exe self-registration, GetMessage pump — which the cross-platform entry replaces by design. |
| 0x57C7B0 | 771 | FUN_0057c7b0 | DROP | parked import, batch i052 (docs/wso/import-parked/57C7B0.json): IcewindCProjectileChainLightning::DeliverEffects — "dependency outside the batch's files: CProjectileTravelling hierarchy — the class exists only in the fork … and our CProjectile.h/.cpp have no CProjectileTravelling at all". The tree leaves vtable slot 0x0078 undeclared and lets the class inherit the base (src/CProjectileSingleTarget.h:182-183), so nothing dispatches here until the park resolves — same family as the survey's 0x57B210 Scorcher AIUpdate row. Its own shape is game code (IcewindCProjectiles.cpp assert "areaPtr != NULL", DeliverEffects ×2, GetShare/ReleaseShare), but porting it first requires the parked hierarchy. |
| 0x4ED730 | 757 | CLUAConsole_CheckVar | PORT | port complete with evidence 4ED730.md; prose-marker fix committed (cb9510cfa). |
| 0x449110 | 752 | FUN_00449110 | COVERED | 84n cluster doc: `std::vector<0x10-POD>::insert` out-of-line instantiation — grow/move loop with the 0x4464A0 16-byte element copy helper (docs/evidence/cluster-440000-44C3FF.md). |
| 0x438F90 | 697 | FUN_00438f90 | DROP | CBaldurMessage area-transition tell — the tree's own note at src/CInfGame.cpp:10518-10521 ("tells the other players of the transition. Not ported: there is no other player"); sole caller 0x5C4AD0 is the ported CInfGame::sub_5C4AD0 (callgraph; src/CInfGame.cpp:10452) — multiplayer-only per ADR 0002. |
| 0x4EDCA0 | 692 | FUN_004edca0 (CtrlAltDelete_AddSpellClass) | PORT | port complete with evidence 4EDCA0.md; prose-marker fix committed (cb9510cfa). |
| 0x7A38B0 | 672 | FUN_007a38b0 | DROP | CNetworkWindow::SendCall (assert "CNetworkWindow::SendCall: Null message being sent!", Chitin\ChNetwork.cpp; callees FrameSend 0x7A2590, CheckOutgoingQueueForAppendableMsgs 0x7A2510, AddToIncomingQueue 0x7A1F50): sole caller is the exe CNetwork::ThreadLoop 0x7A75B0, whose whole send block is gated on `cmp byte ptr [ebp+0x6e0], 1` (m_bConnectionEstablished) at 0x7A75B5 (listing 7A75B0.txt); the tree's port src/CNetwork.cpp:2118 keeps only the single-player delta tail and DirectPlay is gone (FetchFrame NOTE) — multiplayer-only per ADR 0002. |
| 0x5962E0 | 662 | FUN_005962e0 | COVERED | std::deque<INT> front-pop for CInfButtonArray::m_stateStack: reads the 16-byte begin iterator at this+0x14 and _Myoff at +4 (VS2003 deque layout), glue callees 0x5968C0/0x596980/0x596580 call only operator_delete — a pop, never a new block; the tree spells the member as CList<INT,INT> (src/CInfButtonArray.h:89-93) and the exe's three call sites in OnLButtonPressed 0x58FF20 (0x5912e7/0x591b55/0x592378: pop then SetState 0x589110) are spelled in the port as the inlined stack pops → sub_589FF0 0x589FF0 with m_stateStack.RemoveHead (src/CInfButtonArray.cpp:3067-3068, 3182-3186; port at :1080, RemoveHead at :1092). |
| 0x5125A0 | 655 | CMessageAddSummonLink::Run | DROP | the staging decision already recorded at class creation (src/CMessage.h:1714-1718; evidence 55FAD0.md: "the network overrides 0x512310/0x5124D0/0x5125A0 are omitted per the single-player ADR, like CMessage89/CMessage96") — the class inherits the fully-defined CMessage vtable and adds none. Verified against the listing (5125A0.txt) this round: Run's only effect is a guarded re-registration of (master, summoned) via Icewind586B70::sub_586D60 0x586D60 (0x5127d2-0x5127d9) — the same call SpawnFromResRef performs inline (src/IcewindCGameEffects.cpp:1133) — behind GetDeny resolution plus per-sprite guards ([global+0x96E] filter flag; sprite+0x62 vs [global+0x104C]; virtual type == 0x31) that exit early for a freshly spawned summon, so the exe's Run does nothing on the posted message in single player and the inherited base Run preserves behavior. |
| 0x4C5870 | 619 | FUN_004c5870 | COVERED | `_Tree` insert for the nil-0x8D13E8 TString flavor: operator_new(0x20) node, nil 0x8D13E8 linked into node+0/+8, key at node+4, TString::ConstructCopy 0x44BA90 value copy, StringContainer_Compare, inline rebalance — the same flavor family the 84n cluster classified as compiler output (docs/evidence/cluster-440000-44C3FF.md rows 0x449ED0/0x44A300/0x44A460/0x44A4F0); callers 0x4C4C90 (its own pending row) and 0x564200, the ported IcewindCGameEffectImmunityToResource::ApplyEffect (callgraph; src/IcewindCGameEffects.cpp:1462). |
| 0x570E00 | 611 | FUN_00570e00 | — | pending triage (611 cluster ×6). |
| 0x55C800 | 611 | FUN_0055c800 | — | pending triage (611 cluster). |
| 0x55C510 | 611 | FUN_0055c510 | — | pending triage (611 cluster). |
| 0x4C54E0 | 611 | FUN_004c54e0 | — | pending triage (611 cluster). |
| 0x44AB10 | 611 | FUN_0044ab10 | — | pending triage (611 cluster). |
| 0x449910 | 611 | RedBlackTree_AddValueInternal | — | pending triage (611 cluster; 0x44xxxx container family). |
| 0x4C4C90 | 607 | FUN_004c4c90 | — | pending triage. |
| 0x437D70 | 593 | FUN_00437d70 | — | pending triage (CInfGame.cpp marker-above; Bart rule — disposition only). |
| 0x7A4F00 | 589 | FUN_007a4f00 | DROP | survey-170 part D: CNetwork::HasModems — WinReg modem enumeration for DirectPlay; park batch i023 recommends DROP and retiring the park entry. |
| 0x4FDD30 | 588 | CMessageContinueDialog::UnmarshalMessage | PORT | the unmarshal half of the ContinueDialog codec — completes the pair with 0x4FD930 (11848f013); ported whole (e55aee7e4, evidence 4FDD30.md): four CGameRemoteObjectArray::Find 0x59B300 blocks with the exe's four distinct miss semantics (target/character write INVALID_INDEX unconditionally, sprite leaves the member on a non-sentinel miss, talker returns FALSE before the character block is read), both asserts kept, no dwSize check; the round-trip test (24 assertions) pins the 57-byte wire layout, the sentinel arms and all four miss arms, with the frame subtype byte 113 taken from the class vtable 0x84905C slot 3 (0x4844C0 reads [0x84CF48]). |
| 0x55B5E0 | 585 | FUN_0055b5e0 | — | pending triage. |
| 0x55BE00 | 572 | FUN_0055be00 | — | pending triage (572 cluster ×5). |
| 0x55BBC0 | 572 | FUN_0055bbc0 | — | pending triage (572 cluster). |
| 0x4C4690 | 572 | FUN_004c4690 | — | pending triage (572 cluster). |
| 0x448DD0 | 572 | FUN_00448dd0 | — | pending triage (572 cluster). |
| 0x448740 | 572 | FUN_00448740 | — | pending triage (572 cluster). |
| 0x57AB70 | 570 | FUN_0057ab70 | — | pending triage. |
| 0x4ED2C0 | 570 | FUN_004ed2c0 (CtrlAltDelete_Hans) | PORT | port complete with evidence 4ED2C0.md; prose-marker fix committed (cb9510cfa). |
| 0x7B3FF8 | 562 | FUN_007b3ff8 | — | pending triage. |
| 0x4ED500 | 557 | FUN_004ed500 (CtrlAltDelete_AddItem) | PORT | port complete with evidence 4ED500.md; prose-marker fix committed (cb9510cfa). |
| 0x502B40 | 541 | CMessageLoadDialog::MarshalMessage | PORT | ported whole (761baee3b, evidence 502B40.md): hard-gated GetShare on m_targetId (`*dwSize=0; return`), dead `*dwSize=0xA` store, size `m_sDialog.GetLength() + 0x12`, wire = target remotePlayerID/remoteObjectID pair + SHORT length + dialog bytes (GetBuffer 0x7FCFFE + rep movs) + tolerant m_nTalkerId share (0/INVALID_INDEX on miss); asserts __LINE__ 14285/14308/14362; round-trip test lands with the paired 0x502D60 unmarshal port per the 0x5017E0 precedent. |
| 0x4EC870 | 517 | FUN_004ec870 (CtrlAltDelete_CreateItem) | PORT | port complete with evidence 4EC870.md; prose-marker fix committed (cb9510cfa). |
| 0x5876D0 | 516 | FUN_005876d0 | — | pending triage. |
| 0x56F1F0 | 507 | FUN_0056f1f0 | — | pending triage. |
| 0x447F30 | 506 | FUN_00447f30 | — | pending triage. |
| 0x444EA0 | 505 | FUN_00444ea0 | — | pending triage. |
| 0x55FF40 | 498 | FUN_0055ff40 | — | pending triage. |
| 0x7A5150 | 494 | CNetwork_B3AUTO_007a5150 | — | pending triage (DirectPlay-cluster suspect). |
| 0x4EDAB0 | 492 | FUN_004edab0 (CtrlAltDelete_SetChapter) | PORT | port complete with evidence 4EDAB0.md; prose-marker fix committed (cb9510cfa). |
| 0x44B2D0 | 471 | FUN_0044b2d0 | — | pending triage. |
| 0x434BA0 | 469 | FUN_00434ba0 | — | pending triage (CGameAIBase.cpp mention). |
| 0x44B6C0 | 465 | FUN_0044b6c0 | — | pending triage. |
| 0x44B8A0 | 453 | FUN_0044b8a0 | — | pending triage. |
| 0x435C30 | 453 | FUN_00435c30 | — | pending triage. |
| 0x4356E0 | 453 | FUN_004356e0 | — | pending triage (CScreenWorldMap.cpp caller mention). |
| 0x512310 | 446 | CMessageAddSummonLink::MarshalMessage | DROP | same staging decision as the Run row — evidence 55FAD0.md read the class vtable 0x84D360 out of the image (+0x10 Marshal 0x512310, +0x14 Unmarshal 0x5124D0, +0x18 Run 0x5125A0) and staged the class without the overrides under ADR-0002 (src/CMessage.h:1714-1718, precedent CMessage89/CMessage96); the marshal is broadcast-only — in a single-player game no posted message is ever serialized (the drain loop Runs them locally), so the port would have no caller. |
| 0x44B500 | 438 | FUN_0044b500 | — | pending triage. |
| 0x4291F0 | 431 | FUN_004291f0 | — | pending triage. |
| 0x436290 | 417 | FUN_00436290 | — | pending triage (CInfGame.cpp mention; Bart rule). |
| 0x55B010 | 414 | FUN_0055b010 | — | pending triage (IcewindCProjectileTargetMap mention). |
| 0x44BF20 | 411 | FUN_0044bf20 | — | pending triage. |
| 0x4ECAD0 | 402 | FUN_004ecad0 (CtrlAltDelete_SetGlobal) | PORT | port complete with evidence 4ECAD0.md; prose-marker fix committed (cb9510cfa). |
| 0x4450A0 | 401 | FUN_004450a0 | — | pending triage (CDerivedStats.cpp mention; Bart rule). |
| 0x5154E0 | 397 | CMessage105::MarshalMessage | DROP | CMessage105 = CMessageGroup (vtable 0x84D564) — survey-163.md:234 already dispositions this codec: reached only from the omitted network send block; the class's creator 0x5152C0, getter 0x515400 (src/CMessage.cpp:29951) and Run 0x5157F0 (src/CMessage.cpp:29957) are in tree. Verified here: the only non-vtable caller the exe shows for either codec is CMessageHandler::AsynchronousUpdate 0x4EE020 (evidence 4EE020.md), and our port of that function documents the caller block's omission verbatim (src/CMessage.cpp:10331-10333, ADR-0002 single-player-only), so porting the marshal would add dead code with no caller. |
| 0x444D10 | 391 | FUN_00444d10 | — | pending triage (CGameEffect.cpp + CDerivedStats.cpp mentions; Bart rule). |
| 0x440270 | 385 | CCacheStatus::~CCacheStatus | COVERED | the exe dtor is the compiler's reverse-order member teardown of the ported member model (m_mosBorders[4] @0x20, CVidMosaic singles, CVidFont ×3, CVidCell, CString @0x1BEE — listing 440270.txt); our empty ~CCacheStatus (src/CCacheStatus.cpp:166) compiles to the same teardown. re_status rule 4 only stumbles on two unnamed Ghidra callee rows: FUN_007e6c89 is the inlined CString-dtor body (vtable stamp 0x85FC44 + buffer free, listing 7e6c89.txt) and '9D' is the indirect dtor slot [0x8472D0]. No honest statement exists to add (explicit member-dtor calls would double-destroy). |
| 0x515670 | 383 | CMessage105::UnmarshalMessage | DROP | survey-163.md:235's disposition holds — reached only from the omitted network receive block; verified: the exe's one direct caller is CMessageHandler::AsynchronousUpdate 0x4EE020 (evidence 4EE020.md shows `FUN_00515670(); if (…!=0) CMessageGroup_Run();`), and that block is the one our ported AsynchronousUpdate marks omitted (src/CMessage.cpp:10331-10333, ADR-0002 single-player-only); Run 0x5157F0 is in tree, so the class is otherwise recovered. |
| 0x44C0C0 | 368 | FUN_0044c0c0 | — | pending triage. |
| 0x516910 | 354 | CMessage117::MarshalMessage | DROP | survey-163.md:236's disposition stands — MP-only mirror class (vtable 0x84D45C, comm type BROADCAST_FORCED_OTHERS): the codec is reached only from the omitted network send block, and its senders IcewindCGameEffectFireshield::ApplyEffect 0x568D00 / WhenStruck::ApplyEffect 0x56A5A0 omit the creation in tree with the NOTE at the send site ("The entry is sent to the other players here (vtable 0x84D45C). Omitted: single player only", src/IcewindCGameEffects.cpp:4160-4162 and the WhenStruck mirror) — nothing in single player constructs or serializes the message. |
| 0x581DD0 | 353 | FUN_00581dd0 | — | pending triage. |
| 0x5803E0 | 353 | FUN_005803e0 | — | pending triage. |
| 0x52F600 | 351 | FUN_0052f600 | — | pending triage. |
| 0x516B70 | 349 | CMessage117::Run | DROP | survey-163.md:238's disposition stands — comm type BROADCAST_FORCED_OTHERS (folded GetCommType 0x4536E0), so Run executes only on remote clients; single player never constructs the message (see the 0x516910 row) and nothing reaches the drain loop, so there is no SP path to the body. |
| 0x45E4C0 | 344 | FUN_0045e4c0 | COVERED | survey-170 part A: STL template instance (vtable 0x869C80). |
| 0x7A7670 | 341 | CNetwork_B3AUTO_007a7670 | — | pending triage (DirectPlay-cluster suspect). |
| 0x45E6D0 | 341 | FUN_0045e6d0 | COVERED | survey-170 part A: STL template instance (vtable 0x869CA0). |
| 0x583550 | 337 | FUN_00583550 | — | pending triage. |
| 0x52EB30 | 332 | FUN_0052eb30 | — | pending triage (332 cluster ×4). |
| 0x52E380 | 332 | FUN_0052e380 | — | pending triage (332 cluster). |
| 0x52CE30 | 332 | FUN_0052ce30 | — | pending triage (332 cluster). |
| 0x529800 | 332 | FUN_00529800 | — | pending triage (332 cluster). |
| 0x5800E0 | 330 | FUN_005800e0 | — | pending triage. |
| 0x582790 | 329 | FUN_00582790 | — | pending triage. |
| 0x529660 | 327 | FUN_00529660 | — | pending triage (src comment refs at CProjectile.cpp/CProjectileBAM.h). |
| 0x502D60 | 325 | CMessageLoadDialog::UnmarshalMessage | PORT | the unmarshal half of the LoadDialog codec — completes the pair with 0x502B40 (de06d1dd0, evidence 502D60.md): two CGameRemoteObjectArray::Find 0x59B300 blocks over the target and talker pairs with the exe's asymmetric miss semantics (target writes INVALID_INDEX unconditionally and still succeeds; talker accepts only the marshal's own (0, INVALID_INDEX) sentinel, any other unmatched pair returns FALSE with m_nTalkerId untouched), m_sDialog via the CString temp sequence 0x7FA7F5/0x7FCD07/0x7FCC1A, asserts __LINE__ 14390/14442; the round-trip test (19 assertions) pins the 20-byte wire, the subtype byte 30 and all three miss arms. |
| 0x57F780 | 324 | FUN_0057f780 | — | pending triage. |
| 0x57F210 | 324 | FUN_0057f210 (CProjectile85133C::CProjectile85133C) | PORT | exe ctor = the base CProjectile ctor (0x529490) inlined whole (callees CGameObject::CGameObject 0x4C7B30, container 0x5371A0, CResRef::CResRef 0x78A960, CResRef::operator= 0x78AD40, CSound::Ctor 0x7A8BB0 — callgraph); src/CProjectile.cpp:5070 body is comment-only, which re_status rules a stub (rule 4 trips on unnamed FUN_005371a0 and CResRef::operator=). Restate the inlined stores as real statements, per recovered sibling 0x530790 — done (f9fd2b70e). |
| 0x529CE0 | 324 | FUN_00529ce0 (CProjectile84DAD4::CProjectile84DAD4) | PORT | same shape as 0x57F210 at src/CProjectile.cpp:3257 (class adds no members; exe body is the inlined base ctor) — done (9de1e7229). |
| 0x78C90B | 312 | FUN_0078c90b | — | pending triage. |
| 0x431F10 | 306 | FUN_00431f10 | — | pending triage. |
| 0x596670 | 303 | FUN_00596670 | — | pending triage. |
| 0x534790 | 300 | FUN_00534790 | — | pending triage. |
| 0x533E10 | 300 | FUN_00533e10 | — | pending triage. |
| 0x531230 | 300 | FUN_00531230 | — | pending triage. |

Progress: table 106 rows — PORT 17 committed (9 console-marker fixes cb9510cfa +
0x529CE0 9de1e7229 + 0x57F210 f9fd2b70e + 0x5017E0 bc89bd992 + 0x501FE0 8ea52e771 +
0x4FD930 11848f013 + 0x4FDD30 e55aee7e4 + 0x502B40 761baee3b + 0x502D60 de06d1dd0),
COVERED 15 (incl. the 84n-cluster STL rows, the 1017×6 _Tree::erase twins, and the
std::vector inserts 0x449110/0x449B80/0x56DB30, std::deque pop 0x5962E0, _Tree insert
0x4C5870), DROP 15 (3 old + the MP-only codec/mirror rows + 0x43D8D0 CBaldurMessage
save ask + 0x438F90 CBaldurMessage transition tell + 0x7A38B0 CNetworkWindow::SendCall +
0x57C7B0 Scorcher DeliverEffects parked i052 + 0x7BE5A0 PrintSurfaceToBmp 3d variant per
spec 4.3, NOTE at src/CVidInf.cpp:2026), triage continues top-down.
