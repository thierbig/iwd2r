"""0x405E00 CAIGroup::RemoveFromSearch(CSearchBitmap*) -- walk the AI-group
list, deny each id, and back its search-map cells out of the bitmap.

exe end 0x405f54 (listing /tmp/task90-t4b1/405e00.asm); ours 0x471530
(listing /tmp/task90-t4b1/ours-405e00.asm); ours' callee CSearchBitmap::
RemoveObject src/CSearchBitmap.cpp:358 (0x7cf7d0 built); evidence
docs/evidence/405E00.md.  Shape, verified instruction-by-instruction:
empty list (exe head [ecx+0xa] je 0x405f4e; ours head +0xc je 0x47163a)
returns with ZERO calls.  Loop head exe 0x405e18 / ours 0x471550: node
id at +8, next at +0 (both images), walked head->tail.  GetDeny
0x599c70 (ours ILT 0x42095a -> 0x59ee30): this = the game's
CGameObjectArray -- exe lea ecx,[[0x8cf6dc]+0x1c54]+0x372c inline; ours
real accessors GetObjectGame 0x48ebd0 (mov eax,[ecx+0x17ec]; ret) then
GetObjectArray 0x63c790 (lea eax,[ecx+0x3690]; ret), both unwatched.
Push order (id, flags, &ppObj, timeout=-1).  Gates: ret 4/5 -> retry
the SAME id (exe je 0x405e21 re-enters before the next-store; ours je
0x471555 re-enters after the advance -- equivalent, the node is still
current); any other non-SUCCESS -> skip with no ReleaseDeny.  Success:
pobj written through &ppObj -- exe keeps it in its frame; ours lands it
in RemoveFromSearch's own arg1 slot ([ebp+8], clobbering the bitmap
value, which is why ours pre-loads ebx=bitmap at 0x471543 and passes
THAT as RemoveObject's this at 0x4715fe).  Then GetPos vcall [vt+0x1c]
read as x=[eax] y=[eax+4]; GetAnimation (exe inline [this+0x50f0] with
a NULL-check UtilAssert 0x405e9d -- see Undriven; ours leaf 0x5c56e0
lea eax,[ecx+0x4480]); GetPersonalSpace (exe vcall [animvt+0x5c]; ours
real 0x4de420 via ILT 0x412b20); GetAIType vcall [vt+0x10]; enemy-ally
byte [CAIObjectType+4]; grid divide by globals 16/12 (exe bytes
0x84d6a0/a1, ours 0xc5f74c/d, native idiv both sides); then
RemoveObject(point, enemyAlly, ps, bumpable, &flag) runs NATIVE on both
sides (exe 0x548020, ours 0x7cf7d0 -- y-outer/x-inner row-major loops
after commit daeabbb60), then ReleaseDeny 0x59a010 (ours ILT 0x41d309
-> 0x59f3b0), success path only.

Stubbed:
  CGameObjectArray::GetDeny 0x599c70 / ours 0x59ee30 (map): default
    {writes: [(2, [pobj])], ret: 0} -- slot 2 = &ppObj, deref-writes
    pobj; lands on 'stack' on both sides, dropped.  deny='retry' ->
    rets [4,4], deny='denied' -> rets [4,5] (rets override the retval
    only; default's write still applies every call; exhausted rets
    yield 0 = success).  deny='miss' -> default {ret: 2}, no write, no
    ReleaseDeny.  arg_masks [None,None,0xff,0,None]: flags byte-masked
    (ours mov 0xc548ef,%cl leaves garbage high bits; exe zero-extends),
    &ppObj masked (stack addresses differ); id and timeout compared.
  CGameObjectArray::ReleaseDeny 0x59a010 / ours 0x59f3b0 (map):
    default {ret: 0}, arg_masks [None,None,0xff,None].
  CGameObject::GetPos (shared vstub STUB_PAGE+0x120 via vtable slot
    +0x1c on BOTH images): default {ret: cpt0}; multi-point sets use
    rets = list(cpts) consumed in walk order.  arg_masks [0].
  CGameObject::GetAIType (shared vstub +0x140, slot +0x10): returns
    the CAIObjectType fixture; callee reads the enemy-ally byte +4.
    arg_masks [0].
  CGameAnimation::GetPersonalSpace (exe vstub +0x100 reached via
    [animblob]=animvt, [animvt]=animvt, call [animvt+0x5c]; ours real
    0x4de420 via ILT): default {ret: ps}.  arg_masks [0] (exe
    this=animvt vs ours sprite'+0x4480).
  CSingleLock::Lock / ::Unlock (shared vstubs +0x160/+0x180, reached
    through the CSingleLock vtable): default {ret: 1}, arg_masks
    [0,None] / [0].
Runs NATIVE unwatched on both sides: CSearchBitmap::RemoveObject, the
exe CSingleLock wrappers 0x7e6cbb/0x7e6ce2/0x7e6cf7 (ctor takes
bInitialFlag=0 so it skips Lock -- exactly one Lock vcall; the explicit
Unlock zeroes m_bOwned so the second wrapper call skips the vcall --
exactly one Unlock vcall; ours inlines the same shape, slots +4/+8),
and ours' GetObjectGame/GetObjectArray/GetAnimation leaves above.

Layout reconciliation (setup only; the blk stream is identical, the
sprite blob lives on the scratch heap via preseed_heap -- one bump per
fresh Machine, so the same absolute address -- and ours' object pointer
is sprite+0xd14 so the flag byte lands at the same heap address):
CAIGroup list head
exe +0xa vs ours +0xc.  Sprite fields non-uniform: m_animation exe
+0x50f0 vs ours +0x4480, bumpable dword exe +0x54a8 vs ours +0x4834,
flag byte exe +0x7430 vs ours +0x671c; ours' object sits at
sprite+0xd14 and 0xd14+0x671c == 0x7430 exactly, so the callee's
flag store records the same (region, offset) pair.  CSearchBitmap:
stride exe +0xe6 vs ours +0xf8, height exe +0xea vs ours +0xfc, cost
base exe +0xba vs ours +0xb8, CRITICAL_SECTION exe +0xc6 vs ours +0xc4.
The cost grid and the two crit vtables (exe slots +0xc/+0x14, ours
+4/+8, both planted with the SHARED Lock/Unlock vstubs) come from the
shared blk stream, so cell writes hit the identical cost blob on both
sides; the differing bm field offsets are setup plants only.  Game
seam: [chitin+exe 0x1c54 / ours 0x17ec] = game (ours shifted +0x9c so
game+0x9c+0x3690 == exe game+0x372c; accessor leaves byte-verified).
ours' compiled cell update is the XOR trick ((old & ~m) | ((old-K) & m))
with K=2 / mask 0xe and K=0x10 / mask 0x70 -- the same constants the
exe materialises at 0x548173/0x548184, so per-cell bytes match.  The
garbage-high pushes (exe ps/enemyAlly full-ecx, ours flags full-ecx)
are never consumed beyond the callee's own byte masks, and RemoveObject
is native, so its stack args are not compared.

Undriven arms, by design: the callee bounds assert (exe 0x548234 line
0x249 "Jake says: xy is bad" / ours 0x7cf96f) -- every set keeps grid
coords in [0,320), including negative WORLD points that truncate to
grid 0; the lock-fail assert (exe 0x548101 line 0x263 "Can't lock the
thread" / ours 0x7cf9ce); the exe's m_animation NULL UtilAssert
(0x405e9d, Include/ObjAnimation.h line 0x82d) which ours OMITS --
animblob is always planted non-NULL; deny-forever (infinite retry).

Precedents: c578ed0 (GetDeny/ReleaseDeny stub contract), c4637b0
(GAME_SHIFT + native accessors + case API), c470f10 (chitin global),
c44ba90 (structure), c4f59d0/c4670c0 (batch siblings).

Expected verdict: EQUAL per set -- 'returns' is 'void' so EAX is not
compared, and the measured writes are the cost-grid cells plus the
flag byte at identical heap addresses.

MEASURED (oracle emu, 2026-12-04): 12/12 EQUAL -- empty-list,
single-success, multi-4-points, deny-retry, deny-denied, deny-miss,
bumpable-false, flag0-earlyout, ps0-single-cell, ps255-clamp (192
row-major cell writes, order-compared: confirms the y-outer/x-inner
loop fix daeabbb60 in the rebuilt exe), cell-seed00, cell-seed71.
"""

import struct

CASE = {
    'name': 'CAIGroup::RemoveFromSearch',
    'short': 'CAIGroup::RemoveFromSearch',
    'exe': 0x405E00,
    'ours': 'CAIGroup::RemoveFromSearch',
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

    # Sprite blob on the scratch heap (blk arena is capped at 0x8000).
    # preseed bumps from HEAP_BUMP0 in a fresh Machine each build, so
    # both sides get the identical address; ours' object pointer sits
    # at sprite+0xd14 (field-drift pad, see docstring).
    sprite = m.preseed_heap(0x7500, b'\x00' * 0x74FF, 0)
    pobj = sprite if side == 'orig' else sprite + 0xD14

    # CAIGroup list: nodes {+0 next, +4 prev, +8 id}, head ptr at
    # exe +0xa / ours +0xc, 0 for the empty list.
    head = 0xA if side == 'orig' else 0xC
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0,
                                         ids[i] & 0xFFFFFFFF))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))

    # World points (CPoint {x, y}); GetPos hands the blob address back
    # and the caller reads x=[eax], y=[eax+4].
    for cpt, (x, y) in zip(cpts, pts):
        m.uc.mem_write(cpt, struct.pack('<ii', x, y))

    # CAIObjectType fixture: enemy-ally byte at +4.
    m.uc.mem_write(aiobj + 4, bytes([inp['enemy'] & 0xFF]))

    # Animation: animblob is the m_animation object, its vptr is animvt
    # (self-referential), GetPersonalSpace lives in slot +0x5c.
    m.uc.mem_write(animvt + 0x00, struct.pack('<I', animvt))
    m.uc.mem_write(animvt + 0x5C, struct.pack('<I', PSV))
    m.uc.mem_write(animblob, struct.pack('<I', animvt))

    # Sprite vtable: GetAIType in slot +0x10, GetPos in slot +0x1c
    # (same slots on both images); [pobj] = sprvt.
    m.uc.mem_write(sprvt + 0x10, struct.pack('<I', AIV))
    m.uc.mem_write(sprvt + 0x1C, struct.pack('<I', POSV))
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))

    # Sprite fields, per image (flag byte absolute: exe sprite+0x7430,
    # ours sprite+0xd14+0x671c -- identical).
    if side == 'orig':
        m.uc.mem_write(sprite + 0x50F0, struct.pack('<I', animblob))
        m.uc.mem_write(sprite + 0x54A8, struct.pack('<I', inp['bumpable']))
        m.uc.mem_write(sprite + 0x7430, bytes([inp['flag'] & 0xFF]))
    else:
        m.uc.mem_write(pobj + 0x4480, struct.pack('<I', animblob))
        m.uc.mem_write(pobj + 0x4834, struct.pack('<I', inp['bumpable']))
        m.uc.mem_write(pobj + 0x671C, bytes([inp['flag'] & 0xFF]))

    # CSearchBitmap fixture.  Cost grid seeded with one byte; the two
    # crit vtables point at the SHARED Lock/Unlock vstubs.
    m.uc.mem_write(cost, bytes([inp['seed'] & 0xFF]) * 0x190)
    if side == 'orig':
        m.uc.mem_write(bm + 0xBA, struct.pack('<I', cost))
        m.uc.mem_write(bm + 0xE6, struct.pack('<I', 16))
        m.uc.mem_write(bm + 0xEA, struct.pack('<I', 12))
        m.uc.mem_write(bm + 0xC6, struct.pack('<I', critvt_o))
        m.uc.mem_write(critvt_o + 0x0C, struct.pack('<I', LOCKV))
        m.uc.mem_write(critvt_o + 0x14, struct.pack('<I', UNLOCKV))
    else:
        m.uc.mem_write(bm + 0xB8, struct.pack('<I', cost))
        m.uc.mem_write(bm + 0xF8, struct.pack('<I', 16))
        m.uc.mem_write(bm + 0xFC, struct.pack('<I', 12))
        m.uc.mem_write(bm + 0xC4, struct.pack('<I', critvt_m))
        m.uc.mem_write(critvt_m + 0x04, struct.pack('<I', LOCKV))
        m.uc.mem_write(critvt_m + 0x08, struct.pack('<I', UNLOCKV))

    # Globals.  ours plants game+0x9c into the chitin so the accessors
    # (GetObjectGame 0x48ebd0 / GetObjectArray 0x63c790, both native
    # leaves) land on the same array address as the exe's inline
    # lea ecx,[[chitin]+0x1c54]+0x372c.
    if side == 'orig':
        m.uc.mem_write(addrs['chitin_orig'], struct.pack('<I', chitin))
        m.uc.mem_write(chitin + 0x1C54, struct.pack('<I', game))
        m.uc.mem_write(0x85186C, bytes([0]))   # DENY...: SUCCESS
        m.uc.mem_write(0x851870, bytes([4]))   # retry state 1
        m.uc.mem_write(0x851871, bytes([5]))   # retry state 2
        m.uc.mem_write(0x851873, bytes([4]))   # THREAD_ASYNCH flag
        m.uc.mem_write(0x84D6A0, bytes([16]))  # grid cx
        m.uc.mem_write(0x84D6A1, bytes([12]))  # grid cy
    else:
        m.uc.mem_write(addrs['chitin_ours'], struct.pack('<I', chitin))
        m.uc.mem_write(chitin + 0x17EC, struct.pack('<I', game + 0x9C))
        m.uc.mem_write(0xC548E8, bytes([0]))
        m.uc.mem_write(0xC548EC, bytes([4]))
        m.uc.mem_write(0xC548ED, bytes([5]))
        m.uc.mem_write(0xC548EF, bytes([4]))
        m.uc.mem_write(0xC5F74C, bytes([16]))
        m.uc.mem_write(0xC5F74D, bytes([12]))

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
    # 0x14 bumps to (0x14 & 0xf1) | ((0x14 - 2) & 0xe) == 0x12.
    'single-success': dict(W),
    # Four nodes / four points: cell idx 0 written by object 1 (which
    # also clears the flag, so objects 2-4 early-out on the callee
    # guard -- their caller-side GetDeny/GetPos/GetPersonalSpace/
    # GetAIType/ReleaseDeny still fire).  (-5,-6) truncates toward
    # zero to grid (0,0): negative WORLD arm without tripping the
    # bounds assert.  (319,239) -> grid (19,19) and (316,308) ->
    # (19,25): stride/height clamps leave empty x/y ranges ("far edge
    # clamped only when the near one is not").
    'multi-4-points': dict(W, ids=[0x1234, 1, -1, 0x7FFFFFFF],
                           pts=[(0, 0), (-5, -6), (319, 239), (316, 308)]),
    # ret 4, ret 4, then exhausted rets -> 0: two retries then success.
    'deny-retry': dict(W, deny='retry'),
    # ret 4, ret 5, then 0: both retry gates exercised.
    'deny-denied': dict(W, deny='denied'),
    # ret 2 (not 0/4/5): object skipped, no ppObj write, no
    # GetPos/GetPersonalSpace/GetAIType/RemoveObject/ReleaseDeny.
    'deny-miss': dict(W, deny='miss'),
    # False arm: masks 0x8f/0x70, K=0x10; seed 0x14 -> 0x04.
    'bumpable-false': dict(W, bumpable=0),
    # flag 0: the callee guard skips cells/Lock/Unlock/flag entirely;
    # every caller-side call still fires.
    'flag0-earlyout': dict(W, flag=0),
    # ps 0 -> radius (0-1)/2 == 0 (sign-fix divide): still 1x1.
    'ps0-single-cell': dict(W, ps=0),
    # ps 255 -> radius 127 from grid (0,0): every clamp fires, 16x12 =
    # 192 cell writes in row-major order -- the loop-order proof that
    # caught the column-major bug (fixed in daeabbb60).
    'ps255-clamp': dict(W, ps=255, pts=[(3, 4)]),
    # seed 0, bumpable 2 (any nonzero): 0 -> 0x0e (sub underflow arm).
    'cell-seed00': dict(W, seed=0, bumpable=2),
    # seed 0x71, false arm: (0x71 & 0x8f) | ((0x71 - 0x10) & 0x70)
    # == 0x61 (bits on both sides of the field mask).
    'cell-seed71': dict(W, seed=0x71, bumpable=0),
}
