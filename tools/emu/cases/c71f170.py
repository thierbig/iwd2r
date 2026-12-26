"""0x71F170 CGameSprite::DisplayTextRef, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 33 of the 41
basic blocks of the original.
"""
import world

CASE = world.case(0x71F170, 771, 'CGameSprite', 'CGameSprite::DisplayTextRef')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 720},
    'draw-3': {'seed': 17},
    'draw-4': {'seed': 24},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
