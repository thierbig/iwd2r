"""0x765830 CGameSprite_DisplaySaveString765830, in a made-up world (tools/emu/world.py).

0 sets, found by the search in that module; they reach 0 of the 47
basic blocks of the original.
"""
import world

CASE = world.case(0x765830, 921, None, 'CGameSprite_DisplaySaveString765830', clean=True)

SETS = {
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
