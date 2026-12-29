"""CGameArea::GetNearestTravelTrigger -- exe 0x46C9E0 vs ours
(CGameArea::GetNearestTravelTrigger, MSVC RelWithDebInfo; exe listing
/tmp/t97e/b10-list.txt, ours entry in iwd2r.map).

Walks m_lVertSortBack (MFC CTypedPtrList, ints disguised as pointers),
asks CGameObjectArray::GetShare for each id and keeps the nearest
TYPE_TRIGGER with m_triggerType == 2 that passes an optional CheckLOS
gate.  Distance = dx^2 + dy^2 around the scaled (y*4/3) start point,
initial best = range^2 + 1; returns the winning id or INVALID_INDEX.

Deltas the fixture carries:
 1. ROW FINDING, fixed in src/CGameArea.cpp: ours pre-gated each
    candidate on dy^2 < nBest BEFORE the GetObjectType vcall (pre-fix
    ours 0x52d11c `cmp esi,edi; jge` ahead of the [eax+4] call at
    0x52d128); the exe calls GetObjectType, tests m_triggerType,
    optionally CheckLOS, and only then compares the FULL dx^2+dy^2
    total (exe 0x46CC27-0x46CCB8).  Ours' && chain is reordered to
    match; set 'dy-reject' (cy=100 -> dy^2 16641, total 26641 >=
    10001) fails on the pre-fix binary because the early gate skips
    GetObjectType entirely.
 2. CheckLOS receives &ptStart on BOTH sides (exe `lea eax,[esp+0x24]`
    at 3 pending pushes = E-0x58 at 0x46cc97; ours `lea eax,[ebp-0x68]`
    at 0x52d153) -- an earlier "&ptScaled" reading was an
    esp-accounting slip, retracted.  The candidate point comes from
    GetPos's return value, a CPoint* both sides read through (exe
    0x46cc3b, ours 0x52d100/0x52d103).  The terrain argument rides
    through as the raw constant (exe re-reads its arg home [esp+0x7c]
    at 0x46cc8a, ours pushes [ebp-0x70]); never dereferenced -- the
    fixture plants 0x1000 and the stub ignores it.
 3. The terrain-NULL assert arm is undriven (exe 0x46ca48 calls CRT
    0x780c00 and continues; ours jumps to 0x52d1cf, outside the
    disassembled range).  Every set passes a non-NULL terrain.
 4. Back-list-only walk: exe head at CGameArea+0x9B2 (member 0x9AE +
    4), ours m_lVertSortBack at 0x9C0 (exe + 0x12 uniform; the
    CInfinity/CVisibilityMap packs shrank the embeds but CGameArea was
    never packed), MFC head = member base + 4 =
    0x9C4 (both live via layout.our_offsets + drift-asserts).  Nodes
    are {next, 0, id} dwords; the id rides at +8 on both sides (exe
    0x46cbe4 `mov ebp,[eax+8]`, ours 0x52d0b1).
 5. GetVertListType != LIST_FRONT exits WITHOUT ReleaseShare#1 on both
    sides (exe 0x46cac4 -> dtor at 0x46ccf7, return ebx =
    INVALID_INDEX; ours 0x52d0cf jne 0x52d081 -> dtor, esi =
    [INVALID_INDEX]).  Set 'vlt-not-front' pins it.
 6. Ours' zero-arg CAIObjectType() call resolves to the 11-param
    all-defaulted ctor (src/CAIObjectType.h:407, mangled
    ??0CAIObjectType@@QAE@EEEEEEEEHEH@Z -- MSVC mangles don't collapse
    defaults, so the .map DOES carry it at 0x472590; the call enters
    through the ILT thunk 0x41cb7a, current build).  The stub rides the
    ('map', mangled) extra 'ctor_ours', relink-stable; the old
    thunk-literal pin 0x41CB4D died in the pack(2) relink (the slot is
    unrelated code now).
 7. Arg-home reuse differs: the exe reuses its stack-arg homes (arg2
    E+8 is the range home at entry 0x46c9f8 AND the gs OUT slot via
    the [esp+0x7c] leas at 0x46ca6e/0x46cbf0; arg1 E+4 doubles as the
    loop cursor -- the advance store at 0x46cbf5 writes [esp+0x7c] at
    2 pending pushes = E+4, AFTER the OUT lea at 0x46cbf0 captured the
    same slot as E+8 at 1 pending push).  Ours uses frame locals
    ([ebp-0x54] OUT, [ebp-0x5c] cursor).  All of these are stack
    writes -- dropped by the default (non --strict) write lane.
 8. Return value: exe returns ebx (nFound), written only at 0x46cc3b
    after GetPos and reloaded from the nFound home [esp+0x10] at
    0x46ccc2 on every post-GetPos exit; the vlp-null (0x46cc2c) and
    gs-miss (0x46cc1b) exits carry ebx unchanged.  Ours returns
    [ebp-0x60] (0x52d1ae; the miss arms return esi = [INVALID_INDEX]
    directly).  Both produce nFound in every arm -- 'returns' is u32,
    so -1 compares as 0xFFFFFFFF on both sides.
 9. Masks/exemptions: itv/ite `this` is the visibility sub-object --
    area+0x860 on BOTH sides (post-task-107 ours' m_visibility sits at
    the exe offset; live-asserted via layout) -- BLK-relative pointers
    DIFF per side -> arg_masks[0] = 0 on both.
    GetCharacterPortraitNum's `this` IS comparable (raw m_pGame =
    arr-0x372C, same heap value both sides).  ta bytes are read with
    clean zero-extension on both sides yet masked 0xFF.  gs/rs OUT
    writes land on the callers' stack (default-lane exempt), as are
    ours' /GS cookie store ([ebp-0x10]) and both SEH fs:[0] writes;
    ours' epilogue calls the real __security_check_cookie (0x40c6e4,
    unstubbed, runs real) with no exe counterpart -- not recorded.
 10. The visibility gate is mutually exclusive on both sides:
     IsTileVisible runs only when GetCharacterPortraitNum(id) != -1
     (exe 0x46cb44 `cmp ax,bp`, ours 0x52d072 `cmp ax,-1`),
     IsTileExplored only when it == -1 (exe je 0x46cb8b, ours je
     0x52d096); a failed visible check exits WITHOUT calling
     IsTileExplored (exe jmp 0x46ccef, ours falls into 0x52d081) and
     the explored path never calls IsTileVisible.  Sets 'vis-fail' /
     'explored-fail' / 'los0-empty' are designed around this.

 11. Tile-index arithmetic was only driven with start (0,3) -> index 0,
     so both divisions and the width multiply never mattered, and the
     exe duplicates the PointToTile inline per arm (vis 0x46cb49 /
     explored 0x46cb8b) while ours computes it once.  Sets
     'tile-index-vis' / 'tile-index-expl' use start (33,64), width 32
     -> index 65 in each arm (vis arm also walks a non-empty list,
     which no prior set did).  'miss-then-hit' continues round 2 across
     a GetShare miss (rs count 2, return 42).

No UtilAssert stub: the only assert site (terrain NULL) is undriven
(waiver 3).  'returns' is u32; the measured surface is the stub call
stream (gs/rs/gcpn/itv/ite/cls/ctor/set/dtor plus the six vtable
stubs) -- every call compared, no inline_ok except ours-only
GetObjectArray (the exe inlines it as add ecx,0x372C).

Expected verdict: EQUAL per set.
"""
from pathlib import Path
import struct

EXE_INVAL = 0x851878      # CGameObjectArray::INVALID_INDEX (dword -1)
EXE_TA = 0x851873         # CGameObjectArray::THREAD_ASYNCH (byte 0)
EXE_SUCC = 0x85186C       # CGameObjectArray::SUCCESS (byte 0)
EXE_LFRONT = 0x84C50C     # CGameObject::LIST_FRONT (byte 0)
EXE_TTRIG = 0x84C509      # CGameObject::TYPE_TRIGGER (byte 0x41)
EXE_SSX = 0x84EDD6        # CVisibilityMap::SQUARE_SIZEX (byte 32)
EXE_SSY = 0x84EDD7        # CVisibilityMap::SQUARE_SIZEY (byte 32)
EXE_OFF_PGAME = 0x234     # CGameArea::m_pGame
EXE_OFF_BACK = 0x9B2      # m_lVertSortBack head (member 0x9AE + 4)
EXE_OFF_WIDTH = 0x866     # CVisibilityMap::m_nWidth (exe vis base 0x860 + 6)
EXE_OFF_TRIG = 0x598      # CGameTrigger::m_triggerType

CASE = {
    'name': 'GetNearestTravelTrigger',
    'short': 'CGameArea::GetNearestTravelTrigger',
    'exe': 0x46C9E0,
    'ours': 'CGameArea::GetNearestTravelTrigger',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1000,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        # ours-only: exe inlines GetObjectArray as add ecx,0x372C.
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gcpn_orig': 0x5AF4E0,
        'gcpn_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'itv_orig': 0x553C00,
        'itv_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
        'ite_orig': 0x553BD0,
        'ite_ours': ('map', '?IsTileExplored@CVisibilityMap@@QAEEH@Z'),
        'cls_orig': 0x46A820,
        'cls_ours': ('map', '?CheckLOS@CGameArea@@QAEHABVCPoint@@0PBEE@Z'),
        'ctor_orig': 0x40AE80,
        # ours-side zero-arg call resolves to the 11-defaulted-param
        # ctor (src/CAIObjectType.h:407); MSVC mangles don't collapse
        # defaults, so the map DOES carry it (see docstring waiver 6).
        'ctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'set_orig': 0x40B6E0,
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        # ours-only statics the body derefs directly (drift-asserted
        # in build against the frozen .map addresses).
        'inval_ours': ('map', '?INVALID_INDEX@CGameObjectArray@@2HB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'succ_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'lfront_ours': ('map', '?LIST_FRONT@CGameObject@@2EB'),
        'ttrig_ours': ('map', '?TYPE_TRIGGER@CGameObject@@2EB'),
        'ssx_ours': ('map', '?SQUARE_SIZEX@CVisibilityMap@@2EB'),
        'ssy_ours': ('map', '?SQUARE_SIZEY@CVisibilityMap@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    import layout
    pdb = Path(ctx['pdb'])
    ao = layout.our_offsets(pdb, 'CGameArea')
    ours_pgame = ao['m_pGame'][0]
    ours_back = ao['m_lVertSortBack'][0] + 4   # MFC head = member base + 4
    ours_vis = ao['m_visibility'][0]
    vm = layout.our_offsets(pdb, 'CVisibilityMap')
    ours_width = ours_vis + vm['m_nWidth'][0]
    tg = layout.our_offsets(pdb, 'CGameTrigger')
    ours_trig = tg['m_triggerType'][0]
    assert ours_pgame == EXE_OFF_PGAME, hex(ours_pgame)
    # post-task-107 ours' embeds sit AT the exe offsets (m_lVertSortBack
    # 0x9AE / m_visibility 0x860) - the old +0x12 tail drift is gone
    assert ours_back == EXE_OFF_BACK and ours_vis == 0x860
    assert ours_width == ours_vis + 6
    assert ours_trig == 0x598, hex(ours_trig)

    start = blk_alloc(4)
    rng = blk_alloc(4)
    terrain = blk_alloc(4)
    losb = blk_alloc(4)
    this_addr = blk_alloc(0x1000)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x1000,
                [('start', start, 4, 'val'), ('range', rng, 4, 'val'),
                 ('terrain', terrain, 4, 'val'), ('los', losb, 4, 'val')])
    w = m.uc.mem_write

    # -- statics the body derefs directly.  Per side: each image only
    # maps its own address space (0xC51844 etc. is ours-only data).
    if side == 'orig':
        w(EXE_INVAL, struct.pack('<i', -1))
        w(EXE_TA, bytes([0]))
        w(EXE_SUCC, bytes([0]))
        w(EXE_LFRONT, bytes([0]))
        w(EXE_TTRIG, bytes([0x41]))
        w(EXE_SSX, bytes([32]))
        w(EXE_SSY, bytes([32]))
    else:
        w(addrs['inval_ours'], struct.pack('<i', -1))
        w(addrs['ta_ours'], bytes([0]))
        w(addrs['succ_ours'], bytes([0]))
        w(addrs['lfront_ours'], bytes([0]))
        w(addrs['ttrig_ours'], bytes([0x41]))
        w(addrs['ssx_ours'], bytes([32]))
        w(addrs['ssy_ours'], bytes([32]))

    # -- heap fixtures.  IDENTICAL preseed order on both sides so heap
    # pointers normalize to the same 'heap+0x..' tags.
    ovt = bytearray(0x28)
    gotv = STUB_PAGE + 0x00   # CGameObject::GetObjectType  [vt+0x04]
    agv = STUB_PAGE + 0x20    # CGameObject::GetAIType       [vt+0x10]
    posv = STUB_PAGE + 0x40   # CGameObject::GetPos          [vt+0x1c]
    vlpv = STUB_PAGE + 0x60   # CGameObject::GetVertListPos  [vt+0x20]
    vltv = STUB_PAGE + 0x80   # CGameObject::GetVertListType [vt+0x24]
    struct.pack_into('<I', ovt, 0x04, gotv)
    struct.pack_into('<I', ovt, 0x10, agv)
    struct.pack_into('<I', ovt, 0x1c, posv)
    struct.pack_into('<I', ovt, 0x20, vlpv)
    struct.pack_into('<I', ovt, 0x24, vltv)
    objvt = m.preseed_heap(0x28, bytes(ovt), 0xFF)
    arr = m.preseed_heap(0x10, bytes(16), 0xFF)   # CGameObjectArray dummy
    startPos = m.preseed_heap(8, struct.pack('<ii', inp['sx'], inp['sy']), 0xFF)
    candPos = m.preseed_heap(8, struct.pack('<ii', inp['cx'], inp['cy']), 0xFF)
    aiBlob = m.preseed_heap(0x40, bytes(0x40), 0xFF)
    vlpBlob = m.preseed_heap(8, bytes(8), 0xFF)
    startObj = m.preseed_heap(0x10, struct.pack('<I', objvt) + bytes(12), 0xFF)
    cand = bytearray(0x600)
    struct.pack_into('<I', cand, 0, objvt)
    # union-plant m_triggerType at both layouts (exe 0x598 / ours 0x5F0)
    struct.pack_into('<H', cand, EXE_OFF_TRIG, inp['trig'])
    struct.pack_into('<H', cand, ours_trig, inp['trig'])
    candObj = m.preseed_heap(0x600, bytes(cand), 0xFF)

    def node(nextp, nid):
        return m.preseed_heap(12, struct.pack('<IIi', nextp, 0, nid), 0xFF)

    head = 0
    if inp['n1'] >= 1:
        head = node(0, inp['nid1'])
    if inp['n1'] >= 2:
        second = node(0, inp['nid2'])
        w(head, struct.pack('<I', second))

    # -- window plants on `this`, then re-snapshot the compare buffers.
    # Both sides' offset sets are planted on both sides so this_init is
    # byte-identical; the exe back head (0x9B2) falls inside ours' unused
    # m_lVertSort (0x9B0), which this routine does not read.
    w(this_addr + EXE_OFF_PGAME, struct.pack('<I', arr - 0x372C))
    w(this_addr + ours_pgame, struct.pack('<I', arr - 0x372C))
    w(this_addr + EXE_OFF_BACK, struct.pack('<I', head))
    w(this_addr + ours_back, struct.pack('<I', head))
    w(this_addr + EXE_OFF_WIDTH, struct.pack('<h', 32))
    w(this_addr + ours_width, struct.pack('<h', 32))
    # Symmetric re-snapshot: Machine._build snaps the compare buffers
    # at construction, so both sides re-snapshot AFTER planting.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # -- args: start = object id (NOT a CPoint -- the body scales y by
    # 4/3 only after GetPos), range, terrain (raw constant), los flag.
    m.set_arg('start', 0, struct.pack('<i', inp['start']))
    m.set_arg('range', 0, struct.pack('<i', inp['range']))
    m.set_arg('terrain', 0, struct.pack('<I', 0x1000))
    m.set_arg('los', 0, struct.pack('<I', inp['los']))

    # -- stubs.
    n1 = inp['n1']
    gs_rets = inp['gs_rets'] if inp['gs_rets'] is not None else [0] * (1 + n1)
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'rets': gs_rets,
                'rets_writes': [[(2, [startObj])]] + [[(2, [candObj])]] * n1,
                'arg_masks': [None, None, 0xFF, None, None]})  # BYTE ta (raw arg 2)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})
    if side == 'ours':
        # exe inlines this as add ecx,0x372C; ours calls it.  inline_ok
        # ignores the one-sided call record while the stub still runs
        # and hands GetShare/ReleaseShare their `this` (= arr).
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': arr}})
    # CAIObjectType local (ctor at E-0x48 / [ebp-0x50]): Set's arg is
    # GetAIType's blob (a ref == pointer); this frames are stack leas
    # -> 'STACK*' on both sides, mask 0 anyway.
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['ctor_' + side],
                'conv': 'thiscall',
                'nargs': 11, 'pop': 0x2C,
                'arg_masks': [0] + [None] * 11, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::~CAIObjectType', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfGame::GetCharacterPortraitNum', 'kind': 'code',
                'addr': addrs['gcpn_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': inp['portrait']}})
    m.add_stub({'name': 'CVisibilityMap::IsTileVisible', 'kind': 'code',
                'addr': addrs['itv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None],  # vis sub-object 0x860 vs 0x868
                'default': {'ret': inp['visible']}})
    m.add_stub({'name': 'CVisibilityMap::IsTileExplored', 'kind': 'code',
                'addr': addrs['ite_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None],
                'default': {'ret': inp['explored']}})
    m.add_stub({'name': 'CGameArea::CheckLOS', 'kind': 'code',
                'addr': addrs['cls_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 0x10,
                'arg_masks': [None, 0, None, None, None],  # raw 1 = frame lea
                'default': {'ret': inp['cls']}})
    # vtable stubs: planted identically on both sides -> one spec/side.
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': gotv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'rets': (inp['got_rets'] if inp['got_rets'] is not None
                         else [inp['ot']] * (n1 + 1)),
                'default': {'ret': inp['ot']}})
    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': agv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': aiBlob}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': posv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'ret_by_ecx': {startObj: {'ret': startPos},
                               candObj: {'ret': candPos}},
                'default': {'ret': candPos}})
    m.add_stub({'name': 'CGameObject::GetVertListPos', 'kind': 'code',
                'addr': vlpv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'rets': (inp['vlp_rets'] if inp['vlp_rets'] is not None
                         else [vlpBlob] * (n1 + 1)),
                'default': {'ret': vlpBlob}})
    vlt = {'name': 'CGameObject::GetVertListType', 'kind': 'code',
           'addr': vltv, 'conv': 'thiscall',
           'nargs': 0, 'pop': 0,
           'default': {'ret': 0}}   # LIST_FRONT
    if inp['vlt_rets'] is not None:
        vlt['rets'] = inp['vlt_rets']
    m.add_stub(vlt)
    return m


W = dict(start=0x64, sx=0, sy=3, cx=100, cy=3, range=100, los=0,
         portrait=-1, visible=1, explored=1, ot=0x41, trig=2, cls=1,
         n1=1, nid1=42, nid2=7,
         gs_rets=None, vlp_rets=None, vlt_rets=None, got_rets=None)
# Geometry (default W): nBest = 100^2 + 1 = 10001; start (0,3) scales to
# y=4, candidate (100,3) scales to y=4 -> dy^2 = 0; dx = 0-100 -> total
# 10000 < 10001 -> hit nid 42.

SETS = {
    # gs#1 misses -> NO rs#1, straight to dtor, -1.
    'start-miss': dict(W, gs_rets=[2]),
    # First node not LIST_FRONT -> bail before GetPos, NO rs#1, -1.
    'vlt-not-front': dict(W, vlt_rets=[1]),
    # los=0: visibility gate skipped entirely; empty list -> -1.
    'los0-empty': dict(W, n1=0),
    # portrait != -1, IsTileVisible 0 -> exit WITHOUT IsTileExplored.
    'vis-fail': dict(W, los=1, portrait=5, visible=0, n1=0),
    # portrait == -1, IsTileExplored 0 -> exit WITHOUT IsTileVisible.
    'explored-fail': dict(W, los=1, explored=0, n1=0),
    # Portrait path passes; empty list -> -1.
    'vis-pass-empty': dict(W, los=1, portrait=5, visible=1, n1=0),
    # Happy path: candidate accepted (total 10000 < 10001) -> 42.
    'happy-hit': dict(W),
    # los=1 with CheckLOS true -> 42.
    'los-hit': dict(W, los=1),
    # GetObjectType 0x50 -> reject, rs#2 still fires -> -1.
    'got-not-trigger': dict(W, ot=0x50),
    # m_triggerType != 2 -> reject -> -1.
    'trig-not-2': dict(W, trig=3),
    # CheckLOS false -> reject -> -1.
    'los-false': dict(W, los=1, cls=0),
    # dx = -200 -> total 40000 >= 10001 -> reject -> -1.
    'dist-reject': dict(W, cx=200),
    # Candidate GetVertListPos NULL -> both sides jump to rs#2 -> -1.
    'vlp-null-cand': dict(W, vlp_rets=[1, 0]),
    # gs#2 misses -> loop bottom WITHOUT rs#2 -> -1 (1 rs total).
    'cand-miss': dict(W, gs_rets=[0, 2]),
    # Two nodes, first non-trigger; rs count = 3 (rs#1 + both cands).
    'two-nodes': dict(W, n1=2, nid1=7, nid2=42, got_rets=[0x50, 0x41]),
    # dy^2 = 16641 alone busts the budget, but the exe STILL calls
    # GetObjectType first -- ours pre-fix early-gated here (waiver 1).
    'dy-reject': dict(W, cy=100),
    # Tile index was only ever 0 (start (0,3)); width 32, start (33,64)
    # -> x/32=1, y/32=2, index 65, nonzero in both terms.  The exe
    # duplicates the PointToTile inline per arm, so each arm needs its
    # own nonzero drive: vis arm (also walks a non-empty list after a
    # visible-pass, undriven before) and explored arm.  Same point for
    # cand -> total 0 < nBest -> hit 42.
    'tile-index-vis': dict(W, los=1, portrait=5, visible=1, sx=33, sy=64, cx=33, cy=64),
    'tile-index-expl': dict(W, los=1, explored=1, sx=33, sy=64, cx=33, cy=64),
    # Round 2 across a gs#2 miss: node1 GetShare fails (no rs#2), node2
    # shared, hit -> rs count 2, return 42.
    'miss-then-hit': dict(W, n1=2, nid1=7, nid2=42, gs_rets=[2, 2, 0]),
}
