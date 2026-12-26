"""0x4C0FA0 CGameEffectList::HandleList, in a made-up world (tools/emu/world.py).

0 sets, found by the search in that module; they reach 0 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x4C0FA0, 167, 'CGameEffectList', 'CGameEffectList::HandleList', clean=True)

SETS = {
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
