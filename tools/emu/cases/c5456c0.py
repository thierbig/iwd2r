"""0x5456C0 CRuleTables::GetIntModMaxAllowedSpellLevel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
"""
import world

CASE = world.case(0x5456C0, 84, 'CRuleTables', 'CRuleTables::GetIntModMaxAllowedSpellLevel')

SETS = {
    'draw-0': {'seed': 20},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
