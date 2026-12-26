"""0x724FD0 CGameSprite::sub_724FD0, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 18 of the 22
basic blocks of the original.
"""
import world

CASE = world.case(0x724FD0, 305, 'CGameSprite', 'CGameSprite::sub_724FD0')

SETS = {
    'draw-0': {'seed': 2, 'set': {'arg1.0x0': 2}},
    'draw-1': {'seed': 804, 'set': {'arg1.0x0': 2}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 0, 'set': {'Find#0.ret': 1}},
    'draw-5': {'seed': 339, 'set': {'Find#0.ret': 1, 'arg1.0x0': 1}},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
