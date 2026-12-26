"""0x481A10 CGameContainer::FillPoly, in a made-up world (tools/emu/world.py).

0 sets, found by the search in that module; they reach 0 of the 25
basic blocks of the original.
"""
import world

CASE = world.case(0x481A10, 568, 'CGameContainer', 'CGameContainer::FillPoly', clean=True)

SETS = {
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
