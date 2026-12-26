"""0x498E20 CGameEffectKnock::Copy, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x498E20, 166, 'CGameEffectKnock', 'CGameEffectKnock::Copy', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
