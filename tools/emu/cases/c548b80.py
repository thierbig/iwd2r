"""0x548B80 CSearchBitmap::GetNearestOpenSquare(this, CPoint pt, terrainTable, personalSpace, nDirection) -> CPoint

Evidence docs/evidence/548B80.md; listing /tmp/task-89-t3b11/x548B80.txt
(end 0x548EA8; ours src/CSearchBitmap.cpp:555).  sret ABI: the CPoint is
returned through a hidden pointer -- [esp+4]=&ret, [esp+8]=pt.x,
[esp+0xC]=pt.y, [esp+0x10]=terrainTable, [esp+0x14]=personalSpace,
[esp+0x18]=nDirection, `ret 0x18`; every exit tail (0x548e42/0x548e5c/
0x548e77/0x548e8d) loads EAX from [esp+0x4c] = the sret pointer, and the
recursion tail (0x548e36 `mov eax,esi`) returns it unchanged -- so
'returns': 'ptr' with the sret slot declared as the first named 'ref'
arg block ('retpt', c634b60 precedent) makes the returned coordinates a
compared 'arg:retpt' region instead of dropped stack writes.

Shape, from the listing: radius loop 0x548ba4..0x548e08 while
nRadius(movsx bp) < m_GridSquareDimensions.cx ([this+0xe6]); early exit
0x548b83/test/jle 0x548e8d when cx <= 0 stores pt unchanged.  Each ring
re-runs the direction switch (0x548bb0 movsx word [esp+0x60]; `ja 0xe`
default 0x548c45; byte table 0x548ecc -> jump table 0x548ea8): ebx=-r,
ebp=+r, arms set nLeft/nTop/nRight/nBottom (eax/esi/ecx/edi):
  dir 0: no top | 2: no right | 4: no right+top | 6: no right+bottom
  dir 8: no bottom | 10: no left+bottom | 12: no left | 14: no left+top
  odd / >14 / negative (unsigned ja) -> default arm = full box, and
  bDirectional ([esp+0x11]) stays FALSE only on the default arm.
Bounds: nMinX=max(pt.x+nLeft,0) 0x548c4d..0x548c5a, nMaxX=min(cx,pt.x+
nRight) 0x548c73..0x548c7f, same for y with [this+0xea].  Probe order:
top row (nMinY) x asc 0x548cc6..0x548d09, sides nMinY+1..nMaxY-1 step
max(nMaxX-nMinX,1) 0x548d0f..0x548da2, bottom row (nMaxY) x asc
0x548da8..0x548df3 -- so ring0 (all bounds = pt) probes pt TWICE (top
row + bottom row).  Each probe GetCost 0x547B10 (calls 0x548cee/
0x548d69/0x548dd8, thiscall, this=ECX, &CPoint temp + terrainTable +
personalSpace + &nTableIndex + bCheckBump=1) with the open test
`cmp al, byte ptr [0x84d6a3]` (COST_IMPASSABLE 255): != 255 -> return
the probed cell.  Full miss with bDirectional -> self-call 0x548e31
with nDirection=-1 (native recursion on both sides, unstubbed) writing
through the SAME sret slot.

Stubbed: GetCost only.  arg_masks mask the two stack-local pointers
(&CPoint temp idx1, &nTableIndex idx4 -- per-side frame addresses) and
keep the byte-width args as bytes (personalSpace idx3, bCheckBump
idx5); terrainTable idx2 is the shared fixture block address on both
sides.  'rets' scripts the call that opens (index = probe order),
'default' ret 0xFF keeps every other probe impassable -- a scripted
'rets' list EXHAUSTS TO 0 (cost 0 = open), so no-open sets must NOT
carry rets.

Ring probe counts for the default fixture cx=cy=2, pt=(1,1): ring0 = 2
(the pt double-probe); ring1 = 8 undirected (top 3 + sides x=0,2 +
bottom 3), 6 for dir0/dir8, 4 for dir2/4/6/10/12/14; a directed
all-miss adds the undirected recursion's 10 calls (2+8).  Directed
late-hit sets place the open cell at the LAST ring1 probe, so the
returned coordinates differ per direction: dir0 -> (2,2), dir2/dir4 ->
(1,2), dir6 -> (1,1), dir8/dir10 -> (2,1), dir12/dir14 -> (2,2).

MEASURED (oracle emu, 2026-12-03): see docs/evidence/548B80.md.
"""

import struct

CASE = {
    'name': 'CSearchBitmap::GetNearestOpenSquare',
    'short': 'SearchBitmap::NearestOpen',
    'exe': 0x548B80,
    'ours': 'CSearchBitmap::GetNearestOpenSquare',
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': ('m_GridSquareDimensions',),
    'field_mapped': True,
    'extra': {
        'getcost_orig': 0x547B10,
        'getcost_ours': ('map', '?GetCost@CSearchBitmap@@'
                         'QAEEABVCPoint@@PBEEAAFH@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same addresses on both sides
    off = ctx['off'][side]
    this = blk_alloc(CASE['this_size'])
    retpt = blk_alloc(8)                   # hidden sret slot
    ptx = blk_alloc(4)
    pty = blk_alloc(4)
    terr = blk_alloc(0x40)                 # content never read (stubbed)
    space = blk_alloc(4)
    dirb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('retpt', retpt, 8, 'ref'), ('ptx', ptx, 4, 'val'),
                 ('pty', pty, 4, 'val'), ('terrain', terr, 0x40, 'ref'),
                 ('space', space, 4, 'val'), ('dir', dirb, 4, 'val')])
    m.uc.mem_write(terr, b'\x5A' * 0x40)
    m.uc.mem_write(space, struct.pack('<I', inp.get('space', 1) & 0xFF))
    m.uc.mem_write(dirb, struct.pack('<i', inp.get('dir', -1)))
    m.uc.mem_write(ptx, struct.pack('<i', inp.get('px', 1)))
    m.uc.mem_write(pty, struct.pack('<i', inp.get('py', 1)))
    m.set_this(off['m_GridSquareDimensions'],
               struct.pack('<ii', inp.get('cx', 2), inp.get('cy', 2)))
    stub = {'name': 'CSearchBitmap::GetCost', 'kind': 'code',
            'addr': addrs['getcost_' + side], 'conv': 'thiscall',
            'nargs': 5, 'pop': 20, 'default': {'ret': 0xFF},
            # masks index raw = [this, &CPoint temp, terrainTable,
            # personalSpace, &nTableIndex, bCheckBump]: idx1/idx4 are
            # per-side stack addresses, idx3/idx5 compared as bytes,
            # this + terrainTable (the shared fixture block) at width.
            'arg_masks': [None, 0, None, 0xFF, 0, 0xFF]}
    if inp.get('hit_at') is not None:
        stub['rets'] = [0xFF] * inp['hit_at'] + [inp.get('hit_cost', 0)]
    m.add_stub(stub)
    return m


_D = (0, 2, 4, 6, 8, 10, 12, 14)
# last ring1 probe index (after ring0's 2 calls) and the cell it opens
_LATE = {0: (7, 2, 2), 2: (5, 1, 2), 4: (5, 1, 2), 6: (5, 1, 1),
         8: (7, 2, 1), 10: (5, 2, 1), 12: (5, 2, 2), 14: (5, 2, 2)}

SETS = {
    # ring0 first probe (top row) opens immediately -> tail 0x548e42
    'ring0-hit': dict(hit_at=0),
    # nonzero open cost (anything != 255) opens too
    'ring0-hit-cost1': dict(hit_at=0, hit_cost=1),
    # ring0's SECOND probe (bottom-row re-probe of pt) opens -> tail
    # 0x548e77; pins the ring0 double-probe
    'ring0-hit-second': dict(hit_at=1),
    # undirected full-box miss: 2 ring0 + 8 ring1 = 10 calls, return pt
    'undirected-miss': dict(),
    # in-range odd direction -> byte table default arm, same as -1
    'unknown-dir5': dict(dir=5),
    # > 14 -> `ja` default, same as -1
    'dir-overshoot': dict(dir=20),
    # negative -> unsigned `ja` default, same as -1
    'dir-negative': dict(dir=-2),
    # personalSpace 0 edge (value only feeds the stubbed GetCost)
    'space-zero-miss': dict(space=0),
}
for _n in _D:
    SETS['dir%d-miss-recursion' % _n] = dict(dir=_n)      # +10 recursion
for _n, (_hit, _hx, _hy) in _LATE.items():
    # open cell at the LAST directed ring1 probe -> per-direction
    # coordinates, and no recursion after the hit
    SETS['dir%d-latehit' % _n] = dict(dir=_n, hit_at=_hit, px=_hx, py=_hy)
SETS['recursion-hit'] = dict(dir=2, hit_at=7)   # hit in the recursion's
# own ring0 (its bottom-row probe) -> return through the 0x548e36 tail
SETS['out-of-range-pt'] = dict(px=10, py=10)    # 0 calls, return pt
SETS['negative-pt'] = dict(px=-5, py=-3)        # 0 calls, return pt
SETS['zero-dims'] = dict(cx=0, cy=0)            # early exit, 0 calls
SETS['small-grid'] = dict(cx=1, cy=1, px=0, py=0)   # 2+2 calls, (0,0)
SETS['clamp-edge-pt'] = dict(px=2, py=2)        # pt on the far corner
# cx=cy=5: ring1 has a sides band (y=nMinY+1..nMaxY-1, x step
# nMaxX-nMinX) -- hit the FIRST side probe (1,2) -> tail 0x548e5c
SETS['side-hit'] = dict(cx=5, cy=5, px=2, py=2, hit_at=5)
