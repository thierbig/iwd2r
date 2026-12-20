"""0x51D6C0 CPathSearch::EstimateCost(LONG, LONG*, SHORT)

exe 0x51D6C0 (thiscall, this unused -- `push ecx`/`pop ecx` bracket, ret 0xC):

- minimumCost = 0x19999999 (0x51D6DC).
- PositionToPoint INLINED into the exe here: idiv by WORD 0x84D69C
  (GRID_ACTUALX 320), x = pos %% 320, y = GRID_ACTUALY [0x84D69E] -
  pos/320 - 1 (0x51D6D5-0x51D6F5). Both images carry the const
  initializers in .rdata (exe bytes 40 01 40 01 verified), so no
  fixture writes are needed -- each side reads 320 from its own image.
  ours calls the real PositionToPoint instead of inlining (extra CALLs,
  same stored values); that call-count delta is why the verdicts are
  EQUAL(state), not plain EQUAL.
- goal loop 0x51D70C-0x51D781: skip goal == -1 (0x51D712); per goal
  inlined PositionToPoint (0x51D717-0x51D72A), abs diffs via the two
  conditional sub pairs (0x51D72B-0x51D745), nDiagonal = min diff in
  eax, nOrthogonal = max-min in edx, cost = nOrthogonal +
  4*(nOrthogonal + 2*nDiagonal) - nDiagonal (lea/shl/sub 0x51D757-0x51D763),
  `jge` skip when >= minimumCost (0x51D765).
- return 5 * minimumCost (lea eax,[esi+esi*4] 0x51D788).

Pure function: reads only the goal array (a block we seed at a shared
address both sides) and returns; no stubs, no imports, no statics
written. Ours symbol resolved by map (?EstimateCost@CPathSearch@@QAEHHPAHF@Z).

Sets: no goals (jle straight to the 5* wrap), all-goals-minus-one skip,
pure orthogonal, pure diagonal, mixed multi-goal minimum selection with
a mid-array -1, and cheapest-first (two `jge` skip arms).
"""
import struct


CASE = {
    'name': 'CPathSearch::EstimateCost',
    'short': 'PathSearch::EstimateCost',
    'exe': 0x51D6C0,
    'ours': ('map', '?EstimateCost@CPathSearch@@QAEHHPAHF@Z'),
    'convention': 'thiscall',
    'this_class': 'CPathSearch',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

# goal arrays per set (startPosition 0 -> x=0, y=GRID_ACTUALY-1)
GOALS = {
    's2-all-goals-minus-one': ([-1, -1, -1, -1], 0),
    's3-single-cardinal': ([1], 0),        # diff 1/0 -> cost 5 -> ret 25
    's4-single-diagonal': ([321], 0),      # diff 1/1 -> cost 7 -> ret 35
    's5-mixed-min-selection': ([-1, 640, 3, 100000], 0),
    # min 12 -> ret 60 (with the -1 skipped mid-array)
    's6-cheapest-first-jge-skips': ([1, 640, 3], 0),
    # min 5 set first, later arms jge-skip -> ret 25
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    goals, startpos = GOALS[inp['set']]
    n = len(goals) if inp.get('ngoals') is None else inp['ngoals']
    arrblk = blk_alloc(4 * len(goals))
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('startPosition', blk_alloc(4), 4, 'val'),
                 ('goalPositions', blk_alloc(4), 4, 'val'),
                 ('nGoalPosition', blk_alloc(4), 4, 'val')])
    m.set_arg('startPosition', 0, struct.pack('<i', startpos))
    m.set_arg('goalPositions', 0, struct.pack('<I', arrblk))
    for i, g in enumerate(goals):
        m.uc.mem_write(arrblk + 4 * i, struct.pack('<i', g))
    m.set_arg('nGoalPosition', 0, struct.pack('<i', n))
    return m


SETS = {
    # nGoalPosition = 0: loop jle straight to 5*0x19999999 (wraparound)
    's1-no-goals': dict(ngoals=0, set='s3-single-cardinal'),
    # every goal -1: loop runs, all arms skip -> same wraparound value
    's2-all-goals-minus-one': dict(set='s2-all-goals-minus-one'),
    # one goal, same row: pure orthogonal -> 5*5
    's3-single-cardinal': dict(set='s3-single-cardinal'),
    # one goal, diagonal step -> 5*7
    's4-single-diagonal': dict(set='s4-single-diagonal'),
    # four goals, -1 mid-array, minimum picked across all arms -> 5*12
    's5-mixed-min-selection': dict(set='s5-mixed-min-selection'),
    # cheapest first: both later candidates hit the jge skip
    's6-cheapest-first-jge-skips': dict(set='s6-cheapest-first-jge-skips'),
}
