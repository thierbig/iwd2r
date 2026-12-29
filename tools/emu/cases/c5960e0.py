"""0x5960E0 CInfButtonArray::sub_5960E0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach all 10 basic
blocks of the original.  draw-3 pins GetShare#0.ret=4 (SHARED) and
GetShare#1.ret=0 (SUCCESS): the je loop-back at 0x59614b/0x596157 then
re-enters the retry head 0x596114, which a first-try SUCCESS never
touches (the loop is entered by fall-through only, which does not
count as a block).  Seed 2 matters: seed 0 draws an empty group, and
the count==0 je at 0x5960f8 exits before GetShare is ever called.
"""
import world

CASE = world.case(0x5960E0, 187, 'CInfButtonArray', 'CInfButtonArray::sub_5960E0')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 2, 'set': {'GetShare#0.ret': 4, 'GetShare#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
