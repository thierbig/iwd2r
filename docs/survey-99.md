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
