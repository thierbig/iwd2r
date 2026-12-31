"""0x548B80 CSearchBitmap::GetNearestOpenSquare(this, CPoint pt, terrainTable, personalSpace, nDirection) -> CPoint

Evidence docs/evidence/548B80.md; listing /tmp/task-89-t3b11/x548B80.txt
(end 0x548EA8; ours src/CSearchBitmap.cpp:592).  sret ABI: the CPoint is
returned through a hidden pointer -- [esp+4]=&ret, [esp+8]=pt.x,
[esp+0xC]=pt.y, [esp+0x10]=terrainTable, [esp+0x14]=personalSpace,
[esp+0x18]=nDirection, `ret 0x18`; every exit tail (0x548e42/0x548e5c/
0x548e77/0x548e8d) loads EAX from [esp+0x4c] = the sret pointer, and the
recursion tail (0x548e36 `mov eax,esi`) returns it unchanged -- so
'returns': 'ptr' with the sret slot declared as the first named 'ref'
arg block ('retpt', c634b60 precedent) makes the returned coordinates a
compared 'arg:retpt' region instead of dropped stack writes.

Shape, from the listing: radius loop 0x548ba4..0x548e08.  Its head
0x548ba4 compares the radius (movsx bp) with cy ([this+0xea]), its back
edge 0x548df5..0x548e08 the incremented radius with cx ([this+0xe6]);
both exits reach the bDirectional test at 0x548e0e (ours: `nRadius <
cx && nRadius < cy`).  The hoisted first test of cx, 0x548b83/test/jle
0x548e8d, jumps straight to the return of pt when cx <= 0 (the flag is
still FALSE there).  Each ring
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
sides.  'arg_dwords' on idx1 records the two dwords behind &CPoint (the
probed x and y) after the masked pointer token: '0x00000000->x,y'.  So
every probe's CELL is compared call by call, not only how many calls
were made -- the probe order, the clamps at the grid edges, the side
step and the growth of the rings.  'rets' scripts the call that opens
(index = probe order), 'default' ret 0xFF keeps every other probe
impassable -- a scripted 'rets' list EXHAUSTS TO 0 (cost 0 = open), so
no-open sets must NOT carry rets.

Second read (2026-12-29): the listing 0x548B80..0x548EA5 read again,
statement by statement, against src/CSearchBitmap.cpp:592-685 -- same.
The switch is `movsx eax, word [esp+0x60]; cmp eax, 0xe; ja` (unsigned:
a negative direction takes the default arm), byte table 0x548ECC and
jump table 0x548EA8 map the eight arms exactly to the eight cases of
ours (dir 12 = nLeft 0 with the flag, arm 0x548BEB).  Bounds: nMinX =
max(pt.x + nLeft, 0) 0x548C4D..0x548C61, nMaxX = min(cx, pt.x + nRight)
0x548C67..0x548C7F, nMinY and nMaxY the same at 0x548C83..0x548CB1 with
[this+0xEA]; the loop variables are SHORTs in the original ((SHORT)
nMinX at 0x548CB9, movsx si / movsx di in the loop tests) and nStep is
the full LONG difference (0x548D0F..0x548D1E) -- ours casts the same
way.  The three exit tails 0x548E42 / 0x548E5C / 0x548E77 return
((LONG)(SHORT)x, nMinY), ((LONG)(SHORT)x, (LONG)(SHORT)y) and
((LONG)(SHORT)x, nMaxY); the nMinY / nMaxY stores are dwords.

The sets added then, each decided by the recorded cells: a 7x7 grid
(rings 0..6: 134 probes undirected, the box clamps to x and y 0..7, so
the row and the column ONE PAST the grid are probed -- in the original
too: the clamp is min(cx, ..), both sides ask GetCost for (7, y) and
(x, 7)), the same per direction; a 5x5 grid with pt on the corner
(0,0) (every ring clamps nMinX and nMinY to 0); cx=3, cy=6 (the loop
stops after ring 2: cx bounds the ring count, cy the rows); pt.x =
0x10001 (the (SHORT) cast of nMinX wraps to 1 in ring 0 and to 0 in
ring 1, where nStep = nMaxX - nMinX is negative and becomes 1); pt.x
past the grid only (no probe at all); three hits placed so that only
the right probe order finds them: ring 2's top row under both clamps,
ring 2's side row with step 4 (cells (1,2)..(3,2) are skipped), and the
last probe of a directed pass over the 7x7 grid.

NOT TESTED here: the cost itself and what the real GetCost (0x547B10,
own case) writes into nTableIndex -- the stub decides the cost and the
caller never reads nTableIndex; its address stays masked (an
uninitialised SHORT local on both sides). personalSpace only travels.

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
            'arg_masks': [None, 0, None, 0xFF, 0, 0xFF],
            # the probed cell: the two dwords behind &CPoint (x, y), so
            # the probe order, the clamps and the side step compare
            'arg_dwords': {1: [0, 4]}}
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

# Second read (2026-12-29): the stub records the probed cell, so rings
# beyond ring 1, the clamps at the grid edges and the side step compare.
_WIDE = dict(cx=7, cy=7, px=3, py=3)        # rings 0..6, 134 probes
SETS['wide-grid-miss'] = dict(_WIDE)
for _n in _D:
    # the same grid per direction (ring 0 of a vertical box probes its
    # single row twice: top row and bottom row are the same row)
    SETS['dir%d-wide-miss' % _n] = dict(_WIDE, dir=_n)
SETS['edge-clamp-miss'] = dict(cx=5, cy=5, px=0, py=0)
SETS['tall-grid-miss'] = dict(cx=3, cy=6, px=1, py=2)   # rings 0..2 only
# pt.x past SHORT range: (SHORT)nMinX wraps to 1 in ring 0 and to 0 in
# ring 1, where nStep = nMaxX - nMinX is negative and becomes 1
SETS['pt-high-word-x'] = dict(px=0x10001)
SETS['pt-beyond-x-only'] = dict(px=10, py=1)           # no probe at all
# open cell at the last probe of ring 2's top row with both clamps at 0
SETS['clamp-top-hit'] = dict(cx=5, cy=5, px=0, py=0, hit_at=8)
# open cell (4,2): ring 2's side row, reached only with step 4 (x = 0, 4)
SETS['side-step-skip'] = dict(cx=5, cy=5, px=2, py=2, hit_at=18)
# dir 12: the directed pass over the wide grid makes 104 probes; an open
# cell at its very last probe is (7,7), the row and column one past the
# grid (the clamp is min(cx, ..)) -> bottom-row tail, no recursion
SETS['dir12-wide-latehit'] = dict(_WIDE, dir=12, hit_at=103)
# the same, open at the 8th probe of the undirected recursion (ring 1,
# side row (2,4), step 2) -> returned through the recursion tail
SETS['dir12-wide-recursion-hit'] = dict(_WIDE, dir=12, hit_at=111)
