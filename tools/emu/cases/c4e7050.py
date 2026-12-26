"""0x4E7050 ClearValue8Array, in a made-up world (tools/emu/world.py).

0 sets, found by the search in that module; they reach 0 of the 3
basic blocks of the original.
"""
import world

CASE = world.case(0x4E7050, 19, None, 'ClearValue8Array', clean=True)

SETS = {
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
