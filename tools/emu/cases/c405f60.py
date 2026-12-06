"""0x405F60 CAIGroup::AddToSearch(CSearchBitmap*) -- walk the AI-group
list, deny each id, and add its search-map cells into the bitmap
(the counterpart of the measured c405e00 RemoveFromSearch).

exe end 0x4060b4 (listing /tmp/task90-t4b2/405f60.asm); ours
src/CAIGroup.cpp `// 0x405F60`; ours' callee CSearchBitmap::AddObject
src/CSearchBitmap.cpp:315 (0x547e60); evidence docs/evidence/405F60.md.
Shape, from the exe listing: empty list (head [ecx+0xa] je 0x4060ae)
returns with ZERO calls.  Loop head 0x405f78: node id at +8
(`mov edi,[eax+8]`), next at +0 (`mov ecx,[eax]` saved to [esp+0x14]),
walked head->tail.  GetDeny 0x599c70: this = the game's
CGameObjectArray -- exe lea ecx,[[0x8cf6dc]+0x1c54]+0x372c inline (retry
re-enters at 0x405f81, before the arg rebuild); ours the same accessor
pair as c405e00 (GetObjectGame then GetObjectArray leaves, unwatched).
Push order (id, flags, &ppObj, timeout=-1); the &ppObj slot is a frame
scratch [esp+0x10], distinct from the walk slot [esp+0x14].  Gates:
ret 4 ([0x851870]) -> retry 0x405f81; ret 5 ([0x851871]) -> retry;
any other non-SUCCESS ([0x85186c]=0) -> skip at 0x40609e with no
ReleaseDeny.  Success: pobj through &ppObj, GetPos vcall [vt+0x1c]
(x=[eax] y=[eax+4]), GetAnimation inline [this+0x50f0] with the
NULL-check UtilAssert 0x405ffd (line 0x82d ObjAnimation.h -- ours
OMITS it, animblob always planted), GetPersonalSpace vcall
[animvt+0x5c], GetAIType vcall [vt+0x10], enemy-ally byte
[CAIObjectType+4], grid divide by globals 0x84d6a0/a1, then
AddObject(point, enemyAlly, ps, bumpable, &flag) runs NATIVE on both
sides (exe 0x547e60, ours ported -- the ADD mirror of c405e00's
RemoveObject: our compiled update is the XOR trick
((old & ~m) | ((old+K) & m)) with K=2 / mask 0xe and K=0x10 / mask
0x70), then ReleaseDeny 0x59a010, success path only.

Stubbed (identical contract to c405e00):
  CGameObjectArray::GetDeny 0x599c70 / ours (map): default
    {writes: [(2, [pobj])], ret: 0}; deny='retry' -> rets [4,4],
    'denied' -> rets [4,5], 'miss' -> default {ret: 2} no write no
    ReleaseDeny.  arg_masks [None,None,0xff,0,None].
  CGameObjectArray::ReleaseDeny 0x59a010 / ours (map): default
    {ret: 0}, arg_masks [None,None,0xff,None].
  CGameObject::GetPos / GetAIType / CGameAnimation::GetPersonalSpace /
  CSingleLock::Lock / ::Unlock -- the same shared vstubs
  (STUB_PAGE+0x120/+0x140/+0x100/+0x160/+0x180) with the same defaults.

Layout reconciliation: verbatim c405e00's -- CAIGroup head exe +0xa vs
ours m_memberList+4; sprite m_animation exe +0x50f0, bumpable exe
+0x54a8, flag exe +0x7430 -- ours' three resolve live from the build
PDB (CGameSprite m_animation / field_54A8 / field_7430; our headers
name them field_*), with ours' object pointer padded so the flag byte
stays at the exe's absolute address (AddObject's callee writes
compare); CSearchBitmap cost/grid/crit ours-resolved live (exe +0xba,
+0xe6, +0xc6; exe crit slots +0xc/+0x14, ours +4/+8, shared
Lock/Unlock vstubs); game seam exe chitin+0x1c54, ours
CBaldurChitin.m_pObjectGame live, planted so both sides compute
GetDeny this = game+0x372c (exe m_cObjectArray) even though ours' own
array offset differs; deny/grid constants exe 0x85186c/70/71/73 and
0x84d6a0/a1 frozen, ours via named static-const map symbols
(?SUCCESS/?SHARED/?DENIED/?THREAD_ASYNCH@CGameObjectArray,
?GRID_SQUARE_SIZEx/y@CPathSearch) -- the 0xC548E8-class literals this
case used before were build-specific and rotted when .data shifted.

Undriven arms, by design: the callee bounds/lock asserts, the exe
m_animation NULL UtilAssert (ours omits it), deny-forever.

Precedents: c405e00 (this case's measured twin), c578ed0, c4637b0,
c470f10.

Expected verdict: EQUAL per set -- 'returns' is 'void', the measured
writes are the cost-grid cells plus the flag byte at identical heap
addresses, and AddObject/RemoveObject's stack args are not compared
(native callee).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CAIGroup::AddToSearch',
    'short': 'CAIGroup::AddToSearch',
    'exe': 0x405F60,
    'ours': 'CAIGroup::AddToSearch',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ps_ours': ('map', '?GetPersonalSpace@CGameAnimation@@QAEEXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # Ours reads its status/grid constants from named static const BYTE
        # globals; resolve them live (fix 2 -- never a build-specific literal).
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'gx_ours': ('map', '?GRID_SQUARE_SIZEX@CPathSearch@@2EB'),
        'gy_ours': ('map', '?GRID_SQUARE_SIZEY@CPathSearch@@2EB'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    ids = inp['ids']
    pts = inp['pts']

    PSV = STUB_PAGE + 0x100
    POSV = STUB_PAGE + 0x120
    AIV = STUB_PAGE + 0x140
    LOCKV = STUB_PAGE + 0x160
    UNLOCKV = STUB_PAGE + 0x180

    this = blk_alloc(0x40)
    bm = blk_alloc(0x200)
    cpts = [blk_alloc(8) for _ in pts]
    aiobj = blk_alloc(8)
    critvt_o = blk_alloc(0x20)
    critvt_m = blk_alloc(0x20)
    animvt = blk_alloc(0x60)
    animblob = blk_alloc(4)
    sprvt = blk_alloc(0x40)
    cost = blk_alloc(0x190)
    nodes = [blk_alloc(12) for _ in ids]
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bitmap', bm, 0x200, 'ref')])

    # Per-image layout seams.  The exe side is frozen (listing); ours
    # resolves live from the build PDB (c509730 precedent) so a main
    # layout change can not rot the fixture.  Both members are named
    # field_* in our headers, so the PDB names are the exe offsets.
    EXE_SPRITE_ANIM = 0x50F0
    EXE_SPRITE_BUMP = 0x54A8
    EXE_SPRITE_FLAG = 0x7430
    EXE_ARRAY_OFF = 0x372C          # CInfGame m_cObjectArray

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        spr = layout.our_offsets(pdb, 'CGameSprite')
        anim_off = spr['m_animation'][0]
        bump_off = spr['field_54A8'][0]
        flag_off = spr['field_7430'][0]
        # CPtrList m_pNodeHead sits at list+4 (after the CObject vfptr).
        head = (layout.our_offsets(pdb, 'CAIGroup')['m_memberList'][0] + 4)
        sbm = layout.our_offsets(pdb, 'CSearchBitmap')
        cost_off = sbm['m_pDynamicCost'][0]
        grid_off = sbm['m_GridSquareDimensions'][0]
        crit_off = sbm['m_critSect'][0]
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        # Plant the CInfGame pointer so ours' GetObjectArray() leaf
        # lands on the same absolute address the exe computes
        # (game + 0x372C): the stub compares GetDeny's `this`.
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        anim_off, bump_off, flag_off = (EXE_SPRITE_ANIM, EXE_SPRITE_BUMP,
                                        EXE_SPRITE_FLAG)
        head = 0xA
        cost_off, grid_off, crit_off = 0xBA, 0xE6, 0xC6
        game_in_chitin, game_pad = 0x1C54, 0

    # Sprite blob on the scratch heap (identical address both sides);
    # ours' object pointer sits at the pad that puts field_7430 at the
    # exe's absolute flag address (AddObject's callee writes compare).
    sprite = m.preseed_heap(0x7500, b'\x00' * 0x74FF, 0)
    pobj = sprite + (EXE_SPRITE_FLAG - flag_off)

    # CAIGroup list: nodes {+0 next, +4 prev, +8 id}, head ptr at
    # exe +0xa / ours m_memberList+4, 0 for the empty list.
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0,
                                         ids[i] & 0xFFFFFFFF))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))

    # World points (CPoint {x, y}); GetPos hands the blob address back.
    for cpt, (x, y) in zip(cpts, pts):
        m.uc.mem_write(cpt, struct.pack('<ii', x, y))

    # CAIObjectType fixture: enemy-ally byte at +4.
    m.uc.mem_write(aiobj + 4, bytes([inp['enemy'] & 0xFF]))

    # Animation vtable (self-referential), GetPersonalSpace in +0x5c.
    m.uc.mem_write(animvt + 0x00, struct.pack('<I', animvt))
    m.uc.mem_write(animvt + 0x5C, struct.pack('<I', PSV))
    m.uc.mem_write(animblob, struct.pack('<I', animvt))

    # Sprite vtable: GetAIType +0x10, GetPos +0x1c (both images).
    m.uc.mem_write(sprvt + 0x10, struct.pack('<I', AIV))
    m.uc.mem_write(sprvt + 0x1C, struct.pack('<I', POSV))
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))

    # Sprite fields, per image (flag byte absolute-identical).
    m.uc.mem_write(pobj + anim_off, struct.pack('<I', animblob))
    m.uc.mem_write(pobj + bump_off, struct.pack('<I', inp['bumpable']))
    m.uc.mem_write(pobj + flag_off, bytes([inp['flag'] & 0xFF]))

    # CSearchBitmap fixture (exe offsets; ours resolved live).
    m.uc.mem_write(cost, bytes([inp['seed'] & 0xFF]) * 0x190)
    m.uc.mem_write(bm + cost_off, struct.pack('<I', cost))
    m.uc.mem_write(bm + grid_off, struct.pack('<II', 16, 12))
    if side == 'orig':
        m.uc.mem_write(bm + crit_off, struct.pack('<I', critvt_o))
        m.uc.mem_write(critvt_o + 0x0C, struct.pack('<I', LOCKV))
        m.uc.mem_write(critvt_o + 0x14, struct.pack('<I', UNLOCKV))
    else:
        m.uc.mem_write(bm + crit_off, struct.pack('<I', critvt_m))
        m.uc.mem_write(critvt_m + 0x04, struct.pack('<I', LOCKV))
        m.uc.mem_write(critvt_m + 0x08, struct.pack('<I', UNLOCKV))

    # Globals (c405e00 seam); ours' constants via map-resolved addresses.
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
        gx, gy = 0x84D6A0, 0x84D6A1
    else:
        suc, shr, den, ta = (addrs['suc_ours'], addrs['shr_ours'],
                             addrs['den_ours'], addrs['ta_ours'])
        gx, gy = addrs['gx_ours'], addrs['gy_ours']
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin, struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))        # SUCCESS
    m.uc.mem_write(shr, bytes([4]))        # retry state 1
    m.uc.mem_write(den, bytes([5]))        # retry state 2
    m.uc.mem_write(ta, bytes([4]))         # THREAD_ASYNCH flag
    m.uc.mem_write(gx, bytes([16]))        # grid cx
    m.uc.mem_write(gy, bytes([12]))        # grid cy

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'miss':
        gd['default'] = {'ret': 2}
    else:
        gd['default'] = {'writes': [(2, [pobj])], 'ret': 0}
        if inp['deny'] == 'retry':
            gd['rets'] = [4, 4]
        elif inp['deny'] == 'denied':
            gd['rets'] = [4, 5]
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    gp = {'name': 'CGameObject::GetPos', 'kind': 'code',
          'addr': POSV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
          'arg_masks': [0], 'default': {'ret': cpts[0]}}
    if len(cpts) > 1:
        gp['rets'] = list(cpts)
    m.add_stub(gp)

    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': AIV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': aiobj}})

    m.add_stub({'name': 'CGameAnimation::GetPersonalSpace', 'kind': 'code',
                'addr': PSV if side == 'orig' else addrs['ps_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0],
                'default': {'ret': inp['ps'] & 0xFF}})

    m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                'addr': LOCKV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                'addr': UNLOCKV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 1}})

    return m


W = dict(ids=[0x1234], pts=[(100, 80)], ps=1, bumpable=1, flag=1,
         seed=0x14, enemy=1, deny='hit')

SETS = {
    # No nodes: zero stub calls, straight exit.
    'empty-list': dict(W, ids=[]),
    # One id, world (100,80) -> grid (6,6), ps 1 -> 1x1 rect; seed
    # 0x14 bumps to (0x14 & 0xf1) | ((0x14 + 2) & 0xe) == 0x16 (ADD
    # direction: c405e00's twin set subtracted).
    'single-success': dict(W),
    # Four nodes / four points: cell idx 0 written by object 1 (which
    # also sets the flag, so objects 2-4 early-out on the callee guard
    # -- their caller-side GetDeny/GetPos/GetPersonalSpace/GetAIType/
    # ReleaseDeny still fire).  (-5,-6) truncates toward zero to grid
    # (0,0): negative WORLD arm.  (319,239) -> grid (19,19) and
    # (316,308) -> (19,25): stride/height clamps leave empty x/y
    # ranges.
    'multi-4-points': dict(W, ids=[0x1234, 1, -1, 0x7FFFFFFF],
                           pts=[(0, 0), (-5, -6), (319, 239), (316, 308)]),
    # ret 4, ret 4, then exhausted rets -> 0: two retries then success.
    'deny-retry': dict(W, deny='retry'),
    # ret 4, ret 5, then 0: both retry gates exercised.
    'deny-denied': dict(W, deny='denied'),
    # ret 2 (not 0/4/5): object skipped, no ppObj write, no
    # GetPos/GetPersonalSpace/GetAIType/AddObject/ReleaseDeny.
    'deny-miss': dict(W, deny='miss'),
    # False arm: masks 0x8f/0x70, K=0x10; seed 0x14 -> 0x24.
    'bumpable-false': dict(W, bumpable=0),
    # flag 0: the callee guard skips cells/Lock/Unlock/flag entirely;
    # every caller-side call still fires.
    'flag0-earlyout': dict(W, flag=0),
    # ps 0 -> radius (0-1)/2 == 0 (sign-fix divide): still 1x1.
    'ps0-single-cell': dict(W, ps=0),
    # ps 255 -> radius 127 from grid (0,0): every clamp fires, 16x12 =
    # 192 cell writes in row-major order.
    'ps255-clamp': dict(W, ps=255, pts=[(3, 4)]),
    # seed 0, bumpable 2 (any nonzero, true arm): 0 -> 0x02.
    'cell-seed00': dict(W, seed=0, bumpable=2),
    # seed 0x71, false arm: (0x71 & 0x8f) | ((0x71 + 0x10) & 0x70)
    # == 0x01 -- the 0x70 field add carries OUT of the field.
    'cell-seed71': dict(W, seed=0x71, bumpable=0),
}
