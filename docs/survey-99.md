# Survey 99 — the last unsurveyed unrecovered rows (192 over 30 bytes, then 266 of ≤ 30 bytes)

Task 99 survey pass: classify every row of
`~/.local/share/iwd2r/driver-scripts/task-99-survey-rows.txt` (458 rows: the unrecovered game
functions over 30 bytes first, then those of 30 bytes or less; library code, SEH stubs, the MP
screen, rows already in any docs/survey-*.md table and Bart's NAMED classes filtered out) and
disposition each one. **SURVEY ONLY — no src/ edits, no tests, no evidence files.** Porting comes
later from the PORT list, in a separate task. Dispositions follow survey-98/survey-170: PORT (real
game code with no body in src/), COVERED (already in src/ under another marker or inlined, or
compiler/template/library output of a ported class), DROP (multiplayer-only under ADR 0002, or
dead/unreferenced), BART (a Bart-lane class the name filter missed), UNSURE.

Method: `$HOME/.local/share/iwd2r/parity-venv/bin/python -I tools/parity/annotate.py 0xADDR`
listings under /tmp/task99/, callers from the Ghidra callgraph.tsv (scanning every column — many
rows have multi-callee lines), and the precedents of docs/survey-98.md, docs/survey-170.md,
docs/survey-163.md and docs/evidence/cluster-440000-44C3FF.md (Task 84n's STL-cluster verdicts).

Two box notes found while working the list: (1) a few rows are **port-shaped but marker-less** —
their `// 0xADDR` address appears only inside prose comments, and re_status's MARKER regex matches
only an exact `// 0xADDR` line, so a body that already exists in src still counts unrecovered
(0x4EC250 below; survey-163:589's "markers present" claim for the projectile dtor bodies is wrong in
the same way); (2) rows below are worked top-down in list order; "—" marks rows not yet reached.

| Address | Size | Name | Disposition | Reason |
|---|---|---|---|---|
| 0x57B0A0 | 297 | FUN_0057b0a0 | COVERED | complete-object dtor of CProjectileSingleTarget behind the parked scalar deleting dtor 0x57B080 — the compiler's member teardown (the std::set member, then the base dtor), spelled implicitly by the ported class that deliberately declares no dtor (a declared one would become the key function and unemit the vtable, src/CProjectileSingleTarget.h:121-130; park entry import-parked/57B080.json); same argument as survey-163's 0x57C680 and survey-98's 0x581DD0/0x5803E0/0x57F780. |
| 0x57D5D0 | 297 | FUN_0057d5d0 | COVERED | same shape as 0x57B0A0 — the rebounding bolt's scalar body (callee of deleting thunk 0x57D4C0): "the scalar body is the compiler's member teardown — the strike tracker's std::map at +0x2B6 … then the CProjectileSingleTarget dtor. Empty braces spell it" (src/CProjectile.cpp:5058-5063). |
| 0x580770 | 297 | FUN_00580770 | COVERED | same shape as 0x57B0A0 — "The dtor body 0x580770 stays parked (docs/wso/import-parked/580770.json)" (src/CProjectileSingleTarget.h:254); compiler member teardown of the ported class. |
| 0x580CE0 | 297 | FUN_00580ce0 | COVERED | same shape as 0x57B0A0 — slot-0 deleting dtor 0x580CC0's scalar body, "the compiler's member teardown" (src/CProjectileSingleTarget.h:376-377). |
| 0x582BA0 | 269 | FUN_00582ba0 | COVERED | MSVC STL `_Tree`/list/lock internal of the projectile/effect containers — survey-163:654's family (re-stamps vtable 0x8516EC through the caller's subobject, EH-wrapped; no game calls). |
| 0x436500 | 262 | FUN_00436500 | DROP | CBaldurMessage, the multiplayer client signal (constructed with nHP, bRenting, 0 per the ported caller's NOTE, src/CInfGame.cpp:9423); sole caller is the ported chapter path 0x5C1350, whose evidence says the call "returns at once without a session (not ported, ADR 0002)" (docs/evidence/5C1350.md:62,331) — no other caller in callgraph.tsv. |
| 0x436C00 | 257 | FUN_00436c00 | DROP | the multiplayer client release call — every caller is ported and omits it: 0x691B50 ("the service provider is always NULL under ADR 0002 so the branch is dead", docs/evidence/691B50.md:11), 0x5C1350 ("a renting client then calls 0x436C00, not ported", docs/evidence/5C1350.md:338; src/CInfGame.cpp:9570 NOTE), 0x4FE2E0 (docs/evidence/4FE5B0.md). |
| 0x4EC250 | 252 | FUN_004ec250 | COVERED | already ported — real body `CtrlAltDelete_MoveToArea` at src/CtrlAltDelete.cpp:36-48; the row survives only because its marker line carries the signature prose and re_status MARKER matches just an exact `// 0xADDR` line; recovery is a one-line marker reformat, not a port (same staleness class as survey-170's five stale rows). |
| 0x426500 | 246 | FUN_00426500 | COVERED | compiler member teardown behind the ported, deliberately empty CRuleTables::~CRuleTables (0x540330, "Destructor itself is completely synthesized", src/CRuleTables.cpp:1381-1388): frees the two dynamic arrays at +0x10/+0x14 (array_destruct 0x7E78DE with the 0x7FCC1A element helper + operator_delete 0x7FC984), then the CResHelper release tail — CResRef compare vs 0x8C5CF8, CRes::CancelRequest 0x77E370, CDimm::ReleaseResObject 0x787CE0 — which is the dtor spelled at src/CRes.h:74-81. |
| 0x44A300 | 235 | FUN_0044a300 | COVERED | `_Tree::_Copy` (copy-assign body) of the CDerivedStats-family containers, nil-0x8D13E8 flavor — Task 84n cluster verdict (b) (docs/evidence/cluster-440000-44C3FF.md); the tree spells those members as std::set/std::map. |
| 0x44A950 | 235 | FUN_0044a950 | COVERED | `_Tree::_Copy` twin for the nil-0x8D13F0 flavor (84n cluster, verdict (b)). |
| 0x44C230 | 235 | FUN_0044c230 | COVERED | `_Tree::_Copy` twin for the nil-0x8D13F4 flavor, same shape as 0x44A950 (84n cluster, verdict (b)). |
| 0x4C49A0 | 235 | FUN_004c49a0 | COVERED | VC6 `std::set<void*>` = `_Tree<void*>` copy/assign internal over _Nil 0x8D48B4 — survey-163:104/334's family; the member is CGameEffectBase::field_58 (src/CGameEffect.h:2106) and the callers are the CPersistantEffect*/CProjectileArea compiler bodies. |
| 0x445240 | 230 | FUN_00445240 | COVERED | MSVC `std::vector<0x24-struct>::insert` move glue — 84n cluster, cited from 0x449B80's row ("element copy ctor 0x44B8A0, move glue 0x445240"); the other callers are EH funclets and container glue. |
| 0x4C45A0 | 230 | FUN_004c45a0 | COVERED | same VC6 `std::set<void*>` family as 0x4C49A0 (survey-163:104). |
| 0x57D4E0 | 230 | FUN_0057d4e0 | COVERED | EH-only cleanup/template dtor of the projectile-container STL family (survey-163:657); it is the listed caller of the `_Tree::erase` cluster root 0x582270 (survey-163:637). |
| 0x7A4D90 | 230 | FillDirectPlayCOMObject | DROP | fills the DirectPlay COM object vtable at 0x861078 for the service-provider enumeration — the whole 0x7Axxxx block here is the DirectPlay layer ADR 0002 deletes (survey-170, "the three ≥64 B rows" section). |
| 0x43E190 | 228 | FUN_0043e190 | COVERED | the out-of-line `CResHelper<CResStore,1014>::SetResRef` — already named at src/CMessage.cpp:1231; the generic template is spelled at src/CRes.h:85, same COMDAT family as 84n's 0x4428A0-0x442A80. |
| 0x4428A0 | 228 | CResHelper_CResCell_SetResRef | COVERED | `CResHelper<CResCell,1000>::SetResRef` COMDAT (push 0x3E8 before CDimm::GetResObject 0x786DF0) — generic template at src/CRes.h:85, 84n cluster verdict (a). |
| 0x442990 | 228 | CResHelper_CResBAH_SetResRef | COVERED | same template as 0x4428A0 with type id 0x44C (84n cluster verdict (a)). |
| 0x442A80 | 228 | CResHelper_CResMosaic_SetResRef | COVERED | same template as 0x4428A0 with type id 0x3EC (84n cluster verdict (a)). |
| 0x4699F0 | 228 | CResHelper_CResSpell_SetResRef | COVERED | same `CResHelper<T,n>::SetResRef` COMDAT family as 0x4428A0 (T=CResSpell; survey-163:171 lists the family, template at src/CRes.h:85; Task 84m reached the same verdict). |
| 0x4C5D90 | 228 | CResHelper_CGameEffect_SetResRef | COVERED | same family, T,1016 (survey-163:112). |
| 0x4EC030 | 228 | CResHelper_CResItem_SetResRef | COVERED | same family, CResItem,1005 (survey-163:112). |
| 0x5F98B0 | 226 | FUN_005f98b0 | COVERED | `_Tree` clear/erase wrapper over the nil-0x8D13E8 flavor — callees 0x449ED0/0x44A3F0/0x44B230 (84n-cluster erase/copy internals), UnknownLock_Enter/Leave 0x7F9A11/0x7F9AAD, operator_delete; no game logic, callers are ported area/container code (0x5D6650/0x5D8EA0/0x5E2210/0x5E8B70/0x611AF0/…). |
| 0x47A5C0 | 225 | CResHelper_CResBitmap_SetResRef | COVERED | the `CResHelper<CResBitmap>::SetResRef` COMDAT — same family as 0x4428A0 (push type id, CDimm::GetResObject 0x786DF0), generic template spelled at src/CRes.h:85. |
| 0x4EBF40 | 225 | FUN_004ebf40 | COVERED | same `CResHelper<T,n>::SetResRef` COMDAT family, T,4 sound (survey-163:112). |
| 0x5836F0 | 224 | FUN_005836f0 | COVERED | MSVC STL `_Tree`/list/lock internal of the projectile/effect containers — survey-163:654's family. |
| 0x7B2DB0 | 221 | CVidBitmap::~CVidBitmap | COVERED | the src dtor is deliberately empty braces (src/CVidBitmap.cpp:16-19): the exe body is the compiler's member teardown — CResRef compare 0x78AB40, CRes::CancelRequest 0x77E370, CDimm::ReleaseResObject 0x787CE0 — which is the CResHelper base dtor the members spell implicitly (src/CRes.h:74-81), same argument as 0x426500; re_status's empty-body rule doesn't credit it. |
| 0x448470 | 217 | FUN_00448470 | COVERED | container glue driving the nil-0x8D13F4 `_Tree::erase(iterator)` 0x449400 — 84n lists it among that erase's callers, "all container glue" (docs/evidence/cluster-440000-44C3FF.md). |
| 0x4C5790 | 217 | invalid_bitset | COVERED | VC6 `std::bitset<N>` throw helper `_Throw_out_of_range` (survey-163:109) — STL runtime. |
| 0x5F99A0 | 217 | FUN_005f99a0 | COVERED | `_Tree` wrapper over the 84n internals 0x44A550/0x44AA40/0x44B280 + UnknownLock 0x7F9A11/0x7F9AAD + operator_delete — sibling of 0x5F98B0; no game logic. |
| 0x448C70 | 214 | UnknownContainerDerived_Reload | COVERED | `_Tree` copy/assign internal over the 84n internals 0x449ED0/0x44A3F0/0x44AFF0 + operator_delete (Ghidra's "Reload" name is a guess); container mechanics. |
| 0x78D860 | 212 | FUN_0078d860 | COVERED | CGamePathsList copy-assign: the +0x14 flag selects node-walk AddTail vs GetCount, CString copy, AddPath 0x78D730 loop — MFC list mechanics; no callers (docs/evidence/cluster-unassigned-b.md). |
| 0x448980 | 204 | FUN_00448980 | COVERED | same container glue over the nil-0x8D13F4 `_Tree::erase` 0x449400 as 0x448470 (84n cluster). |
| 0x449010 | 204 | FUN_00449010 | COVERED | `_Tree::erase(first,last)` range erase, nil 0x8D13F0, three refs (84n cluster). |
| 0x4C48D0 | 204 | FUN_004c48d0 | COVERED | VC6 `std::set<void*>` `_Tree<void*>` dtor/copy/assign internal (survey-163:104/334); tree member CGameEffectBase::field_58 (src/CGameEffect.h:2106). |
| 0x421820 | 202 | FUN_00421820 | DROP | IsSupportedOS — deliberately removed with the OS version check (src/main.cpp:19); nothing in the port calls for it. |
| 0x448B00 | 195 | FUN_00448b00 | COVERED | container copy/assign glue orchestrating `_Tree::_Copy` twin 0x44C230 and the vector<0x24> move glue 0x445240 (84n cluster rows). |
| 0x78D730 | 192 | CGamePathsList_AddPath | COVERED | MFC list AddTail: CPlex_Create 0x7FB7A8 growth, node link, CString assign 0x7FCD07 — container mechanics; caller 0x782240 is in the tree (src/CDimm.cpp) (docs/evidence/cluster-unassigned-b.md). |
| 0x4F5400 | 185 | FUN_004f5400 | COVERED | already ported — CMessageContinueDialog ctor with the exact marker at src/CMessage.cpp:14020; the body is initializer-only (`{}`), and re_status's classify doesn't credit an initializer-only body, hence the row; NOTE at :14022 also records the exe inlining it into CGameDialogSprite::AsynchronousUpdate. |
| 0x4C4EF0 | 176 | UnknownContainerDerived_Find | COVERED | `_Tree::find` whose only call is StringContainer_Compare 0x4C5E80 — the `std::set<CString>` immunity-resref family (survey-163:335, same flavor as survey-98's 0x4C5870 row); callers CGameEffect::sub_4A3310 and CGameSprite_IsSpellTargetValid are ported. |
| 0x7C8830 | 169 | FUN_007c8830 | COVERED | GLSetup SDK wrapper (vendor library 0x7D7000-0x7D9000); its caller 0x780AD0 is in the tree (src/CUtil.cpp) (docs/evidence/cluster-unassigned-b.md). |
| 0x4293CB | 163 | FUN_004293cb | COVERED | MFC logging family on global 0xA18CE0 (docs/evidence/cluster-unassigned-a.md); the port does this natively — `std::cout << "BEGIN LOGGING SESSION"` at src/main.cpp:142 (survey-98:89). |
| 0x428F90 | 162 | FUN_00428f90 | COVERED | same MFC logging family — the newline insert after the banner (survey-98:89's WinMain row covers 0x428F90(10)). |
| 0x5961A0 | 162 | FUN_005961a0 | COVERED | MSVC STL deque<INT> mechanics owned by CInfButtonArray (docs/evidence/cluster-unassigned-a.md); the tree spells the member as CList<INT,INT> (src/CInfButtonArray.h:89-93) and its wrappers 0x596040/0x5960E0 are already marked (src/CInfButtonArray.cpp:1253/1284) — survey-98:49 worked the same member from the pop side. |
| 0x429061 | 156 | FUN_00429061 | COVERED | same MFC logging family on 0xA18CE0 (docs/evidence/cluster-unassigned-a.md); EH funclet of the ostream-insert cluster around 0x428F90/0x4291F0. |
| 0x7C88E0 | 156 | FUN_007c88e0 | COVERED | GLSetup SDK wrapper twin; its caller 0x780B60 is in the tree (src/CUtil.cpp) (docs/evidence/cluster-unassigned-b.md). |
| 0x45B890 | 154 | FUN_0045b890 | COVERED | the CMessageSetVariable ctor (vtable 0x84882C, caller/target, two CStrings, LONG, BYTE — 0x1E bytes): the port declares the ctor in-class at src/CMessage.h:1348 and constructs it at CGameAIBase.cpp:1753/1765, CGameSprite.cpp:1786/38332, IcewindCGameEffects.cpp:3253 — the exe's out-of-line COMDAT is the same body the port inlines. |
| 0x77A4F0 | 151 | FUN_0077a4f0 | COVERED | COMDAT duplicate of `CUIControlButton::~CUIControlButton` 0x4D4B80, already in the tree (src/CUIControlButton.cpp:100) (docs/evidence/cluster-unassigned-b.md). |
| 0x766690 | 148 | CObjectMarker::~CObjectMarker | COVERED | the src dtor is deliberately empty braces (src/CObjectMarker.cpp:13-16); the exe body is the member teardown the compiler synthesizes for it — CGameObject::RemoveFromArea 0x4C7F60 (marked in tree, src/CGameObject.cpp:345), CString_Destruct 0x7FCC1A, CPlex_FreeDataChain 0x7FB7C8. |
| 0x7B3F66 | 146 | FUN_007b3f66 | COVERED | named in the tree as FUN_007b3ff8's shared tail / helper (src/CVidBitmap.cpp:598) — a shared-tail fragment, not a separate function. |
| 0x429720 | 145 | CBaldurMessage::~CBaldurMessage | DROP | CBaldurMessage is the multiplayer message class (companion of the dropped 0x436500, docs/evidence/5C1350.md:62); its only non-funclet caller is CBaldurChitin::~CBaldurChitin 0x422EB0 tearing down the MP session state that ADR 0002 (docs/adr/0002-single-player-only.md) removes. |
| 0x44AF60 | 139 | FUN_0044af60 | COVERED | recursive `_Tree` node clone, nil 0x8D13E8 (84n cluster). |
| 0x596250 | 139 | FUN_00596250 | COVERED | MSVC STL deque<INT> mechanics owned by CInfButtonArray (docs/evidence/cluster-unassigned-a.md); member spelled CList<INT,INT> in the tree (src/CInfButtonArray.h:89-93). |
| 0x5968C0 | 139 | FUN_005968c0 | COVERED | same deque<INT> family (docs/evidence/cluster-unassigned-a.md); glue callees call only operator_delete. |
| 0x449880 | 138 | FUN_00449880 | COVERED | `_Tree::_Init`: operator_new(0x14), head links to the shared nil 0x8D13F4 (84n cluster). |
| 0x44A460 | 138 | UnknownContainerDerived_Construct | COVERED | `_Tree` node-construct over a copied element (84n compiler output; survey-98:51 cites it among the 84n rows); caller 0x448C40 is 40 B of the same glue. |
| 0x4C4A90 | 138 | FUN_004c4a90 | COVERED | VC6 `std::set<void*>` `_Tree<void*>` copy/assign internal (survey-163:104/334). |
| 0x4F6FC0 | 137 | CMessageColorUpdate::~CMessageColorUpdate | COVERED | the src dtor is empty braces (src/CMessage.cpp:12921-12924, landed 2023-08-30); the exe body is its member teardown — CMoveList::ClearAll 0x4E71B0 (in tree) + CObList_Destruct 0x7FB298, twice for the two members. |
| 0x44B010 | 135 | FUN_0044b010 | COVERED | recursive `_Tree` node clone twin, nil 0x8D13F0 (84n cluster). |
| 0x44C320 | 135 | FUN_0044c320 | COVERED | recursive `_Tree` node clone, nil 0x8D13F4 — the nested-struct flavor (84n cluster). |
| 0x4C5410 | 135 | FUN_004c5410 | COVERED | VC6 `std::set<void*>` node copy/free (survey-163:104/334); its caller list is itself and 0x4C49A0 — pure recursion over the tree. |
| 0x78E8A0 | 133 | CImm::~CImm | COVERED | the src dtor is empty braces (src/CImm.cpp:13-15); the exe body is member teardown — three CString_Destruct 0x7FCC1A, a virtual call through [0x8472D0], FUN_007e6c89. |
| 0x4EC1C0 | 132 | CtrlAltDelete_DisplayText | COVERED | body already ported at src/CtrlAltDelete.cpp:22-23 — the marker there carries prose (`— 132 bytes`) which fails re_status's exact-line regex, and the header's exact marker (src/CtrlAltDelete.h:13) sits over a `;` declaration; reformatting the marker recovers it (same staleness class as 0x4EC250). |
| 0x5969F0 | 132 | FUN_005969f0 | COVERED | MSVC `std::deque<int>` internals (survey-163:653); the tree spells the container as `CList<INT,INT>` in compat/mfc_list.h. |
| 0x596A80 | 132 | FUN_00596a80 | COVERED | MSVC `std::deque<int>` internals (survey-163:653); same CList replacement. |
| 0x59EBD0 | 129 | FUN_0059ebd0 | COVERED | CString*-owning CObList-derived dtor, vtable 0x8518F8, a CInfGame member — MFC collection teardown (cluster-unassigned-a:60); listing confirms CPtrList_RemoveAt 0x7FB3E3 + CObList_Destruct 0x7FB298; 0x59EC60 is its 30 B deleting-dtor wrapper. |
| 0x727CD0 | 124 | FUN_00727cd0 | COVERED | MFC `CPlex::Create` node-pool allocator (CPlex_Create 0x7FB7A8) used by CObList/CPtrList AddHead/AddTail; callers are all ported CGameSprite-region MFC users; survey-170:424-428 books the CPlex-family container methods COVERED via compat/mfc_list.h (its claim that these two rows "already have tree markers" greps empty — the bookkeeping rule still applies). |
| 0x429170 | 119 | FUN_00429170 | COVERED | ostream sentry of the banner insertion (survey-98:89, cluster-unassigned-a:33); the insertion itself is ported natively as `std::cout << "BEGIN LOGGING SESSION"` at src/main.cpp:142. |
| 0x40AC60 | 118 | FUN_0040ac60 | COVERED | CRT `$E` dynamic initializer constructing the global CAIObjectType static at 0x8C7788 via 0x40AD00 (cluster-unassigned-a:23); listing confirms `mov ecx, 0x8C7788` + 13 push-0 args; global marked at src/CAIObjectType.cpp:440. |
| 0x7A4E80 | 118 | FillDirectPlayCOMLobbyObject | DROP | fills the DirectPlay lobby COM object and calls DPLAYX.DLL Ordinal_4 — the DirectPlay layer ADR 0002 deletes (same block as row 42's 0x7A4D90). |
| 0x596580 | 114 | FUN_00596580 | COVERED | MSVC `std::deque<int>` internals (survey-163:653). |
| 0x5F6710 | 113 | FUN_005f6710 | COVERED | FileFormat.h inline spell-list accessor — two UtilAsserts ("m_List.size() > 0" FileFormat.h:985, "nIndex < m_List.size()" :986) + `&m_List[nIndex]`, 16 B elements; the port spells it inline at src/CGameSpriteSpells.cpp:230-240 ("NOTE: Inlined."); sole exe caller 0x5EFFD0 is ported at src/CScreenCharacter.cpp. |
| 0x7891E1 | 109 | FUN_007891e1 | COVERED | EH-cleanup tail shared with the ported CDimm::WriteFile 0x789090 (src/CDimm.cpp:2874; _chdir at :2907) — CFile_Close 0x7FD8B7, CFile dtor, 2× CString_Destruct on the failure path; neighbor 0x7891C9 is the catch handler of the same frame. |
| 0x78D7F0 | 108 | FUN_0078d7f0 | COVERED | MFC CPlex RemoveAll: vptr 0x85DBF8 store, per-node dtor 0x7FAFC7, CPlex_FreeDataChain 0x7FB7C8 (cluster-unassigned-b:43). |
| 0x44A3F0 | 107 | UnknownContainer4_FreeAll | COVERED | _Tree FreeAll on nil sentinel 0x8D13E8 (84n cluster, cluster-440000-44C3FF:42). |
| 0x587660 | 107 | FUN_00587660 | COVERED | ×10-stride element indexer (`lea edx,[eax+eax*4]; shl edx,1`) over a 16-B vector — MSVC STL container math (cluster-unassigned-a:57); sole caller 0x5872C0. |
| 0x727D50 | 104 | FUN_00727d50 | COVERED | MFC `CPlex::FreeDataChain` (CPlex_FreeDataChain 0x7FB7C8) — pair of 0x727CD0, same compat/mfc_list.h bookkeeping (survey-170:424-428). |
| 0x448A50 | 102 | FUN_00448a50 | COVERED | _Tree ordered walk on nil sentinel 0x8D13F4 comparing int keys at node+0xC (lower_bound/find flavor) — 84n container glue, inside the surveyed 0x440000-0x44C3FF range. |
| 0x4C4FA0 | 102 | FUN_004c4fa0 | COVERED | `std::set<int>` _Tree op on CDerivedStats::m_naturalImmunities (survey-163:106). |
| 0x5967A0 | 102 | FUN_005967a0 | COVERED | MSVC `std::deque<int>` internals (survey-163:653). |
| 0x794050 | 102 | FUN_00794050 | COVERED | implicit member dtor of CTlkFileOverride (CFile dtor + ~CTlkFileOverrideHeader 0x7B5D50 + CString_Destruct) — emitted by the inline empty dtor at src/CTlkFileOverride.h:73 (cluster-unassigned-b:45). |
| 0x596980 | 101 | FUN_00596980 | COVERED | MSVC `std::deque<int>` internals (survey-163:653). |
| 0x4F7050 | 100 | CMessageWeaponImmumityUpdate::~CMessageWeaponImmumityUpdate | COVERED | exact marker sits over an empty dtor (src/CMessage.cpp:27595); the exe body is the implicit teardown — vtable 0x848508 + CMoveList::ClearAll 0x4E71B0 (same shape as 0x4F6FC0). |
| 0x517580 | 100 | CMultiplayerSettings::~CMultiplayerSettings | COVERED | exact marker over the empty dtor at src/CMultiplayerSettings.cpp:69; the class survives in-tree for MAX_PLAYERS/save slots (src/CMultiplayerSettings.h:9) though ADR 0002 stripped its users. |
| 0x5867D0 | 100 | CircularLinkedList_CopyChainToAfter | COVERED | circular-list template instance (survey-163:655); callers 0x55A890/0x56FED0/0x576310/0x586220 are projectile-region and the port spells circular-list ops inline (src/CProjectileArea.cpp:348 "CircularLinkedList_NewNode of the old head"). |
| 0x596600 | 98 | FUN_00596600 | COVERED | MSVC `std::deque<int>` internals (survey-163:653). |
| 0x429100 | 97 | FUN_00429100 | COVERED | MFC logging ostream family on global 0xA18CE0 (cluster-unassigned-a:32). |
| 0x4ED250 | 97 | FUN_004ed250 | COVERED | real body under a prose marker at src/CtrlAltDelete.cpp:480-490 (three AddItem potion/scroll calls); reformatting the marker recovers it (src/CtrlAltDelete.h:46 has the exact marker over a `;` decl). |
| 0x4C4B90 | 96 | SpellStates_Set | COVERED | `std::bitset<256>::set(pos,val)` on CDerivedStats::m_spellStates (survey-163:107; src/CDerivedStats.h:507) — listing confirms `cmp edi, 0x100` bounds + shr/or/not bit ops on a 32-DWORD array; callers 0x4A55E0/0x4A5EF0/0x4A6230/0x4AF610/0x4B1430/0x4B2560 are effect region. |
| 0x596810 | 96 | FUN_00596810 | COVERED | MSVC `std::deque<int>` internals (survey-163:653). |
| 0x767260 | 95 | FUN_00767260 | COVERED | MFC CPlex RemoveAll, vptr 0x85C210, same shape as 0x78D7F0 (cluster-unassigned-b:34); sole caller 0x767240. |
| 0x4EDA50 | 90 | FUN_004eda50 | COVERED | real body under a prose marker at src/CLUAConsole.cpp:24+ (~CLUAConsole with per-member dtor notes) — reformatting the marker recovers it. |
| 0x586B70 | 90 | Icewind586B70::Icewind586B70 | COVERED | exact marker present (src/Icewind586B70.cpp:13); the body is initializer-only (`: mEntries(6) {}`) so re_status's stub rule hides it; the exe ctor's operator_new is the inlined `vector<int>(6)` allocation. |
| 0x60BB80 | 90 | FUN_0060bb80 | COVERED | `std::vector`<16-B POD> clear — count shift, record copy, end=begin, zero +0x14/+0x18 (cluster-unassigned-b:27); callers 0x60BA30/0x620E10/0x70AE20. |
| 0x583820 | 88 | FUN_00583820 | COVERED | MSVC STL _Tree/list/lock internals of the projectile/effect containers (survey-163:654). |
| 0x7BB940 | 88 | FUN_007bb940 | COVERED | GLSetup thunk forwarding four args through IAT [0x8BBCDC] after GLSetupEnumDrivers/GLSetupProbeDriver (cluster-unassigned-b:56); the tree owns GLSetup natively (src/CUtil.cpp caller of 0x7C8830, row 43). |
| 0x427AC0 | 86 | CBaldurEngine_SetPanelControlActiveAndInactiveRender | COVERED | marker misattribution: the body is ported at src/CBaldurEngine.cpp:565 EnablePortrait under a DUPLICATE `// 0x4277C0` (:563) while :448 already uses 0x4277C0 for the ctor; exe evidence matches — GetPanel 0x4D4000/GetControl 0x4D2CA0, UtilAssert "pControl != NULL" CBaldurChitin.cpp:3925 (0xf55), vtable+4/+0x60 = CUIControlBase::SetActive/:SetInactiveRender, `ret 0xc` (3 args); fix = retarget the duplicate marker to 0x427AC0. |
| 0x44A4F0 | 86 | FUN_0044a4f0 | COVERED | _Tree node next-walker (84n:44; also survey-98:51). |
| 0x44AE70 | 86 | FUN_0044ae70 | COVERED | _Tree _Rrotate on nil sentinel 0x8D13F4 (84n:49). |
| 0x44B120 | 86 | FUN_0044b120 | COVERED | _Tree twin of 0x44B010 on nil sentinel 0x8D13F0 (84n:54). |
| 0x4C5B90 | 86 | FUN_004c5b90 | COVERED | `std::set<std::string>` comparator family on CDerivedStats::m_resourceImmunities (survey-163:105; src/CDerivedStats.h:617). |
| 0x4C5CB0 | 86 | FUN_004c5cb0 | COVERED | `std::set<std::string>` comparator family on m_resourceImmunities (survey-163:105). |
| 0x7A6840 | 85 | FUN_007a6840 | COVERED | SEH-frame ENTRY half of the same function Ghidra splits in two — the body 0x7A6840-0x7A6960 is ported under the 0x7A6895 marker (src/CNetwork.cpp:1725 EnumSessionsCallback, evidence 7A6895.md, test-pinned append semantics); only the CString_Destruct compiler traffic of the session-name copy lives in this half. |
| 0x402A50 | 84 | FUN_00402a50 | COVERED | MSVC `eh vector destructor iterator` for CString[]: `test bl,2` flag check, element count at [ptr-4], dtor callback 0x7FCC1A, element size 4, operator_delete 0x7FC984 — compiler library glue; seven callers across ported regions (0x44DC10, 0x428AD0, 0x464200, 0x4658A0, 0x540330, 0x5A69B0, 0x60BA30). |
| 0x7A58D0 | 83 | FUN_007a58d0 | DROP | TAPI modem-enum walker — walks a double-NUL-terminated block calling ported AddModemAddressToList 0x7A4660 once per address (7A4660.md:70); zero callers in the callgraph and the whole modem transport is DirectPlay multiplayer ADR 0002 deletes. |
| 0x7BB9A0 | 83 | FUN_007bb9a0 | COVERED | GLSetup thunk forwarding 3 args through IAT [0x8BBCE0] (cluster-unassigned-b:57); tree models GLSetup as platform-unavailable (src/CChitin3d.cpp). |
| 0x44ADF0 | 82 | FUN_0044adf0 | COVERED | _Tree rebalance glue (84n cluster, cluster-440000-44C3FF). |
| 0x44B0A0 | 82 | FUN_0044b0a0 | COVERED | _Tree glue (84n, cluster-440000-44C3FF). |
| 0x4C5B30 | 82 | FUN_004c5b30 | COVERED | `std::set<std::string>` _Tree op on m_resourceImmunities (survey-163:105). |
| 0x4C5C50 | 82 | FUN_004c5c50 | COVERED | `std::set<std::string>` _Tree op on m_resourceImmunities (survey-163:105). |
| 0x5F9810 | 82 | FUN_005f9810 | COVERED | MSVC STL vector<16-B POD> copy/append helper, first/last cursors at this+4/+8 (cluster-unassigned-b:24); callers 0x5D63B0/0x60A5C0/0x60B610/0x6F2D80/0x70AE20. |
| 0x44AED0 | 81 | RedBlackTree_Rotate | COVERED | red-black rotate, 84n cluster verdict (cluster-440000-44C3FF) — analyst name for the _Tree _Rotate family, no game code. |
| 0x44B180 | 81 | FUN_0044b180 | COVERED | _Tree glue (84n, cluster-440000-44C3FF). |
| 0x4C5BF0 | 81 | FUN_004c5bf0 | COVERED | `std::set<std::string>` _Tree op on m_resourceImmunities (survey-163:105). |
| 0x4C5D30 | 81 | FUN_004c5d30 | COVERED | `std::set<std::string>` _Tree op on m_resourceImmunities (survey-163:105). |
| 0x453590 | 80 | FUN_00453590 | COVERED | scalar deleting-dtor of a CMessage-family class (survey-170:128 — `0x453570†` real 0x453590, neighbours CMessageSetAreaExplored): 30-B-flag → real dtor → operator_delete pattern, compiler-generated for a class the tree ports with empty-brace dtors (src/CMessage.cpp). |
| 0x4C5E80 | 80 | StringContainer_Compare | COVERED | `std::set<std::string>` comparator (analyst name) for m_resourceImmunities — survey-163:105 names it exactly; src spells the member natively (src/CDerivedStats.h:617). |
| 0x7817B0 | 80 | CAlias::~CAlias | COVERED | exact marker over the empty dtor at src/CAlias.cpp:13; exe body is the implicit member teardown; sole caller 0x781790 (CAliasList). |
| 0x4436C0 | 79 | FUN_004436c0 | COVERED | D1 deleting-dtor calling CMoveList::ClearAll 0x4E71B0 + CObList_Destruct (84n, cluster-440000-44C3FF) — implicit teardown of a message class the tree spells with empty dtors + ported ClearAll (src/CMoveList.cpp). |
| 0x443810 | 79 | FUN_00443810 | COVERED | same flavor calling CImmunitiesEffect::ClearAll 0x4E6E80 (ported at src/CImmunities.cpp:26) + CObList_Destruct — survey-170:129 books it (`0x443860†` real 0x443810, immunities family). |
| 0x596870 | 78 | FUN_00596870 | COVERED | MSVC `std::deque<int>` internals (survey-163:653 lists it). |
| 0x7BB8F0 | 78 | FUN_007bb8f0 | COVERED | GLSetup vendor thunk: guards 0x906914/0x9074B0, forwards 2 args through IAT [0x8BBCD8] (cluster-unassigned-b:55). |
| 0x448580 | 77 | FUN_00448580 | COVERED | doubly-linked node unlink loop + operator_delete — _Tree/vector erase glue, sibling of 0x448630 (survey-98:77 "frees the old entries"); 84n-adjacent container mechanics. |
| 0x582980 | 77 | FUN_00582980 | COVERED | UnknownLock_Enter/Leave wrapper — MSVC STL `_Tree` lock internals of the projectile/effect containers (survey-163:654 lists it). |
| 0x425B80 | 76 | FUN_00425b80 | COVERED | scalar deleting-dtor of CSound delegating to the real dtor 0x7A8E20 (ported with a real body at src/CSound.cpp:71) + CString_Destruct — the survey-170 D0/D1 pattern for a ported class. |
| 0x4278E0 | 76 | FUN_004278e0 | COVERED | CBaldurEngine-family scalar dtor calling CUIManager::~CUIManager + CWarp::~CWarp (engine member teardown) — survey-170:130 books it (`0x4278C0†` real 0x4278E0). |
| 0x448630 | 76 | FUN_00448630 | COVERED | frees the old spell-list entries inside the out-of-line copy-assign (survey-98:77 walks this exact call); vector deallocate glue. |
| 0x4821C0 | 76 | CCreatureFile::~CCreatureFile | COVERED | exact marker over the empty dtor at src/CCreatureFile.cpp:8; exe body = CDimm::ReleaseResObject + CRes::CancelRequest + CResRef ops — the CResHelper<CResCRE> base-dtor template (src/CRes.h:74-81), same as 0x7B2DB0. |
| 0x5837D0 | 76 | FUN_005837d0 | COVERED | FUN_007f9ccb + UnknownLock Enter/Leave — MSVC deque<INT> internals (survey-163:654 lists it). |
| 0x7B5370 | 76 | C2DArray_Destruct | COVERED | three evidence-file parity waivers name it exactly: "the shared destructor body the four local CResHelper<...> destructors fold to" / "Ghidra's label for the instantiated CResHelper destructor" (429A90.md:7, 42ABA0.md:6, 42ADF0.md:6) — the src/CRes.h:74-81 template body. |
| 0x448680 | 72 | FUN_00448680 | COVERED | copies old elements during vector grow — spell-list copy-assign helper (survey-98:77 + cluster-unassigned-b:33). |
| 0x4537F0 | 70 | FUN_004537f0 | COVERED | 84m verdict: STR_RES / CResHelper templates, no game logic (84 batch evidence); listing shape is CSound::CSound initializer traffic. |
| 0x452F80 | 68 | FUN_00452f80 | COVERED | inlined at the call site: src/CGameAIBase.cpp:1672 comment "0x452F80: find the entry by area name (case-insensitive)"; body = strcmp walk over the area-entry list. |
| 0x44B1E0 | 67 | FUN_0044b1e0 | COVERED | _Tree glue (84n, cluster-440000-44C3FF). |
| 0x44B230 | 67 | UnknownContainer4_GetPrevious | COVERED | circular-list GetPrevious, 84n cluster verdict (cluster-440000-44C3FF) — analyst name for STL container internals, no game code. |
| 0x44B280 | 67 | FUN_0044b280 | COVERED | _Tree glue (84n, cluster-440000-44C3FF). |
| 0x4C4B20 | 67 | FUN_004c4b20 | COVERED | `std::set<int>` m_naturalImmunities _Tree op (survey-163:106 family). |
| 0x5CAE90 | 64 | FUN_005cae90 | COVERED | MSVC STL range-copy helper (cluster-unassigned-b:22); callers 0x5A69B0 (CInfGame) and 0x60BA30 (CScreenCreateChar) are tree-ported. |
| 0x40F120 | 63 | FUN_0040f120 | COVERED | scalar deleting-dtor of the CAIEventType-list node — survey-170:130 books it (`0x40F100†` real 0x40F120, vtable 0x85FAA8), test-delete-flag → real dtor → operator_delete. |
| 0x727C90 | 63 | CopySpellListEntries | COVERED | MSVC out-of-lined push_back copy loop — cluster-unassigned-b:33 rules the Ghidra name an analyst mislabel; sole call site 0x725A60 inside ported CGameSpriteSpellList::Add 0x725950 (src/CGameSpriteSpells.cpp:22). |
| 0x4464A0 | 61 | FUN_004464a0 | COVERED | _Tree glue (84n, cluster-440000-44C3FF). |
| 0x452BD0 | 61 | CVariable::CVariable | COVERED | exact marker over the empty ctor at src/CVariableHash.cpp:48 (also cited as a comment at src/CtrlAltDelete.cpp:260); exe body is zero-init only — the tree spells the class natively. |
| 0x449800 | 60 | FUN_00449800 | COVERED | _Tree glue (84n, cluster-440000-44C3FF). |
| 0x4C5AE0 | 60 | UnknownStatsStruct_Get | COVERED | survey-163:106 rules the analyst name a mislabel — `std::set<int>` lower_bound/find on m_naturalImmunities, not a stats getter; nil 0x8D13F0 (src/CDerivedStats.h). |
| 0x449840 | 59 | FUN_00449840 | COVERED | _Tree destruct-walk vs nil 0x8D13F4 — named as the erase/destruct helper inside the 84n-classified `std::set<INT>` assignment row (survey-98:81). |
| 0x44AA40 | 59 | FUN_0044aa40 | COVERED | callee of _Tree::erase 0x449010 in the 84n cluster table (cluster-440000-44C3FF:33) — rebalance/extract glue. |
| 0x4C54A0 | 59 | FUN_004c54a0 | COVERED | `std::set<void*>` free twin of 0x4C5410 (survey-163:104/335, tree member CGameEffectBase::field_58, src/CGameEffect.h:2106). |
| 0x582670 | 59 | FUN_00582670 | COVERED | already-ported projectile-family member (survey-163 "Already ported at the box" list) — src/CProjectile.cpp:5243 comment walks "each node's value through 0x582670, the node freed". |
| 0x5836B0 | 59 | FUN_005836b0 | COVERED | _Tree/list/lock internals of the projectile/effect containers (survey-163:654). |
| 0x448C00 | 56 | FUN_00448c00 | COVERED | vector move glue 0x448C00/0x448BD0 of the 0x24-byte CDamageReduction vector (survey-98:76/84 — named in both rows' callee chains). |
| 0x582230 | 56 | FUN_00582230 | COVERED | already-ported projectile-family member (survey-163 already-ported list) — src/CProjectileSingleTarget.h:142 comment names "0x582230 erase" as a helper thunk. |
| 0x582930 | 56 | FUN_00582930 | COVERED | _Tree/list/lock internals (survey-163:654). |
| 0x5F9870 | 56 | FUN_005f9870 | COVERED | `std::vector<CDamageReduction>::clear`: stride-0x24 element-dtor walk (0x445240) + operator_delete + first/last reset — same 0x24-struct vector family as survey-98:76-84; callers 0x5D6650/0x5D8EA0 are ported CInfGame clear paths. |
| 0x40FAD0 | 55 | CResHelper_Construct | COVERED | evidence 40FAD0.md: the common inlined CResRef construct Ghidra hoisted out — callers' locals express it as the plain C++ local (`CAreaFile areaFile;`, src/CScreenWorld.cpp call 0x693C81), "No standalone function was added". |
| 0x712370 | 55 | CCreatureFile::CCreatureFile | COVERED | exact marker over the empty ctor at src/CCreatureFile.cpp:3 — implicit default construction only; real work lives in ported GetData 0x7123B0 (src/CCreatureFile.cpp:12). |
| 0x44AD80 | 52 | CircularLinkedList_DeleteNode | COVERED | analyst name for STL node-free walk: listing is a prev/next unlink loop ending in operator_delete 0x7FC984 — same circular-list family as 0x587660/0x5876D0 (survey-163:655); 84n-neighborhood (b) verdict. |
| 0x4C4BF0 | 52 | FUN_004c4bf0 | COVERED | `std::bitset<256>::test(pos)` on m_spellStates (survey-163:107, src/CDerivedStats.h). |
| 0x45E390 | 51 | bitset | COVERED | the compiler's `std::bitset<256>::test` helper — src/CGameAIBase.cpp:8904 comment: "0x45E380/0x45E390 are the compiler's std::bitset<256>::test helpers (0x45E380 builds the {bitset, index} pair, 0x45E390 [tests it]". |
| 0x596B10 | 51 | FUN_00596b10 | COVERED | MSVC `std::deque<INT>` internals (survey-163:653, full 16-row list). |
| 0x596B50 | 49 | FUN_00596b50 | COVERED | MSVC `std::deque<INT>` internals (survey-163:653). |
| 0x727C30 | 49 | FUN_00727c30 | COVERED | `std::bitset<N>` bounds-check: `cmp esi, 0x20` then throw helper invalid_bitset 0x4C5790 (survey-163:168 bitset family) — VC6 set/test validation glue. |
| 0x583030 | 48 | FUN_00583030 | COVERED | _Tree/list/lock internals (survey-163:654); also a zero-caller vtable member of the dead static-lifetime class (survey-98:108). |
| 0x583440 | 47 | FUN_00583440 | COVERED | zero-caller vtable member of the dead static-lifetime class (survey-98:108) + _Tree/list/lock internals (survey-163:654). |
| 0x44ADC0 | 45 | FUN_0044adc0 | COVERED | node-field walk ([ecx+0xC] prev/next compares) — _Tree/circular-list glue, neighbor of 0x44ADF0 RedBlackTree_Rotate (84n (b)). |
| 0x720490 | 43 | FUN_00720490 | COVERED | GetDataSize, inlined at its ported call sites: src/CScreenCreateChar.cpp:4094/4117 ("NOTE: Uninline (GetDataSize, 0x720490)", "the same code as CCreatureFile's") and src/CInfGame.cpp:1696 ("NOTE: Inlined (0x720490)"). |
| 0x401000 | 42 | FUN_00401000 | COVERED | MSVC CRT array-iterate helper: takes (count, stride, fn ptr) and calls fn(this) per element in a dec/jne loop — the array-unwind trampoline survey-170's pattern map lists; callee of hundreds of scalar-dtor COMDATs (e.g. 0x6EF990). |
| 0x4490E0 | 42 | FUN_004490e0 | COVERED | operator_new(0x24) node/element allocation for the CDamageReduction vector/_Tree family (survey-98:76-84: 36-byte = 0x24 nodes). |
| 0x448700 | 40 | FUN_00448700 | COVERED | _Tree glue calling 0x449880 (84n-neighborhood (b), cluster-440000-44C3FF family). |
| 0x448C40 | 40 | UnknownContainerDerivedSpecial_Construct | COVERED | 0x24-struct special ctor delegating to UnknownContainerDerived_Construct 0x44A460 — CDamageReduction ctor family (survey-98:76-84, (b)). |
| 0x448DA0 | 40 | UnknownStatsStruct_Construct | COVERED | same 0x24-struct ctor family delegating to ConstructInner 0x44AA80 — analyst names, no game code. |
| 0x5829E0 | 40 | FUN_005829e0 | COVERED | _Tree/list/lock internals (survey-163:654). |
| 0x727DC0 | 39 | Find | COVERED | inlined singly-linked-list find-by-key ([eax+8] vs arg) — analyst label; serves ported CGameSprite callers 0x6F47F0 RemoveReplacementFromArea (src/CGameSprite.cpp:1500) and 0x6FF410 MoveToBack (src/CGameSprite.cpp:4166). |
| 0x4ECA80 | 37 | FUN_004eca80 | COVERED | ported CtrlAltDelete_SetAreaExplored — src/CtrlAltDelete.cpp:456-457 (ecx unread, tail-calls SetAreaExplored) + evidence 4ECA80.md. |
| 0x5828E0 | 37 | FUN_005828e0 | COVERED | _Tree/list/lock internals (survey-163:654). |
| 0x76C180 | 37 | FUN_0076c180 | COVERED | `_SpawnReleasePointer<CString>` template instantiation — src/CSpawn.cpp:1817 comment names it (listing: CString_Destruct + operator_delete + null store). |
| 0x76C1B0 | 37 | FUN_0076c1b0 | COVERED | `_SpawnReleasePointer<CSpawnPointVar>` instantiation — src/CSpawn.cpp:1818-1819 comment names it; CSpawnPointVar dtor 0x76C220 ported at src/CSpawn.cpp:1795. |
| 0x436D10 | 35 | FUN_00436d10 | DROP | MP session-flag predicate (bytes +0x1032/+0x1033 of the BaldurChitin singleton — same field evidence 42D860.md:43 tests); sole caller is ported CMessageHandler::AsynchronousUpdate 0x4EE020, whose MP fetch branch is omitted per ADR 0002 (src/CMessage.cpp:10386-10388) — CBaldurMessage/MP region, same family as dropped 0x436500/0x436C00. |
| 0x402980 | 34 | CResBinary_DecrementDemands | COVERED | semantics documented at src/CResBinary.h:15-16 ("clears 0x54 when the demand count reaches zero"); its Demand-NULL arm is the `pRes->Release()` the ported caller CVisualEffectFile::GetVEF 0x5545E0 spells (src/CVisualEffect.cpp:127-130; evidence 402940.md:40 pairs the call at 0x55461E). |
| 0x57AB40 | 34 | CSummonLimitStruct_Destruct | COVERED | CString/CObList/CPtrArray/C2DArray container instantiation (survey-163:656 lists it by name). |
| 0x596950 | 34 | FUN_00596950 | COVERED | MSVC `std::deque<INT>` internals (survey-163:653, full 16-row list). |
| 0x448550 | 33 | FUN_00448550 | COVERED | test+branch _Tree boolean helper (84n-neighborhood (b)); twin shape of 0x448AD0. |
| 0x448AD0 | 33 | FUN_00448ad0 | COVERED | test+branch _Tree boolean helper (84n-neighborhood (b)); survey-170's pattern map lists the 0x4485D0/0x448AC0 siblings as MSVC EH/container machinery. |
| 0x448BD0 | 33 | FUN_00448bd0 | COVERED | vector move glue 0x448C00/0x448BD0 (survey-98:76); listing = stride-0x24 element-dtor (0x445240) loop. |
| 0x4D35F0 | 32 | CRect_Construct | COVERED | the tree spells CRect natively — compat/mfc_geometry.h:95-99 `class CRect : public RECT` with SetRectEmpty/SetRect/CopyRect ctors; evidence 4D3100.md:214 lists it among the CPoint/CRect helpers. |
| 0x5297B0 | 32 | FUN_005297b0 | COVERED | CProjectileSparkleExplosion ctor — documented: "whose ctor 0x5297B0 ... forwards the resref to the exploding base" (src/CProjectileBAM.h:125-130) and "the sparkle-burst missiles (0x5297B0, CProjectileSparkleExplosion)" (src/CProjectile.cpp:1487); body = tail-call base ctor 0x52CCE0 + vtable 0x84D938 store. |
| 0x4051F0 | 31 | CMessage::~CMessage | COVERED | marker at src/CMessage.cpp:10300 over the empty dtor; NOTE :10296-10299 — the exe fn is the compiler's scalar deleting dtor (delete-flag test, inline vtable store, conditional operator_delete, `ret 4`), "No body to port"; evidence 4051F0.md. |
| 0x4EDF60 | 31 | CtrlAltDelete_JeffKAttacks | COVERED | ported — src/CtrlAltDelete.cpp:803; evidence 4EC390.md:64 lists it "In-tree". |
| 0x4EDF80 | 31 | CtrlAltDelete_JeffKDefends | COVERED | ported — src/CtrlAltDelete.cpp:811; evidence 4EDF80.md:13 "Ported in commit", same body as 0x4EDF60 with the "JeffK2" console string. |
| 0x769650 | 31 | CSpawnPoint::~CSpawnPoint | COVERED | exact marker over the empty dtor at src/CSpawn.cpp:1642; real teardown is the _SpawnReleasePointer helpers the class's list members use (src/CSpawn.cpp:1815-1825). |
| 0x7D9850 | 31 | FUN_007d9850 | COVERED | "force .raw extension" helper (strrchr '.' then overwrite with "raw" from 0x8BE3D4) inlined into its sole caller audioOpen 0x7D9870 — ported at src/music/audio.cpp:212. |
| 0x4010D0 | 30 | FUN_004010d0 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x4010F0 CResWED::~CResWED ported at src/CResWED.cpp:16 → operator_delete 0x7FC984; no separate body to port. |
| 0x4013D0 | 30 | FUN_004013d0 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x4013F0 CResUI::~CResUI ported at src/CResUI.cpp:12 → operator_delete 0x7FC984; no separate body to port. |
| 0x401580 | 30 | FUN_00401580 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x4015A0 CResItem::~CResItem ported at src/CResItem.cpp:14 → operator_delete 0x7FC984; no separate body to port. |
| 0x401A00 | 30 | FUN_00401a00 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x401A20 FUN_00401a20 (no // 0x marker — COMDAT teardown) → operator_delete 0x7FC984; no separate body to port. |
| 0x401EE0 | 30 | FUN_00401ee0 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x401F00 CResCRE::~CResCRE ported at src/CResCRE.cpp:11 → operator_delete 0x7FC984; no separate body to port. |
| 0x402240 | 30 | FUN_00402240 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x402260 CResCHR::~CResCHR ported at src/CResCHR.cpp:11 → operator_delete 0x7FC984; no separate body to port. |
| 0x402500 | 30 | FUN_00402500 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x402520 CResArea::~CResArea ported at src/CResArea.cpp:9 → operator_delete 0x7FC984; no separate body to port. |
| 0x4025A0 | 30 | FUN_004025a0 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x4025C0 CResGame::~CResGame ported at src/CResGame.cpp:9 → operator_delete 0x7FC984; no separate body to port. |
| 0x402680 | 30 | FUN_00402680 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x4026A0 CResStore::~CResStore ported at src/CResStore.cpp:9 → operator_delete 0x7FC984; no separate body to port. |
| 0x402730 | 30 | FUN_00402730 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x402750 CResDLG::~CResDLG ported at src/CResDLG.cpp:9 → operator_delete 0x7FC984; no separate body to port. |
| 0x4027D0 | 30 | FUN_004027d0 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x4027F0 CResWorldMap::~CResWorldMap ported at src/CResWorldMap.cpp:9 → operator_delete 0x7FC984; no separate body to port. |
| 0x402870 | 30 | FUN_00402870 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x402890 CResEffect::~CResEffect ported at src/CResEffect.cpp:9 → operator_delete 0x7FC984; no separate body to port. |
| 0x402910 | 30 | FUN_00402910 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x402930 CResBinary::~CResBinary ported at src/CResBinary.cpp:9 → operator_delete 0x7FC984; no separate body to port. |
| 0x405220 | 30 | FUN_00405220 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x405240 CMessageAddAction::~CMessageAddAction ported at src/CMessage.cpp:10652 → operator_delete 0x7FC984; no separate body to port. |
| 0x409350 | 30 | FUN_00409350 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x409370 CMessageSetTrigger::~CMessageSetTrigger ported at src/CMessage.cpp:19094 → operator_delete 0x7FC984; no separate body to port. |
| 0x40A260 | 30 | FUN_0040a260 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x40A3E0 CAIIdList::~CAIIdList ported at src/CAIIdList.cpp:25 → operator_delete 0x7FC984; no separate body to port. |
| 0x40F100 | 30 | FUN_0040f100 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x40F120 FUN_0040f120 (no // 0x marker — COMDAT teardown) → operator_delete 0x7FC984; no separate body to port. |
| 0x423740 | 30 | FUN_00423740 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x423760 FUN_00423760 (no // 0x marker — COMDAT teardown) → operator_delete 0x7FC984; no separate body to port. |
| 0x423770 | 30 | FUN_00423770 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x423790 FUN_00423790 (no // 0x marker — COMDAT teardown) → operator_delete 0x7FC984; no separate body to port. |
| 0x4278C0 | 30 | CBaldurEngine_004278c0 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x4278E0 FUN_004278e0 (no // 0x marker — COMDAT teardown) → operator_delete 0x7FC984; no separate body to port. |
| 0x4296B0 | 30 | FUN_004296b0 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x4296D0 FUN_004296d0 (no // 0x marker — COMDAT teardown) → operator_delete 0x7FC984; no separate body to port. |
| 0x43E070 | 30 | FUN_0043e070 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x43E090 CMessageDisplayText::~CMessageDisplayText ported at src/CMessage.cpp:13413 → operator_delete 0x7FC984; no separate body to port. |
| 0x43EA50 | 30 | CBaldurProjector_0043ea50 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x43EA70 CBaldurProjector::~CBaldurProjector ported at src/CBaldurProjector.cpp:257 → operator_delete 0x7FC984; no separate body to port. |
| 0x443470 | 30 | FUN_00443470 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x443420 CImmunitiesEffect::~CImmunitiesEffect ported at src/CImmunities.cpp:6 → operator_delete 0x7FC984; no separate body to port. |
| 0x4434E0 | 30 | FUN_004434e0 | COVERED | scalar deleting-dtor COMDAT (survey-170:120-140 pattern): 30-B flag-test → real dtor 0x443490 CImmunitiesAIType::~CImmunitiesAIType ported at src/CImmunities.cpp:58 → operator_delete 0x7FC984; no separate body to port. |
