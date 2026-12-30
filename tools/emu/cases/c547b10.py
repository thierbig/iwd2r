"""0x547B10 CSearchBitmap::GetCost(this, const CPoint& point,
const BYTE* terrainTable, BYTE personalSpace, SHORT& nTableIndex,
BOOL bCheckBump) -> BYTE (thiscall, ret 0x14).

Terrain cost of one search cell plus a personal-space sweep.  exe decode
(/tmp/t205/547b10-ann.txt, annotate.py 0x547B10):

    0x547B19-31  assert terrainTable != NULL (UtilAssert 0x780C00, line
                 0x109, file/expr strings; cdecl, add esp 0x10)
    0x547B3D     m_resSearch.GetBitCount(1) (0x7B2E90, thiscall on `this`)
    0x547B4E-    8bpp arm: GetPixelValue(point.x, point.y, 1) (0x7B30C0),
                 word store to *nTableIndex; terrainTable[pixel >> 4]
                 compared against COST_IMPASSABLE at [0x84d6a3] (== 255,
                 src/CPathSearch.cpp cite).  Not impassable:
                 0x547B91-9d hug chain mov ebp,[0x8cf6dc]; [ebp+0x1c54]
                 (m_pObjectGame); cmp dword [ebp+0x4476],0
                 (CGameOptions::m_bTerrainHugging; 0x43EA + 0x8C, see
                 CInfGame.h/CGameOptions.h annotations) ->
                 totalCost = min(table[i] * ((pixel & 0xf) + 2) / 2, 254)
                 (imul / sar 1 / min against const-1), else
                 totalCost = table[i].  Impassable: totalCost = 255.
                 Both arms: sar di,4; word store (nTableIndex >>= 4).
    0x547BD5-BFC 4bpp arm: totalCost = table[pixel], single store, no
                 shift.
    0x547C00-C0A tail: totalCost == [0x84d6a3] -> return it.
    0x547C10-C1E radius = ((personalSpace & 0xff) - 2) sar 1 -- ARITHMETIC
                 SHIFT, i.e. floor division: personalSpace 1 gives -1,
                 not the 0 a truncating `/ 2` produces (see below).
    0x547C23-C6D minX = max(point.x - radius, 0) (setle/dec/and idiom),
                 maxX = min(point.x + radius, m_GridSquareDimensions.cx
                 [esi+0xe6]); same for y against [esi+0xea].
    0x547C7D     GetBitCount(1) again -> shift = 4 (8bpp) else 0.
    0x547C9D-CEA scan: x outer ([esp+0x20] vs maxX), y inner (word cursor
                 vs maxY), inclusive bounds; GetPixelValue(x, y, 1),
                 totalCost = table[pixel >> shift], impassable -> return.
    0x547D06-18  GetMobileCost(&point, terrainTable, personalSpace,
                 bCheckBump) (0x547D30); al == 0 -> totalCost.

Ours (src/CSearchBitmap.cpp GetCost) is the same shape.  FINDING fixed in
the same commit as this case: ours computed radius = (personalSpace - 2)
/ 2 -- C truncation toward zero -- while the exe floor-divides via
`sar eax, 1` at 0x547C1E.  They disagree exactly at personalSpace == 1
(trunc: radius 0 -> the scan re-reads the origin cell, one extra
GetPixelValue; sar: radius -1 -> scan skipped).  Set 'ps1-sar-div' pins
the exe semantics; ours now uses `>> 1` (MSVC arithmetic shift, the
same value the exe computes; not UB).

Fixtures.  this_size 0xF4 (c548f30/c547a00); only m_GridSquareDimensions
is planted (5 x 4 grid, live offsets both sides); m_pDynamicCost is
unused by GetCost (GetMobileCost is stubbed).  terrainTable is a 0x100
scratch table pushed by value (cell holds the table address; 0 for the
null-table set) so the null arm can push NULL like the exe's push ebp.
m_resSearch lives at offset 0 (CSearchBitmap.h), so the CVidBitmap stubs
take `this` on both sides (c547a00).  COST_IMPASSABLE is read from each
image's own storage (exe [0x84d6a3], ours the static's cell) -- not
planted.

Game seam (c406250): chitin cell (exe 0x8cf6dc / ours map
?g_pBaldurChitin@@3PAVCBaldurChitin@@A, ours' code references the global
directly) -> chitin blob at +m_pObjectGame (exe inline 0x1c54 / ours
live PDB offset) -> game blob, m_bTerrainHugging byte at exe 0x4476 /
ours live nested offset (asserted == 0x4476; the header static_asserts
the same numbers).  GetObjectGame and GetOptions run FOR REAL on ours
(trivial readers of the planted pointers); the exe reads [ebp+0x4476]
directly.  One byte, planted per side at the same absolute game offset.

Stubs, both sides: GetBitCount (thiscall, ret 4), GetPixelValue
(thiscall, ret 0xc, scripted per-call rets in scan order), GetMobileCost
(thiscall, ret 0x10, args compared unmasked: same point pointer, table
pointer, personalSpace, bCheckBump must reach it), and UtilAssert as a
noreturn tripwire (c4c70e0): the null-table set terminates at UtilAssert
on both sides with the same "terrainTable != NULL" expr -> noreturn
EQUAL.  Unmapped stub rets fall back to the head pixel (benign: its
table cell is non-impassable in every scripted set).

Expected verdicts: full EQUAL per set -- writes are the two 8bpp word
stores to *nTableIndex (value then >> 4) or the single 4bpp store, and
the return value; 'ps1-sar-div' pins the radius semantics that the
FIXING commit aligns.

Second read (2026-12-29): the whole listing (0x547B10-0x547D2F) against
src/CSearchBitmap.cpp:155 and our compiled 0x80DE50: same, call for call
and store for store.  The push 0x1 at 0x547B46 is the third argument of
GetPixelValue in both arms; the exe keeps maxY in the dead nTableIndex
argument slot ([esp+0x38] at 0x547C58), ours keeps (nTableIndex & 0xF) +
2 in the same slot ([ebp+0x14] at 0x80DEE7); the hug cost is imul / sar
1 clamped at 254 by the signed jl at 0x547BC2 (ours shr 1 / jge, equal
because the product is never negative); nTableIndex >>= 4 in all three
8bpp arms; the bounds are inclusive and clamp against cx / cy, not cx-1
/ cy-1; the cursors are sign-extended WORDs in the exe (movsx edi,cx /
movsx eax,bp) and ints in ours, the same for every grid coordinate; the
raw personalSpace DWORD goes to GetMobileCost unmasked on both sides.
20 more sets: impassable in the first (4 calls) and a middle (9 calls)
sweep cell; odd hug product (7); the clamp edge, 253 stays and 255
becomes 254; hug flag -1 (read as a whole DWORD); table cost 0 with and
without hugging; impassable head with hugging on; GetMobileCost
returning 255; personalSpace 3 and 255 (the whole grid plus the sentinel
row and column, 34 calls); a 4 bpp sweep (shift 0, raw index); 24 bpp
takes the raw arm; a rectangle clipped by x < 0 and by y < 0 (3 cells
each); four empty rectangles (x < 0: no outer turn; y < 0 and y beyond
the grid: the inner loop is entered zero times, jg 0x547CF4 each turn;
x beyond the grid).

MEASURED 2026-12-29: 32/32 EQUAL, 34/35 blocks (was 33/35); the missed
block is the add esp,0x10 after the noreturn assert (0x547B36).
"""

import struct
from pathlib import Path

CX, CY = 5, 4

CASE = {
    'name': 'CSearchBitmap::GetCost',
    'short': 'SearchBitmap::GetCost',
    'exe': 0x547B10,
    'ours': ('map', '?GetCost@CSearchBitmap@@QAEEABVCPoint@@PBEEAAFH@Z'),
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': ('m_pDynamicCost', 'm_GridSquareDimensions'),
    'field_mapped': True,
    'extra': {
        'bits_orig': 0x7B2E90,
        'bits_ours': ('map', '?GetBitCount@CVidBitmap@@QAEFH@Z'),
        'pix_orig': 0x7B30C0,
        'pix_ours': ('map', '?GetPixelValue@CVidBitmap@@QAEEHHE@Z'),
        'mob_orig': 0x547D30,
        'mob_ours': ('map', '?GetMobileCost@CSearchBitmap@@QAEEABVCPoint@@PBEEH@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u8',
}

EXE_GAME_IN_CHITIN = 0x1C54
EXE_MBT_IN_GAME = 0x4476


def _radius(ps):
    # exe 0x547C16-0x547C1E: and 0xff / sub 2 / sar 1 (floor division).
    return (ps - 2) >> 1


def _cells(px, py, r):
    # exe 0x547C23-C6D clamps against 0 and cx/cy (not cx-1), inclusive.
    x0, x1 = max(px - r, 0), min(px + r, CX)
    y0, y1 = max(py - r, 0), min(py + r, CY)
    return [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]


def _pix(x, y):
    return (((x + y * 5) & 0xF) << 4) | ((x * 3 + y) & 0xF)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]

    this = blk_alloc(CASE['this_size'])
    pt = blk_alloc(8)
    table = blk_alloc(0x100)
    ttc = blk_alloc(4)        # holds the terrainTable pointer (0 = NULL)
    idx = blk_alloc(4)
    ps = blk_alloc(4)
    bcb = blk_alloc(4)
    game = blk_alloc(0x4000)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('point', pt, 8, 'ref'),
                 ('terrainTable', ttc, 4, 'val'),
                 ('personalSpace', ps, 4, 'val'),
                 ('nTableIndex', idx, 4, 'ref'),
                 ('bCheckBump', bcb, 4, 'val')])

    m.set_arg('point', 0, struct.pack('<ii', *inp['pt']))
    m.set_arg('terrainTable', 0,
              struct.pack('<I', 0 if inp.get('tt_null') else table))
    tt = bytearray([10] * 0x100)
    for k, v in inp.get('tt', {}).items():
        tt[k] = v
    m.uc.mem_write(table, bytes(tt))
    m.set_arg('nTableIndex', 0, struct.pack('<i', 0x7777))
    m.set_arg('personalSpace', 0, struct.pack('<I', inp['ps']))
    m.set_arg('bCheckBump', 0, struct.pack('<I', inp['bcb']))
    m.set_this(off['m_GridSquareDimensions'], struct.pack('<ii', CX, CY))

    # Game seam: chitin cell -> chitin blob -> game -> hug byte.  The exe
    # offsets are frozen from the listing; ours resolves live from the
    # build PDB and must land on the same absolute cell (CInfGame.h pins
    # m_cOptions at 0x43EA, CGameOptions.h m_bTerrainHugging at 0x8C).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        mbt = layout.nested_offset(pdb, 'CInfGame',
                                   ('m_cOptions', 'm_bTerrainHugging'))
        assert mbt == EXE_MBT_IN_GAME, hex(mbt)
    else:
        game_in_chitin = EXE_GAME_IN_CHITIN
        mbt = EXE_MBT_IN_GAME
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin, struct.pack('<I', game))
    m.uc.mem_write(game + mbt,
                   struct.pack('<I', inp.get('hug', 0) & 0xFFFFFFFF))

    # Scan-order GetPixelValue script: head pixel first, then the sweep
    # rectangle in x-outer/y-inner order (both sides' loop shape).  With
    # the sar radius (post-fix) the ps 0/1 sets scan nothing.
    r = _radius(inp['ps'])
    cells = _cells(inp['pt'][0], inp['pt'][1], r)
    pix_rets = [inp['head']] + [_pix(x, y) for x, y in cells]

    m.add_stub({'name': 'CVidBitmap::GetBitCount', 'kind': 'code',
                'addr': addrs['bits_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['bits']},
                'rets': [inp['bits'], inp['bits']]})
    m.add_stub({'name': 'CVidBitmap::GetPixelValue', 'kind': 'code',
                'addr': addrs['pix_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xC,
                'default': {'ret': inp['head']},
                'rets': pix_rets})
    m.add_stub({'name': 'CSearchBitmap::GetMobileCost', 'kind': 'code',
                'addr': addrs['mob_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 0x10,
                'default': {'ret': 0},
                'rets': [inp['mob']]})
    # UTIL_ASSERT tripwire (c4c70e0): only the null-table set reaches it;
    # arg 2 (the expr string) compared by content, the rest masked.
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})
    return m


SETS = {
    # 8bpp, hug off, ps 2 (radius 0, single-cell sweep), mobile 0 ->
    # totalCost = table[7] = 10; nTableIndex 0x76 then 0x7.
    'b8-mobile0':   dict(pt=(2, 1), ps=2, bcb=0, hug=0, bits=8,
                         head=0x76, tt={}, mob=0),
    # hug on: totalCost = (6+2) * 8 / 2 = 32.
    'b8-hug-on':    dict(pt=(2, 1), ps=2, bcb=0, hug=1, bits=8,
                         head=0x76, tt={7: 8}, mob=0),
    # hug clamp: 0xFD -> (13+2) * 200 / 2 = 1500 -> COST_IMPASSABLE-1.
    'b8-hug-clamp': dict(pt=(2, 1), ps=2, bcb=0, hug=1, bits=8,
                         head=0xFD, tt={15: 200}, mob=0),
    # head cell impassable -> totalCost 255 returned before the second
    # GetBitCount / any sweep / GetMobileCost; nTableIndex still >>= 4.
    'b8-imp-head':  dict(pt=(2, 1), ps=2, bcb=0, hug=0, bits=8,
                         head=0x76, tt={7: 255}, mob=0),
    # 3x3 sweep (ps 4, radius 1) around (2,1); only the LAST cell (3,2)
    # is impassable (table[13]) -- the full 9-cell walk must happen in
    # x-outer/y-inner order before the early return.
    'b8-scan-imp':  dict(pt=(2, 1), ps=4, bcb=1, hug=0, bits=8,
                         head=0x76, tt={13: 255}, mob=0),
    # same sweep, nothing impassable -> GetMobileCost decides (7).
    'b8-scan-mob':  dict(pt=(2, 1), ps=4, bcb=1, hug=0, bits=8,
                         head=0x76, tt={}, mob=7),
    # 4bpp: raw pixel indexes the table (0x0D), single nTableIndex store,
    # no shift, sweep shift 0.
    'b4-raw':       dict(pt=(2, 1), ps=2, bcb=0, hug=0, bits=4,
                         head=0x0D, tt={13: 13}, mob=0),
    # ps 0: radius -1 on both formulas (even numerator) -> sweep skipped,
    # GetBitCount still called twice.
    'ps0-noscan':   dict(pt=(2, 1), ps=0, bcb=0, hug=0, bits=8,
                         head=0x76, tt={}, mob=0),
    # ps 1: the sar/floor-vs-truncation discriminator -- exe radius -1
    # (sub 2 / sar 1 at 0x547C1B-0x547C1E), sweep skipped.  A truncating
    # ours computes 0 and re-reads the origin cell (one extra
    # GetPixelValue): DIFF before the FIXING commit, EQUAL after.
    'ps1-sar-div':  dict(pt=(2, 1), ps=1, bcb=0, hug=0, bits=8,
                         head=0x76, tt={}, mob=0),
    # origin corner: clamps hit max(..., 0); 2x2 sweep; table[0] = 4.
    'edge-00':      dict(pt=(0, 0), ps=4, bcb=0, hug=0, bits=8,
                         head=0x00, tt={0: 4}, mob=0),
    # far corner (cx-1, cy-1) with radius 1: maxX/maxY reach cx/cy (the
    # clamp is against cx, not cx-1, on both images) -> 3x3 sweep reads
    # the sentinel row/column pixels through the stub.
    'edge-corner':  dict(pt=(4, 3), ps=4, bcb=1, hug=0, bits=8,
                         head=0x3F, tt={}, mob=0),
    # terrainTable == NULL -> UtilAssert on both sides (noreturn EQUAL).
    'null-tt':      dict(pt=(2, 1), ps=2, bcb=0, hug=0, bits=8,
                         head=0x76, tt={}, mob=0, tt_null=True),
    # second read.  Sweep order around (2,1), radius 1, table index =
    # pixel >> 4: (1,0)=1 (1,1)=6 (1,2)=11 (2,0)=2 (2,1)=7 (2,2)=12
    # (3,0)=3 (3,1)=8 (3,2)=13.
    # impassable in the FIRST sweep cell: one sweep read, then return 255.
    'b8-scan-imp-first': dict(pt=(2, 1), ps=4, bcb=1, hug=0, bits=8,
                              head=0x76, tt={1: 255}, mob=0),
    # impassable in the sixth cell (2,2): six sweep reads, (3,x) never read.
    'b8-scan-imp-mid':   dict(pt=(2, 1), ps=4, bcb=1, hug=0, bits=8,
                              head=0x76, tt={12: 255}, mob=0),
    # hug on, odd product: (1+2) * 5 = 15, sar 1 -> 7.
    'b8-hug-odd':        dict(pt=(2, 1), ps=2, bcb=0, hug=1, bits=8,
                              head=0x71, tt={7: 5}, mob=0),
    # hug clamp edge: (11+2) * 39 = 507 -> 253 stays; (15+2) * 30 = 510 ->
    # 255 -> clamped to 254 by the signed jl at 0x547BC2.
    'b8-hug-253':        dict(pt=(2, 1), ps=2, bcb=0, hug=1, bits=8,
                              head=0xFB, tt={15: 39}, mob=0),
    'b8-hug-255':        dict(pt=(2, 1), ps=2, bcb=0, hug=1, bits=8,
                              head=0xFF, tt={15: 30}, mob=0),
    # the hug flag is tested as a whole DWORD (cmp dword,0): -1 hugs too.
    'b8-hug-neg':        dict(pt=(2, 1), ps=2, bcb=0, hug=-1, bits=8,
                              head=0x76, tt={7: 8}, mob=0),
    # table cost 0 with and without hugging: totalCost 0 is not
    # impassable, the sweep runs and GetMobileCost still decides.
    'b8-hug-zero':       dict(pt=(2, 1), ps=2, bcb=0, hug=1, bits=8,
                              head=0x76, tt={7: 0}, mob=0),
    'b8-zero':           dict(pt=(2, 1), ps=2, bcb=0, hug=0, bits=8,
                              head=0x76, tt={7: 0}, mob=0),
    # the impassable test comes before the hug read: hug on changes nothing.
    'b8-imp-head-hug':   dict(pt=(2, 1), ps=2, bcb=0, hug=1, bits=8,
                              head=0x76, tt={7: 255}, mob=0),
    # GetMobileCost itself returns impassable: returned as it is (al).
    'b8-mob-imp':        dict(pt=(2, 1), ps=4, bcb=1, hug=0, bits=8,
                              head=0x76, tt={}, mob=255),
    # personalSpace 255: radius 126, the rectangle is the whole 5x4 grid
    # plus the sentinel row and column (clamp against cx/cy): 30 sweep
    # reads after the head read, then GetMobileCost.
    'ps255-full':        dict(pt=(2, 1), ps=255, bcb=1, hug=0, bits=8,
                              head=0x76, tt={}, mob=0),
    # personalSpace 3: radius 0 like personalSpace 2.
    'ps3':               dict(pt=(2, 1), ps=3, bcb=0, hug=0, bits=8,
                              head=0x76, tt={}, mob=0),
    # 4 bpp sweep: shift 0, the raw pixel indexes the table; the last cell
    # (3,2) = 0xDB is impassable.
    'b4-scan-imp':       dict(pt=(2, 1), ps=4, bcb=1, hug=0, bits=4,
                              head=0x0D, tt={0xDB: 255}, mob=0),
    # any bit count but 8 takes the raw arm (cmp ax,8 / jne).
    'bits24-raw':        dict(pt=(2, 1), ps=2, bcb=0, hug=0, bits=24,
                              head=0x0D, tt={13: 13}, mob=0),
    # point outside the grid, rectangle clipped by the max(..., 0) side:
    # x = -1 -> column 0 only, rows 0..2 (3 cells); y = -1 -> row 0 only,
    # columns 0..2 (3 cells).
    'neg-x-partial':     dict(pt=(-1, 1), ps=4, bcb=0, hug=0, bits=8,
                              head=0x76, tt={}, mob=0),
    'neg-y-partial':     dict(pt=(1, -1), ps=4, bcb=0, hug=0, bits=8,
                              head=0x76, tt={}, mob=0),
    # empty rectangles: max(x - r, 0) > cx (x < 0, no outer turn), the inner
    # loop entered zero times (y < 0, or y beyond the grid: jg 0x547CF4
    # from the loop head each turn), x beyond the grid (no outer turn).
    'neg-x-noscan':      dict(pt=(-3, 2), ps=4, bcb=0, hug=0, bits=8,
                              head=0x76, tt={}, mob=0),
    'neg-y-noscan':      dict(pt=(2, -7), ps=8, bcb=0, hug=0, bits=8,
                              head=0x76, tt={}, mob=0),
    'far-y-noscan':      dict(pt=(2, 9), ps=4, bcb=0, hug=0, bits=8,
                              head=0x76, tt={}, mob=0),
    'far-x-noscan':      dict(pt=(7, 2), ps=4, bcb=0, hug=0, bits=8,
                              head=0x76, tt={}, mob=0),
}
