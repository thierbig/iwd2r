"""differential emu case: CGameObject::FloatText (0x4C80E0).

Spec from the exe listing (0x4c80e0, verified instruction-by-instruction)
against ours' ?FloatText@CGameObject@@QAEXIHH@Z (map 0x596A40, CGameObject.obj).

FloatText(UINT strRef, int x, int y) floats a TLK string over the object.
The arms driven by these sets, in exe order:

  - pos gate: exit iff m_pos.x == -1 AND m_pos.y == -1 (two compares, the
    second only reached when x == -1 -- pos-x-only / pos-y-only pin the &&
    shape: either non-(-1) coordinate continues into the body).
  - strRes local: default STR_RES ctor (exe real call 0x7A8BB0; ours ctor
    itself inlined, but its embedded CSound member ctor IS a real call on
    both sides) then, on every post-ctor exit, the STR_RES dtor tail
    (exe 0x7A8E20 + CString dtor 0x7FCC1A).  The embedded CSound ctor/dtor
    is STUBBED both sides (see stub policy): its real body stores
    &chitin->soundMixer into the per-image static CSound::m_pSoundMixer
    (exe BSS 0x9060EC / ours ??m_pSoundMixer@CSound -- proved with a
    mem-write hook: orig `mov [0x9060EC], ecx` @0x7A8C0C, ours
    `mov [0xEEEA7C], eax` @0x7D1B46, both values chitin+0x3C8, i.e. the
    CChitin::m_soundMixer offset agrees across the rebuild).
  - provider gate: [g_pChitin+0x96E] (CChitin::cNetwork.m_nServiceProvider)
    vs the image constant 0 -- planted 0, so the hosting-byte read +
    Sleep(0x19) arm (IAT 0x8472C4) is skipped on both sides.
  - field_1C gate: nonzero would walk the area's float-text list via
    GetShare 0x599A50 (SHARED 4 / DENIED 5 / SUCCESS 0, RemoveFromArea
    vcall) -- NOT driven here (machine.py has no out-param write action and
    a DENIED script would loop); every set plants field_1C == 0.
  - strRef gate: strRef == 0 -> [this+field_1C] = 0 and exit (the only
    tracked write in the case, field-mapped: exe +0x1C -> ours live).
  - area gate: m_pArea vs m_gameAreas[visibleArea] (game+0x37E0 byte,
    game+0x37E2 dword[] exe / live ours PDB offsets) -- pointer compare
    only; wrong-area plants visibleArea 1 over a NULL slot -> silent exit.
  - Fetch: CTlkTable::Fetch(strRef, &strRes) (exe 0x7941D0, ours map) --
    STUBBED both sides, rets [0], recorded (this and &strRes masked:
    receiver = chitin+exe 0x1CAC vs chitin+ours m_cTlkTable, strRes is a
    per-side stack local).  Its stub writes nothing, so the strRes szText
    keeps the empty CString both sides -> the nDataLength==0 gate
    (exe [pData-8]) exits before TrimLeft/GetObjectType/opnew/DisplayName.

Everything past the empty-text gate (TrimLeft 0x7FAF47, GetObjectType
vcall, opnew 0x7FC95B + CGameText ctor 0x4CB340 cascade, dup-float gate,
IsOnScreen, GetName/DisplayText, id swap, SetPositionInView) is out of
these sets' reach: it needs a real TLK plant and the full CGameText
AddToArea chain -- documented uncovered, not stubbed-away.

stub policy: Fetch is the ONLY recorded stub with effects, symmetric both
sides; CSound ctor/dtor are stubbed COMPARED both sides (c428ad0
precedent -- their real bodies' per-image-static store can never match).
The rest of the exe-side STR_RES ctor/dtor and CString dtor run REAL
(their writes are stack-lane locals + the locked afxEmptyString header at
0x8C176C -- refcount -1 so no free); the CRT/Interlocked slots they
could reach are pre-stubbed inline_ok defensively (opnew 0x7FC95B, malloc
0x7E9772, opdel 0x7FC984, free 0x7E9689, InterlockedIncrement 0x847138 /
InterlockedDecrement 0x847140 -- never hit with the locked empty string).
Ours inlines its STR_RES ctor/dtor and calls only the real CSound
ctor/dtor (stubbed to match): its default CString points at its own
static empty header (nDataLength 0 at [-8], same VC6 CStringData layout
the empty gate reads).

fixture: deterministic blobs at identical addresses both sides
(BLK_PTR reset per build) -- this, CBaldurChitin stand-in (g_pBaldurChitin
-> blob; game seam: exe reads [chitin+0x1C54] itself, ours through its
inlined getter over [chitin+m_pObjectGame]), a bare CChitin stand-in for
g_pChitin (provider dword 0 at each side's live cNetwork offset), CInfGame
game blob (m_visibleArea byte, m_gameAreas[0] = area, [1] = 0), and a
g3.CGameArea blob planted with g3.plant_area (unread by these arms -- the
area gate compares the pointer -- but planted so the G3-AREA fixture
asserts ours' visibility-map offsets fit).  this-lane plants at per-side
live offsets: m_pos (CPoint), m_pArea, field_1C 0, m_id 0x1234.  The three
stack args (strRef, x, y) are value args through 4-byte 'val' arg_blocks
(Machine pushes each slot's CONTENT -- the c480c00 *pData pattern); x/y
are dead until the CGameText path, planted arbitrary.
"""
import struct
from pathlib import Path

import g3

EXE_FETCH = 0x7941D0            # CTlkTable::Fetch (orig)
EXE_GPB = 0x8CF6DC              # g_pBaldurChitin (orig)
EXE_GPC = 0x8CF6D8              # g_pChitin (orig)
EXE_CH_GAME = 0x1C54            # exe CBaldurChitin::m_pObjectGame
EXE_PROVIDER = 0x96E            # exe CChitin::cNetwork.m_nServiceProvider
EXE_VIS_AREA = 0x37E0           # exe CInfGame::m_visibleArea (BYTE)
EXE_GAME_AREAS = 0x37E2         # exe CInfGame::m_gameAreas[]

CHITIN_SZ = 0x1C80              # CBaldurChitin stand-in
CH2_SZ = 0x1100                 # bare CChitin stand-in (provider byte)
GAME_SZ = 0x3A00                # CInfGame stand-in

CASE = {
    'name': 'CGameObject::FloatText',
    'short': 'floating-text gates: pos == (-1,-1) exit, provider/hosting '
             'skip, field_1C list walk skipped (0), strRef == 0 -> '
             'field_1C = 0 write, area-pointer gate, Fetch stub -> empty '
             'TLK text exit',
    'exe': 0x4C80E0,
    'ours': ('map', '?FloatText@CGameObject@@QAEXIHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x620,         # exe measures 0x6E; headroom for the plants
    'members': ('m_pos', 'm_pArea', 'field_1C', 'm_id'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'gpb_orig': EXE_GPB,
        'gpb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gpc_orig': EXE_GPC,
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'fetch_orig': EXE_FETCH,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'snd_orig': 0x7A8BB0,
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'sndd_orig': 0x7A8E20,
        'sndd_ours': ('map', '??1CSound@@UAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    # build() is exec'd without module globals -- keep constants local
    EXE_CH_GAME = 0x1C54
    EXE_PROVIDER = 0x96E
    EXE_VIS_AREA = 0x37E0
    EXE_GAME_AREAS = 0x37E2
    CHITIN_SZ = 0x1C80
    CH2_SZ = 0x1100
    GAME_SZ = 0x3A00
    from machine import (BLK_LO, BLK_PTR, HEAP_LO, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(CHITIN_SZ)
    ch2 = blk_alloc(CH2_SZ)
    game = blk_alloc(GAME_SZ)
    area = blk_alloc(g3.AREA_SZ)
    sr1, sr2, sr3 = blk_alloc(4), blk_alloc(4), blk_alloc(4)

    m = Machine(side, pe, a('orig' if side == 'orig' else 'ours'),
                CASE['convention'], this, size,
                [('strRef', sr1, 4, 'val'), ('x', sr2, 4, 'val'),
                 ('y', sr3, 4, 'val')])

    # ---- live layout: exe literals from the listing, ours from the PDB --
    if side == 'orig':
        ch = EXE_CH_GAME
        prov = EXE_PROVIDER
        vis_area = EXE_VIS_AREA
        areas = EXE_GAME_AREAS
    else:
        import layout
        bo = layout.our_offsets(pdb, 'CBaldurChitin')
        cc = layout.our_offsets(pdb, 'CChitin')
        gi = layout.our_offsets(pdb, 'CInfGame')
        ch = bo['m_pObjectGame'][0]
        prov = layout.nested_offset(pdb, 'CChitin',
                                    ('cNetwork', 'm_nServiceProvider'))
        vis_area = gi['m_visibleArea'][0]
        areas = gi['m_gameAreas'][0]
        assert ch + 4 <= CHITIN_SZ
        assert prov + 4 <= CH2_SZ
        assert max(vis_area, areas) + 8 <= GAME_SZ

    # ---- globals: g_pBaldurChitin -> chitin -> game; g_pChitin -> ch2 ----
    m.uc.mem_write(a('gpb_' + side), pack('<I', chitin))
    m.uc.mem_write(chitin + ch, pack('<I', game))
    m.uc.mem_write(a('gpc_' + side), pack('<I', ch2))
    m.uc.mem_write(ch2 + prov, pack('<I', 0))   # provider 0: skip Sleep arm

    # ---- area blob (unread by these arms; g3 fixture asserts the fit) ---
    g3.plant_area(m, side, area, inp, g3.area_offsets(side, pdb), game=game)

    # ---- CInfGame: visibleArea + m_gameAreas ----------------------------
    m.uc.mem_write(game + vis_area, pack('<B', inp['visible']))
    m.uc.mem_write(game + areas, pack('<I', area))
    m.uc.mem_write(game + areas + 4, pack('<I', 0))

    # ---- this-lane plants, each side's live offsets ----------------------
    off = ctx['off'][side]
    m.set_this(off['m_pos'], pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_pArea'], pack('<I', area))
    m.set_this(off['field_1C'], pack('<i', 0))
    m.set_this(off['m_id'], pack('<I', 0x1234))

    # ---- stack args (value args: Machine pushes the slot content) --------
    m.uc.mem_write(sr1, pack('<I', inp['strref']))
    m.uc.mem_write(sr2, pack('<i', inp['x']))
    m.uc.mem_write(sr3, pack('<i', inp['y']))

    # ---- stubs ------------------------------------------------------------
    m.add_stub({'name': 'Fetch', 'kind': 'code', 'addr': a('fetch_' + side),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, 0], 'rets': [0]})
    # CSound ctor/dtor (embedded in the STR_RES local): compared, symmetric
    # -- the real bodies store &chitin->soundMixer into the per-image
    # static CSound::m_pSoundMixer, a BSS address that can never match
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code', 'addr': a('snd_' + side),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code', 'addr': a('sndd_' + side),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    if side == 'orig':
        # defensive: what the REAL STR_RES ctor/dtor / CString dtor could
        # reach; the locked afxEmptyString header (-1) makes them dead in
        # these sets, and inline_ok keeps them out of the compared streams
        m.add_stub({'name': 'opnew', 'kind': 'code', 'addr': 0x7FC95B,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'rets': [HEAP_LO + 0x8000],
                    'inline_ok': True})
        m.add_stub({'name': 'malloc', 'kind': 'code', 'addr': 0x7E9772,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'rets': [HEAP_LO + 0xA000],
                    'inline_ok': True})
        m.add_stub({'name': 'opdel', 'kind': 'code', 'addr': 0x7FC984,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'free', 'kind': 'code', 'addr': 0x7E9689,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'InterlockedIncrement', 'kind': 'iat',
                    'addr': 0x847138, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [None], 'rets': [1],
                    'inline_ok': True})
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': 0x847140, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [None], 'rets': [1],
                    'inline_ok': True})
    return m


# pos (100,200) passes the gate; strRef nonzero; visibleArea 0 over
# m_gameAreas[0] = area; x/y dead until the CGameText path
W = dict(strref=0x1F2F, px=100, py=200, visible=0, x=5, y=7)

SETS = {
    # pos gate: both coordinates -1 -> exit before the strRes ctor
    'no-pos': dict(W, px=-1, py=-1),
    # x == -1 but y != -1: the second compare is reached and passes
    'pos-x-only': dict(W, px=-1),
    # y == -1 with x != -1: the y compare is never reached (jne taken)
    'pos-y-only': dict(W, py=-1),
    # strRef == 0: field_1C = 0 (the only tracked write) and exit
    'no-strref': dict(W, strref=0),
    # visibleArea 1 -> m_gameAreas[1] = 0 != m_pArea: silent exit, no Fetch
    'wrong-area': dict(W, visible=1),
    # full gate chain to the Fetch stub; empty text -> exit before TrimLeft
    'empty-text': dict(W),
}
