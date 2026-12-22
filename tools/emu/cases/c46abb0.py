"""0x46ABB0 CGameArea::CheckWalkable(start, goal, terrainTable,
personalSpace, bCheckIfExplored) -- grid walkability line walk -- BOOL.

The exe body (0x46ABB0..0x46AF3F): NULL assert on terrainTable
(0x780c00, __LINE__ 608), `start == goal` -> TRUE, the distance gate
`(dx*dx + 16*dy*dy/9) > field_E*field_E*SQUARE_SIZExSQUARE_SIZE`
-> FALSE (magic 0x38e38e39 /9; field_E is the signed word
[this+0x86e]), startSearch/goalSearch = pt / GRID_SQUARE_SIZEXY
(bytes 0x84d6a0/0x84d6a1), two bounds checks vs
m_search.m_GridSquareDimensions ([this+0x852]/[this+0x856]),
`startSearch == goalSearch` -> TRUE, the bCheckIfExplored pre-checks
IsTileExplored(0x553bd0, PointToTile(start)) then IsTileVisible
(0x553c00, PointToTile(goal)) with PointToTile INLINED (word
[this+0x866] = m_nWidth; SQUARE_SIZE bytes 0x84edd6/0x84edd7), the
deltaExact branch on |dSy| < |dSx| (abs inlined via cdq/xor/sub;
EXACT_SCALE word 0x85bb74), tempPoint = (1<<(ES-1)) + (SS<<ES), then
the while (startSearch != goalSearch) loop: GetCost (0x547b10,
this+0x76c, 5 stack args) == COST_IMPASSABLE (byte 0x84d6a3) ->
FALSE, optional in-loop IsTileExplored(PointToTile(SS*GRID)) ->
FALSE, tempPoint += deltaExact, startSearch = tempPoint >> ES, exit
TRUE.  Ours (src/CGameArea.cpp:429, // 0x46ABB0,
?CheckWalkable@CGameArea@@QAEHABVCPoint@@0PBEEE@Z) is the same body
statement for statement; ours' compiler calls PointToTile /
IsTileExplored / IsTileVisible out-of-line through ILT thunks
(0x418287/0x40dac6/0x41168a) where the exe inlines PointToTile only.
Static-const traffic is self-read from each image's own .rdata and
the bytes were verified equal: GRID_SQUARE 16/12, SQUARE_SIZE 32/32,
EXACT_SCALE 10, COST_IMPASSABLE 0xFF.

Fixture: this (CGameArea, 0xB60) zero-filled except the planted
m_visibility (CVisibilityMap at +0x860: m_pMap -> a 1024-byte map
block, m_nWidth=16, m_nMapSize per set, field_E=50) and m_search
(CSearchBitmap at +0x76c: m_GridSquareDimensions = 64x64).  Map bytes
are per-set: 0xFF keeps both real predicate paths TRUE (explored bit7
+ visible 0x3f), 0x3F clears only EXPLORED_FLAG, 0x80 clears only
VISIBILITY_MASK, with per-set index patches.  IsTileExplored /
IsTileVisible / PointToTile run REAL on both sides (exe's out-of-line
copies at 0x553bd0/0x553c00, ours' map bodies) -- their bounds+mask
semantics are part of what this case checks.

Deliberate shape, NOT compared:
- CSearchBitmap::GetCost is stubbed SYMMETRICALLY at the real bodies
  (exe 0x547B10, ours' map symbol) with a per-set scripted ret
  sequence (costs, ending in COST_IMPASSABLE for the blocked set).
  Its arg record is compared EXCEPT the two stack-pointer args
  (&startSearch, &nTableIndex -- per-side frames) which arg_masks
  zero out; terrainTable + personalSpace + the trailing TRUE literal
  + the receiver (this+0x76c, same address both sides) are compared,
  so the stub call SEQUENCE (count and per-call args) pins ours' loop
  step count to the exe's.  nTableIndex is a dead local after the
  loop on both sides, so the stub writes nothing.
- The rets sequences are sized past the exe's 13-iteration walk;
  a rets exhaust decays to 0 (passable), and the walk converges by
  arithmetic, so a fixture/script mismatch degrades the verdict, it
  never hangs the machine.
"""
import struct

CASE = {
    'name': 'CGameArea::CheckWalkable',
    'short': 'CheckWalkable: distance gate + bounds + explored checks + walk loop',
    'exe': 0x46ABB0,
    'ours': ('map', '?CheckWalkable@CGameArea@@QAEHABVCPoint@@0PBEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB60,
    'members': [],
    'extra': {
        'getcost_orig': 0x547B10,
        'getcost_ours': ('map',
                         '?GetCost@CSearchBitmap@@QAEEABVCPoint@@PBEEAAFH@Z'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': False,
    'sets': [],
}

# fixture constants (exe .rdata bytes verified equal to ours')
GRID_X, GRID_Y = 16, 12      # CPathSearch::GRID_SQUARE_SIZEX/SIZEY
SQ = 32                      # CVisibilityMap::SQUARE_SIZEX/SIZEY
ES = 10                      # CGameSprite::EXACT_SCALE
IMPASSABLE = 0xFF            # CPathSearch::COST_IMPASSABLE
MAP_BYTES = 1024

SETS = {
    # start==goal short-circuit before anything else
    'same-point': {
        'start': (320, 160), 'goal': (320, 160), 'chk': 0,
        'fill': 0xFF, 'costs': [1] * 20,
    },
    # distance gate: dx=1300 -> 1690000; 16*dy*dy/9 = 4551111; sum
    # 6241111 > field_E^2*SQ^2 = 2560000 -> FALSE before any bounds work
    'too-far': {
        'start': (0, 0), 'goal': (1300, 1600), 'chk': 0,
        'fill': 0xFF, 'costs': [1] * 20,
    },
    # negative startSearch hits the first bounds check (< 0)
    'start-oob': {
        'start': (-100, -100), 'goal': (320, 160), 'chk': 0,
        'fill': 0xFF, 'costs': [1] * 20,
    },
    # goalSearch (67,68) vs 64x64 grid hits the second bounds check;
    # distance passes (2343029 <= 2560000) so this isolates the goal arm
    'goal-oob': {
        'start': (0, 0), 'goal': (1074, 818), 'chk': 0,
        'fill': 0xFF, 'costs': [1] * 20,
    },
    # same grid cell exits TRUE before the bCheckIfExplored pre-checks
    'same-cell': {
        'start': (100, 100), 'goal': (110, 105), 'chk': 1,
        'fill': 0xFF, 'costs': [1] * 20,
    },
    # map explored bit clear everywhere: pre-check IsTileExplored -> FALSE
    'explored-pre-fail': {
        'start': (200, 200), 'goal': (400, 300), 'chk': 1,
        'fill': 0x3F, 'costs': [1] * 20,
    },
    # explored ok but visibility 0x3f masked off: IsTileVisible -> FALSE
    'visible-pre-fail': {
        'start': (200, 200), 'goal': (400, 300), 'chk': 1,
        'fill': 0x80, 'costs': [1] * 20,
    },
    # real IsTileExplored bounds path: tile 102 >= m_nMapSize 4 -> FALSE
    'mapsize-bounds': {
        'start': (200, 200), 'goal': (400, 300), 'chk': 1,
        'fill': 0xFF, 'mapsize': 4, 'costs': [1] * 20,
    },
    # the full walk: SS=(12,16) -> GS=(25,25), x-major, 13 GetCost calls,
    # converges (y hits 25 at the same 13th step) -> TRUE
    'walk-ok': {
        'start': (200, 200), 'goal': (400, 300), 'chk': 0,
        'fill': 0xFF, 'costs': [1] * 20,
    },
    # same walk, 3rd GetCost returns COST_IMPASSABLE -> FALSE at call 3
    'walk-blocked': {
        'start': (200, 200), 'goal': (400, 300), 'chk': 0,
        'fill': 0xFF, 'costs': [1, 1, IMPASSABLE] + [1] * 17,
    },
    # chk=1 with everything explored: pre-checks + all 13 in-loop
    # IsTileExplored calls pass -> TRUE
    'walk-explored-ok': {
        'start': (200, 200), 'goal': (400, 300), 'chk': 1,
        'fill': 0xFF, 'costs': [1] * 20,
    },
    # in-loop explored fail: tiles 102/102 pass, the 3rd in-loop tile
    # (SS=(14,17) -> 14/2 + 16*(17*12/32) = 103) is patched unexplored
    # -> FALSE at GetCost call 3
    'walk-explored-fail': {
        'start': (200, 200), 'goal': (400, 300), 'chk': 1,
        'fill': 0xFF, 'patch': {103: 0x3F}, 'costs': [1] * 20,
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    # -- args: start/goal by reference, terrainTable/personalSpace/chk
    # by value (pointer cell + byte-as-dword cells)
    start_blk = blk_alloc(8)
    goal_blk = blk_alloc(8)
    terrain = blk_alloc(64)
    terrain_cell = blk_alloc(4)
    ps_cell = blk_alloc(4)
    chk_cell = blk_alloc(4)
    this = blk_alloc(CASE['this_size'])

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('start', start_blk, 8, 'ref'),
                 ('goal', goal_blk, 8, 'ref'),
                 ('terrainTable', terrain_cell, 4, 'val'),
                 ('personalSpace', ps_cell, 4, 'val'),
                 ('bCheckIfExplored', chk_cell, 4, 'val')])

    m.uc.mem_write(start_blk, struct.pack('<ii', *inp['start']))
    m.uc.mem_write(goal_blk, struct.pack('<ii', *inp['goal']))
    m.uc.mem_write(terrain_cell, struct.pack('<I', terrain))
    m.uc.mem_write(ps_cell, struct.pack('<I', 2))
    m.uc.mem_write(chk_cell, struct.pack('<I', inp['chk']))
    m.uc.mem_write(terrain, bytes([0x30]) * 64)

    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'ours':
        ga = layout.our_offsets(pdb, 'CGameArea')
        vis_off = ga['m_visibility'][0]
        assert vis_off == 0x860, hex(vis_off)
        search_off = ga['m_search'][0]
        assert search_off == 0x76C, hex(search_off)
        vm = layout.our_offsets(pdb, 'CVisibilityMap')
        pmap_off = vm['m_pMap'][0]
        assert pmap_off == 0x0, hex(pmap_off)
        w_off = vm['m_nWidth'][0]
        assert w_off == 0x6, hex(w_off)
        msize_off = vm['m_nMapSize'][0]
        assert msize_off == 0xA, hex(msize_off)
        fe_off = vm['field_E'][0]
        assert fe_off == 0xE, hex(fe_off)
        sb = layout.our_offsets(pdb, 'CSearchBitmap')
        gdims_off = sb['m_GridSquareDimensions'][0]
        assert gdims_off == 0xE6, hex(gdims_off)
    else:
        # exe layout (verified in the disasm: 0x469c15 builds m_visibility
        # at +0x860, m_search +0x76c; CVisibilityMap +0x0/+0x6/+0xa/+0xe;
        # m_GridSquareDimensions CSize at CSearchBitmap+0xe6)
        vis_off, search_off = 0x860, 0x76C
        pmap_off, w_off, msize_off, fe_off = 0x0, 0x6, 0xA, 0xE
        gdims_off = 0xE6

    # -- m_visibility: m_pMap -> map block, m_nWidth, m_nMapSize, field_E
    mapblk = blk_alloc(MAP_BYTES)
    fill = bytes([inp['fill']]) * MAP_BYTES
    buf = bytearray(fill)
    for idx, val in inp.get('patch', {}).items():
        buf[idx] = val
    m.uc.mem_write(mapblk, bytes(buf))
    m.uc.mem_write(this + vis_off + pmap_off, struct.pack('<I', mapblk))
    m.uc.mem_write(this + vis_off + w_off, struct.pack('<h', MAP_BYTES // 64))
    m.uc.mem_write(this + vis_off + msize_off,
                   struct.pack('<I', inp.get('mapsize', MAP_BYTES)))
    m.uc.mem_write(this + vis_off + fe_off, struct.pack('<h', 50))

    # -- m_search.m_GridSquareDimensions = 64x64
    m.uc.mem_write(this + search_off + gdims_off, struct.pack('<ll', 64, 64))

    def stub(name, addr, conv, nargs, pop, kind='iat', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # GetCost, SYMMETRIC at the real bodies; scripted per-set rets.  The
    # compared arg record keeps receiver + terrainTable + personalSpace +
    # the TRUE literal and zeroes the two per-side stack pointers (see
    # docstring).  Receiver is arg slot 0 per the machine's arg_masks
    # convention.
    stub('CSearchBitmap::GetCost', addrs['getcost_' + side], 'thiscall',
         5, 20, kind='code',
         arg_masks=[0xFFFFFFFF, 0, 0xFFFFFFFF, 0xFF, 0, 0xFFFFFFFF],
         rets=list(inp['costs']))

    return m
