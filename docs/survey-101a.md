# Survey: Task 101a — emu re-survey of the 157 never-emu-surveyed rows (list a)

Input: `~/.local/share/iwd2r/driver-scripts/task-101-rows-a.tsv` (157 rows; rows already
cased, Bart's classes, the multiplayer screen, library code and Bart-claimed rows
filtered out). Rubric and precedents: docs/survey-203-emu-4.md; fixture groups
G1..G9 + NOW-LAYOUT: docs/survey-emu-needstate.md §1-2; harness surface:
tools/emu/machine.py (480 cases in tools/emu/cases). SURVEY ONLY — no src/cases/
evidence edits.

Verdicts: **EMU** (drivable now; closest case to clone named), **TRIVIAL** (EMU,
constant/≤~12-byte body), **NEEDS-FIXTURE(x)** (one missing harness capability),
**SKIP-MP** (ADR 0002), **SKIP-OS** (DirectDraw/DirectSound/Win32/file/timing),
**SKIP-COVERED** (named test/replay already pins it), **BART** (reads
CInfGame/CGameSprite/CRuleTables state as its main input — Bart's Windows-oracle lane).

Status: in progress (rows 1-30 of 157).

| address | name | verdict | closest case / missing fixture | reason |
|---|---|---|---|---|
| 0x410b40 | CAIScriptFile::ParseTrigger | SKIP-COVERED | tests/test_dialog.cpp [dialog][data] | exemption says it parses dialog scripts through the resource manager's IDS lists; the dialog test pins the parse (same block as 0x4102B0 ParseOneLine) |
| 0x41df20 | CAIScriptFile::ReadToChar | EMU | c42aba0 (CString-arg fixtures) | body is a pure CString scan: (this unused, const CString& src 3-arg ret 0xc, char stop), walks src's buffer inline and appends via CString_operator_plus_equ 0x7FCFE6; only callees are CString_* — CString fixtures landed |
| 0x41dfe0 | CAIScriptFile::ReadAfterChar | EMU | c42aba0 (CString-arg fixtures) | cites row 0x41df20 (representative): same signature/body shape, callees CString_Find 0x7FD095 / CString_Right 0x7FA9F6 / operator= 0x7FCD57 only |
| 0x423800 | CBaldurChitin::Init | SKIP-OS | — | exemption: run-once engine bootstrap, not reachable from a headless fixture (window/DDraw/resource-manager bring-up) |
| 0x4242b0 | CBaldurChitin::MainAIThread | SKIP-OS | — | exemption: the AI thread's main loop; no fixture can run it (never-terminating thread loop) |
| 0x4258d0 | CBaldurChitin::OnMultiplayerSessionOpen | SKIP-MP | ADR 0002 | exemption: needs g_pBaldurChitin with a live session; session-open is the multiplayer path MP-removed under ADR 0002 |
| 0x44dc10 | CGameAIBase::ExecuteAction (290 and 291 arms) | SKIP-COVERED | 44DC10 kind: replay + tests/test_ai.cpp [ai][data] | row is kind: replay — the dispatcher's handlers are pinned by replay compare and the ai test; an emu case would re-pin a covered arm |
| 0x44dc10 | CGameAIBase::ExecuteAction (action 294 arm) | SKIP-COVERED | 44DC10 kind: replay + tests/test_ai.cpp [ai][data] | cites row above (same dispatcher row) |
| 0x4525cc | CGameAIBase::WaitAnimation | SKIP-COVERED | 44DC10 kind: replay (case 323 body) | not a function start: falls inside ExecuteAction — case 318 clear-flag branch + case 323 (action 0x143) body per 4525CC.md i072; covered by the dispatcher's replay row |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83s arms) | BART | representative for rows 11-30 | exemption: needs the game, its areas and the party; arms read CInfGame state (var map/party/stats/area) as main input = G6 composite = Bart lane |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83t arms) | BART | cites row 10 (representative) | same dispatcher, arms read CInfGame state |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83u arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83v arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83w arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83x arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83y arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 83z arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84a arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84b arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84c arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84d arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84e arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84f arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84g arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84h arms) | BART | cites row 10 | same |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84i arms) | BART | cites row 10 | same; 84i detect/detect-cone additionally deref the caller's area first (GetVisualRange) |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84j arms) | BART | cites row 10 | same; 84j TriggerSetGlobal/InParty read the CInfGame var map + party |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84k arm) | BART | cites row 10 | same; 84k GlobalBitGlobal reads the CInfGame global-variable map |
| 0x453840 | CGameAIBase::EvaluateStatusTrigger (Task 84l arms) | BART | cites row 10 | same (84l EvaluateStatusTrigger 0x4067/0x40E6 arms) |
| 0x453840 | CGameAIBase_EvaluateStatusTrigger | BART | cites row 10 (representative) | the function as a whole: exemption "needs the game, its areas and the party"; only the Global/GT/LT arms are test_ai-pinned, everything else reads CInfGame state |
