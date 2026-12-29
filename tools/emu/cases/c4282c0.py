"""0x4282C0 CBaldurEngine::OnLeftPanelButtonClick -- the left-panel button
dispatcher that routes a screen switch to the engine's screen engine
slots and, for the inventory, unpauses (evidence 4282C0.md).

Vanilla (exe disasm 0x4282C0..0x428620): `mov eax,[esp+4]; cmp eax,0xd;
ja 0x4285d4; jmp [eax*4+0x4285DC]` -- 14-entry jump table, holes
[1][2][3][10][11][12] and the ja path share the 0x4285d4 epilogue
(pop edi/esi; ret 4).  Arms read g_pBaldurChitin 0x8CF6DC:
case 0 world 0x1C88 -- SelectEngine ONLY (active==screen guard, then
`push screen; call [vt+0x2C]`, no GetSelectedCharacter/OnPortraitLClick
trio); case 4 spellbook 0x1C80, case 7 map 0x1C74, case 8 character
0x1C60 -- the trio `call [active_vt+0xD0]` (GetSelectedCharacter) ->
`push eax; mov ecx,screen; call [screen_vt+0xE0]` (OnPortraitLClick) ->
`push screen; call [active_vt+0x2C]` (SelectEngine); case 5 inventory
0x1C68 -- trio THEN `mov ecx,[chitin+0x1C68]; call 0x62CAA0`
(CScreenInventory::UnPauseGame, LAST); case 6 journal 0x1C6C -- clamp
chapter via helper 0x428620 called 2/2/4 times at the clamps/mid path
(`test eax,eax` lower clamp, `cmp ecx,[0x84C4E4]-1` upper, NUM_CHAPTERS
read FROM MEMORY), store `mov [journal+0x442],eax` (CGameJournal::
m_nChapter), then the trio; the clamp ORDER is exe min(max(0,f),NUM-1)
(fixed in ours -- the old max(min(f,NUM-1),0) called the getter a
different number of times and stored a different chapter under VC6's
double-evaluating macros: s15 chrets [-5,0,100,7] DIFFed calls 6/5
store 100/0 pre-fix); case 9 options 0x1C78 -- trio, byte store
`mov byte [options+0xE92],0` (m_bFromMainMenu), then SEL; case 13 --
`mov ecx,[0x8CF6D8]` (g_pChitin); provider gate `mov eax,[0x85E65C]
(SERV_PROV_NULL, read FROM MEMORY) vs `mov edx,[ecx+0x96e]`
(CChitin::cNetwork.m_nServiceProvider -- the getter INLINED); SP arm
screen [chitin+0x1C94]: store `mov dword [screen+0x45C],2`
(CScreenSinglePlayer field_45C), `push 2; call 0x663C90`
(CScreenSinglePlayer::StartSinglePlayer), then SEL.  The exe arms run
NO live getters -- GetActiveEngine/GetObjectGame/GetServiceProvider are
all inlined singleton loads; ours (src/CBaldurEngine.cpp:767) calls the
real getters (ILT 0x403ea9/0x40ca18/0x412df0/0x41d840/0x40f344/
0x4016b8) -- live calls produce NO stub events on either side, so the
compare is unaffected; only the six stubbed seams emit events.

KEPT DIVERGENCE (documented, not driven): exe arm 13's provider !=
SERV_PROV_NULL branch (screen [chitin+0x1C90], StartMultiPlayer
0x64DDB0, CScreenMultiPlayer) has no ours counterpart -- CScreenMulti-
Player was ruled DROP in survey-159:99 (ADR trimming), ours carries no
m_pEngineMultiPlayer member.  Provider is planted == SERV_PROV_NULL in
every set, so the branch is never entered on either side.

Fixture shape -- synthetic vtable page V: the exe/ours engines dispatch
SelectEngine/GetSelectedCharacter/OnPortraitLClick through vptr slots
at DIFFERENT RVAs (exe +0x2C/+0xD0/+0xE0, ours +0x24/+0xC8/+0xD8), so
one zeroed 0x100 page allocated FIRST (identical address both sides)
gets all six slot values written pre-start; every engine + screen
object is planted vptr=V.  The six slot values are the stub triggers.

Base shifts (heap is ONE flat compare region; blk_alloc is
deterministic across sides and rounds each base to 8, so UNEQUAL sizes
would shift every later base -- instead both journal blks are the same
0x462 and the two field drifts are compensated by the planted OBJECT
pointers): CScreenJournal drift (exe m_nChapter 0x442, ours 0x440) ->
exe journal object at blk base J, ours at J+2, so both chapter stores
land at J+0x442; CScreenSinglePlayer drift the other way (exe field_45C
0x45C, ours 0x46C) -> with equal journal sizes the SP base S is equal
too, so exe SP object at S+0x10, ours at S, and both field stores land
at S+0x46C.  All other offsets equal the exe absolutes (PDB-probed
0x3c4/0x1c54/0x1c60-0x1c88/0x96e/0xe92) but are still resolved LIVE via
layout.our_offsets/nested_offset -- no ours-side hard-coding.  The exe
literals are frozen from the listing.

Stubs -- six seams, 'code' kind (EIP hook at the entry; ours-side stubs
target the map-resolved REAL bodies, ours' calls go through bare-jmp
ILT thunks so the hook sees the handler's return address and ECX
exactly -- c7acc40 precedent).  ECX/arg mask matrix (arg_masks[0]=ECX,
None=compared, 0=masked): GetCurrentChapter [None] (ECX = m_pObjectGame
both sides -- exe inline load, ours live GetObjectGame); UnPauseGame
[None] (ECX = inventory screen, unshifted); StartSinglePlayer [0, None]
(ECX = SP screen, base-shifted; stack arg 2 compared); SelectEngine
[None, 0] (ECX = active engine compared; arg = target screen masked --
shifted in the journal/SP arms); GetSelectedCharacter [None] (ECX =
active engine); OnPortraitLClick [0, None] (ECX = screen masked; arg =
GSC's return, compared).  Exe-side SelectEngine/GSC/OPC triggers are
the 12 padding bytes 0x428614-0x42861F between the jump table and the
helper 0x428620 -- never executed by the exe itself (the table jump and
the ja both bypass them), safe hook addresses; ours' triggers are the
real CBaldurEngine method bodies the vtable slots point at.

No Catch2 test: the handler needs a live chitin + six engine singletons
+ a vtable dispatch; THIS differential case is the verification (s04
catches journal store-offset/order rot, s09 the options byte store,
s12 the SP arm -- store offset, StartSinglePlayer arg, SEL order).

Sets -- defaults btn per name, chapter=3, optseed=0xAA:
  s01 btn 0                world: SEL only, no trio
  s02 btn 4                spellbook: trio
  s03 btn 5                inventory: trio THEN UnPauseGame (order)
  s04 btn 6 chapter 3      journal mid path: 4 helper calls, store 3, trio
  s05 btn 6 chapter 9      upper clamp: 2 calls, store NUM_CHAPTERS-1=6
  s06 btn 6 chapter -3     lower clamp: 2 calls, store 0
  s07 btn 7                map: trio
  s08 btn 8                character: trio
  s09 btn 9                options: trio + byte store 0xE92 0xAA->0 + SEL
  s10 btn 2                table hole -> epilogue, zero calls
  s11 btn 20               ja path -> epilogue, zero calls
  s12 btn 13               SP arm: provider gate, store field_45C 2,
                           StartSinglePlayer(2), SEL
  s13 btn 6 guard          journal screen IS active: guard je, zero calls
  s14 btn 13 guard         SP screen IS active: guard je, zero calls
  s15 btn 6 chrets         mixed GetCurrentChapter rets [-5,0,100,7]:
                           clamp ORDER probe (exe re-calls in max else-arm)
"""

import struct
from pathlib import Path

import layout

# exe-side seams, frozen listing literals (evidence 4282C0.md).
EXE_ACTIVE_ENGINE = 0x3C4       # CChitin::pActiveEngine
EXE_OBJECT_GAME = 0x1C54        # CBaldurChitin::m_pObjectGame
EXE_ENGINE_WORLD = 0x1C88       # CBaldurChitin::m_pEngineWorld
EXE_ENGINE_SPELLBOOK = 0x1C80   # CBaldurChitin::m_pEngineSpellbook
EXE_ENGINE_INVENTORY = 0x1C68   # CBaldurChitin::m_pEngineInventory
EXE_ENGINE_JOURNAL = 0x1C6C     # CBaldurChitin::m_pEngineJournal
EXE_ENGINE_MAP = 0x1C74         # CBaldurChitin::m_pEngineMap
EXE_ENGINE_CHARACTER = 0x1C60   # CBaldurChitin::m_pEngineCharacter
EXE_ENGINE_OPTIONS = 0x1C78     # CBaldurChitin::m_pEngineOptions
EXE_ENGINE_SINGLE = 0x1C94      # CBaldurChitin::m_pEngineSinglePlayer
EXE_NETPROV = 0x96E             # &CChitin::cNetwork.m_nServiceProvider (getter inlined)
EXE_NUM_CHAPTERS = 0x84C4E4     # CGameJournal::NUM_CHAPTERS (read FROM MEMORY)
EXE_SERV_PROV_NULL = 0x85E65C   # CNetwork::SERV_PROV_NULL (read FROM MEMORY)
EXE_JOURNAL_CHAPTER = 0x442     # CScreenJournal::m_nChapter (drift +2)
EXE_OPTIONS_FROMMAIN = 0xE92    # CScreenOptions::m_bFromMainMenu (byte)
EXE_SP_FIELD45C = 0x45C         # CScreenSinglePlayer field_45C (drift -0x10)
EXE_CURRENT_CHAPTER = 0x428620  # the clamp helper the exe calls 2-4x
EXE_UNPAUSE = 0x62CAA0          # CScreenInventory::UnPauseGame
EXE_START_SINGLE = 0x663C90     # CScreenSinglePlayer::StartSinglePlayer
# exe-side vtable-dispatch triggers: padding AFTER the 14-entry jump
# table (0x4285DC..0x428614) and BEFORE the helper -- never executed.
EXE_SEL_TRIGGER = 0x428614      # [vt+0x2C] SelectEngine
EXE_GSC_TRIGGER = 0x428618      # [vt+0xD0] GetSelectedCharacter
EXE_OPC_TRIGGER = 0x42861C      # [vt+0xE0] OnPortraitLClick
# ours vtable slot RVAs differ: +0x24/+0xC8/+0xD8 (vs exe +0x2C/+0xD0/+0xE0)
OURS_SEL_SLOT = 0x2C
OURS_GSC_SLOT = 0xD0
OURS_OPC_SLOT = 0xE0
EXE_SEL_SLOT = 0x2C
EXE_GSC_SLOT = 0xD0
EXE_OPC_SLOT = 0xE0
# base-shift arithmetic (docstring): journal exe object at J, ours at
# J+2; SP exe object at S+0x10, ours at S.
JOURNAL_SHIFT = 2
SP_SHIFT = 0x10

CASE = {
    'name': 'CBaldurEngine::OnLeftPanelButtonClick',
    'short': '0x4282C0 OnLeftPanelButtonClick',
    'exe': 0x4282C0,
    'ours': ('map', '?OnLeftPanelButtonClick@CBaldurEngine@@QAEXI@Z'),
    'convention': 'thiscall',
    # `this` is a FREE slot: the exe reads the button id at [esp+4] and
    # never touches ECX; ours reads [ebp+8] and never touches ECX either
    'this_class': 'CBaldurEngine',
    'this_size': 0x40,
    'members': ('m_nSelectedCharacter',),
    'field_mapped': True,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'numchapters_orig': EXE_NUM_CHAPTERS,
        'numchapters_ours': ('map', '?NUM_CHAPTERS@CGameJournal@@2HB'),
        'spnull_orig': EXE_SERV_PROV_NULL,
        'spnull_ours': ('map', '?SERV_PROV_NULL@CNetwork@@2HB'),
        'curchap_orig': EXE_CURRENT_CHAPTER,
        'curchap_ours': ('map', '?GetCurrentChapter@CInfGame@@QAEHXZ'),
        'unpause_orig': EXE_UNPAUSE,
        'unpause_ours': ('map', '?UnPauseGame@CScreenInventory@@QAEXXZ'),
        'ssplayer_orig': EXE_START_SINGLE,
        'ssplayer_ours': ('map', '?StartSinglePlayer@CScreenSinglePlayer@@QAEXH@Z'),
        'sel_orig': EXE_SEL_TRIGGER,
        'sel_ours': ('map', '?SelectEngine@CBaldurEngine@@UAEXPAVCWarp@@@Z'),
        'gsc_orig': EXE_GSC_TRIGGER,
        'gsc_ours': ('map', '?GetSelectedCharacter@CBaldurEngine@@UAEHXZ'),
        'opc_orig': EXE_OPC_TRIGGER,
        'opc_ours': ('map', '?OnPortraitLClick@CBaldurEngine@@UAEXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    # identical size/sequence both sides -> identical addresses; the two
    # field drifts are compensated by the j_obj/sp_obj pointer plants
    # (docstring base shifts), NOT by size shifts
    vpage = blk_alloc(0x100)
    chitin = blk_alloc(0x2000)
    this = blk_alloc(0x40)
    active = blk_alloc(0x40)
    game = blk_alloc(0x40)
    world = blk_alloc(0x40)
    spell = blk_alloc(0x40)
    inv = blk_alloc(0x40)
    map_ = blk_alloc(0x40)
    char_ = blk_alloc(0x40)
    opt = blk_alloc(0x40)
    btn = blk_alloc(8)
    journal = blk_alloc(0x462)
    sp = blk_alloc(0x490 if side == 'orig' else 0x480)  # last alloc
    j_obj = journal if side == 'orig' else journal + JOURNAL_SHIFT
    sp_obj = sp + SP_SHIFT if side == 'orig' else sp

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('dwButtonId', btn, 4, 'val')])
    m.set_arg('dwButtonId', 0, struct.pack('<I', inp['btn']))

    # per-side layout: exe absolutes frozen (listing-verified); ours ALL
    # live from the build PDB (most happen to equal the exe absolutes,
    # but never hard-code that)
    if side == 'orig':
        a_active = EXE_ACTIVE_ENGINE
        a_world = EXE_ENGINE_WORLD
        a_spell = EXE_ENGINE_SPELLBOOK
        a_inv = EXE_ENGINE_INVENTORY
        a_journal = EXE_ENGINE_JOURNAL
        a_map = EXE_ENGINE_MAP
        a_char = EXE_ENGINE_CHARACTER
        a_opt = EXE_ENGINE_OPTIONS
        a_single = EXE_ENGINE_SINGLE
        a_game = EXE_OBJECT_GAME
        a_netprov = EXE_NETPROV
        j_chapter = EXE_JOURNAL_CHAPTER
        o_frommain = EXE_OPTIONS_FROMMAIN
        sp_field = EXE_SP_FIELD45C
        sel_slot, gsc_slot, opc_slot = EXE_SEL_SLOT, EXE_GSC_SLOT, EXE_OPC_SLOT
    else:
        bchitin = layout.our_offsets(pdb, 'CBaldurChitin')
        a_active = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        a_world = bchitin['m_pEngineWorld'][0]
        a_spell = bchitin['m_pEngineSpellbook'][0]
        a_inv = bchitin['m_pEngineInventory'][0]
        a_journal = bchitin['m_pEngineJournal'][0]
        a_map = bchitin['m_pEngineMap'][0]
        a_char = bchitin['m_pEngineCharacter'][0]
        a_opt = bchitin['m_pEngineOptions'][0]
        a_single = bchitin['m_pEngineSinglePlayer'][0]
        a_game = bchitin['m_pObjectGame'][0]
        a_netprov = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_nServiceProvider'))
        j_chapter = layout.our_offsets(pdb, 'CScreenJournal')['m_nChapter'][0]
        o_frommain = layout.our_offsets(pdb, 'CScreenOptions')['m_bFromMainMenu'][0]
        sp_field = layout.our_offsets(pdb, 'CScreenSinglePlayer')['field_45C'][0]
        sel_slot, gsc_slot, opc_slot = OURS_SEL_SLOT, OURS_GSC_SLOT, OURS_OPC_SLOT

    # both chitin globals -> the chitin blk (CBaldurChitin derives from
    # CChitin; the exe arms load 0x8CF6DC for engine slots and case 13
    # loads 0x8CF6D8 for cNetwork -- same object)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    for off, val in ((a_active, active), (a_world, world), (a_spell, spell),
                     (a_inv, inv), (a_journal, j_obj), (a_map, map_),
                     (a_char, char_), (a_opt, opt), (a_single, sp_obj),
                     (a_game, game)):
        m.uc.mem_write(chitin + off, struct.pack('<I', val))
    m.uc.mem_write(chitin + a_netprov, struct.pack('<I', 0))  # == SERV_PROV_NULL
    m.uc.mem_write(addrs['numchapters_' + side], struct.pack('<I', 7))
    m.uc.mem_write(addrs['spnull_' + side], struct.pack('<I', 0))

    # guard sets plant the guard screen AS active (per-side pointer)
    active_val = active
    if inp.get('guard') == 'journal':
        active_val = j_obj
    elif inp.get('guard') == 'sp':
        active_val = sp_obj
    m.uc.mem_write(chitin + a_active, struct.pack('<I', active_val))

    # vptr plants + the synthetic vtable page: slot values are the stub
    # triggers (exe padding addresses / ours real method bodies)
    for obj in (active, world, spell, inv, j_obj, map_, char_, opt, sp_obj):
        m.uc.mem_write(obj, struct.pack('<I', vpage))
    m.uc.mem_write(vpage + sel_slot, struct.pack('<I', addrs['sel_' + side]))
    m.uc.mem_write(vpage + gsc_slot, struct.pack('<I', addrs['gsc_' + side]))
    m.uc.mem_write(vpage + opc_slot, struct.pack('<I', addrs['opc_' + side]))

    # options sentinel seed (pre-start, not compared) makes the arm's
    # 0 store observable; journal/SP stores are the runtime detectors
    m.uc.mem_write(opt + o_frommain, struct.pack('<B', inp.get('optseed', 0xAA)))

    chap = {'name': 'CInfGame::GetCurrentChapter', 'kind': 'code',
            'addr': addrs['curchap_' + side], 'conv': 'thiscall',
            'nargs': 0, 'pop': 0, 'arg_masks': [None],
            'default': {'ret': inp.get('chapter', 3)}}
    if inp.get('chrets'):
        # scripted per-call rets (exhaust to 0) expose the clamp evaluation
        # ORDER: exe = min(max(0,f),NUM-1) (re-calls in the max's else arm,
        # 0x428367 jge / 0x4283af), ours was max(min(f,NUM-1),0).
        chap['rets'] = list(inp['chrets'])
    m.add_stub(chap)
    m.add_stub({'name': 'CScreenInventory::UnPauseGame', 'kind': 'code',
                'addr': addrs['unpause_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None]})
    m.add_stub({'name': 'CScreenSinglePlayer::StartSinglePlayer', 'kind': 'code',
                'addr': addrs['ssplayer_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None]})
    m.add_stub({'name': 'CBaldurEngine::SelectEngine', 'kind': 'code',
                'addr': addrs['sel_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0]})
    m.add_stub({'name': 'CBaldurEngine::GetSelectedCharacter', 'kind': 'code',
                'addr': addrs['gsc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 5}})
    m.add_stub({'name': 'CBaldurEngine::OnPortraitLClick', 'kind': 'code',
                'addr': addrs['opc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None]})
    return m


SETS = {
    's01-world': dict(btn=0),
    's02-spellbook': dict(btn=4),
    's03-inventory': dict(btn=5),
    's04-journal-mid': dict(btn=6, chapter=3),
    's05-journal-high': dict(btn=6, chapter=9),
    's06-journal-negative': dict(btn=6, chapter=-3),
    's07-map': dict(btn=7),
    's08-character': dict(btn=8),
    's09-options': dict(btn=9),
    's10-hole-2': dict(btn=2),
    's11-ja-20': dict(btn=20),
    's12-single-player': dict(btn=13),
    's13-journal-guard': dict(btn=6, guard='journal'),
    's14-sp-guard': dict(btn=13, guard='sp'),
    # mixed per-call GetCurrentChapter rets: the clamp ORDER diverges.
    # exe min(max(0,f),6): c1=-5 -> 0 (1 call), 0<6 -> re-eval max: c2=0
    # (>=0, jge taken) -> c3=100 -> store 100.  3 calls.
    # ours max(min(f,6),0) (pre-fix): c1=-5 < 6 -> c2=0 (2 calls),
    # 0 > 0 false -> store 0.  2 calls, store 0.  DIFF (order bug).
    's15-journal-mixed': dict(btn=6, chrets=[-5, 0, 100, 7]),
}
