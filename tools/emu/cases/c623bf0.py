"""0x623BF0 CScreenCreateChar::GetRaceFeatColumn, in a made-up world (tools/emu/world.py).

28 sets: the 18 found by the search in that module, plus 10 hand-steered
sets that run every race arm's out-of-range feat path (arg1 past 2) and
the arg0 0/8 tails. Those paths end in the assert call 0x780c00, which
the harness models as never returning, so the six post-assert cleanup
blocks (623c51/623ca1/623cf1/623d41/623d82/623db7) are dead by
construction; every reachable block is covered and both sides agree on
where the assert boundary sits (all 28 sets EQUAL).
"""
import world

CASE = world.case(0x623BF0, 464, 'CScreenCreateChar', 'CScreenCreateChar::GetRaceFeatColumn')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 2, 'set': {'arg0': 2}},
    'draw-3': {'seed': 2, 'set': {'arg0': 4}},
    'draw-4': {'seed': 2, 'set': {'arg0': 6}},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 2},
    'draw-8': {'seed': 6},
    'draw-9': {'seed': 8},
    'draw-10': {'seed': 1, 'set': {'arg0': 3}},
    'draw-11': {'seed': 3, 'set': {'arg1': 2, 'arg0': 2}},
    'draw-12': {'seed': 6, 'set': {'arg0': 1, 'arg1': 1}},
    'draw-13': {'seed': 1, 'set': {'arg0': 2, 'arg1': 1}},
    'draw-14': {'seed': 2, 'set': {'arg0': 6, 'arg1': 1}},
    'draw-15': {'seed': 6, 'set': {'arg0': 5}},
    'draw-16': {'seed': 10},
    'draw-17': {'seed': 13},
    # the six missed blocks are the assert tails (call 0x780c00 then
    # add esp,0x10) of the race arms at 623c51/623ca1/623cf1/623d41/
    # 623d82 and of the arg0>7 tail at 623db7: each arm returns for
    # arg1 0..2 and asserts otherwise, so steer arg1 past 2.
    'feat-3-r1': {'seed': 2, 'set': {'arg0': 1, 'arg1': 3}},
    'feat-3-r2': {'seed': 2, 'set': {'arg0': 2, 'arg1': 3}},
    'feat-3-r3': {'seed': 2, 'set': {'arg0': 3, 'arg1': 3}},
    'feat-3-r4': {'seed': 2, 'set': {'arg0': 4, 'arg1': 3}},
    'feat-3-r5': {'seed': 2, 'set': {'arg0': 5, 'arg1': 3}},
    'feat-3-r6': {'seed': 2, 'set': {'arg0': 6, 'arg1': 3}},
    'feat-3-r7': {'seed': 2, 'set': {'arg0': 7, 'arg1': 3}},
    'race-big': {'seed': 2, 'set': {'arg0': 8, 'arg1': 3}},
    'race-zero': {'seed': 2, 'set': {'arg0': 0, 'arg1': 3}},
    'feat-huge': {'seed': 2, 'set': {'arg0': 4, 'arg1': 255}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
