"""0x546830 CRuleTables::IsHatedRace, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
"""
import world

CASE = world.case(0x546830, 37, 'CRuleTables', 'CRuleTables::IsHatedRace', ours=('map', '?IsHatedRace@CRuleTables@@QBEEAAEABVCCreatureFileHeader@@@Z'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
