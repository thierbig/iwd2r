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
