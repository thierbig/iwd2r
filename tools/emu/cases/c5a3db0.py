"""0x5A3DB0 UpgradeCreatureFileV20ToV21, in a made-up world (tools/emu/world.py).

0 sets, found by the search in that module; they reach 0 of the 150
basic blocks of the original.
"""
import world

CASE = world.case(0x5A3DB0, 4478, None, 'UpgradeCreatureFileV20ToV21', clean=True)

SETS = {
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
