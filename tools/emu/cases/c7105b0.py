"""0x7105B0 CGameObject85BFE8::CGameObject85BFE8, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 132 of the 262
basic blocks of the original.
"""
import world

CASE = world.case(0x7105B0, 5820, 'CGameObject85BFE8', 'CGameObject85BFE8::CGameObject85BFE8')

SETS = {
    'draw-0': {'seed': 295},
    'draw-1': {'seed': 32},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 32, 'set': {'new#0.0x2': 2}},
    'draw-5': {'seed': 32, 'set': {'arg1.0x6': 13937, 'new#1.0x8': 254}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
