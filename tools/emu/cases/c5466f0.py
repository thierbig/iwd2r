"""0x5466F0 RuleTables_GetTrackingString5466F0, in a made-up world (tools/emu/world.py).

0 sets, found by the search in that module; they reach 0 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x5466F0, 231, None, 'RuleTables_GetTrackingString5466F0', clean=True)

SETS = {
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
