"""0x53CB60 CRuleTables::CRuleTables, in a made-up world (tools/emu/world.py).

0 sets, found by the search in that module; they reach 0 of the 580
basic blocks of the original.
"""
import world

CASE = world.case(0x53CB60, 14198, 'CRuleTables', 'CRuleTables::CRuleTables', clean=True)

SETS = {
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
