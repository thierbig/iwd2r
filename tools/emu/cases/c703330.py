"""0x703330 CGameSprite::GetSound, in a made-up world (tools/emu/world.py).

22 sets, found by the search in that module; they reach 57 of the 86
basic blocks of the original.
"""
import world

CASE = world.case(0x703330, 902, 'CGameSprite', 'CGameSprite::GetSound', clean=True)

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 26},
    'draw-5': {'seed': 33},
    'draw-6': {'seed': 0, 'set': {'arg0': 8}},
    'draw-7': {'seed': 1, 'set': {'GetNumSounds#0.ret': 1}},
    'draw-8': {'seed': 15, 'set': {'GetNumSounds#0.ret': 1}},
    'draw-9': {'seed': 0, 'set': {'arg0': 15}},
    'draw-10': {'seed': 1},
    'draw-11': {'seed': 2},
    'draw-12': {'seed': 15},
    'draw-13': {'seed': 29},
    'draw-14': {'seed': 38},
    'draw-15': {'seed': 1, 'set': {'arg0': 2}},
    'draw-16': {'seed': 29, 'set': {'arg0': 3}},
    'draw-17': {'seed': 1, 'set': {'arg0': 9}},
    'draw-18': {'seed': 6, 'set': {'GetNumSounds#0.ret': 0}},
    'draw-19': {'seed': 26, 'set': {'GetNumSounds#0.ret': 0}},
    'draw-20': {'seed': 17},
    'draw-21': {'seed': 0, 'set': {'~CSound#0.ret': 0, 'rand#0.ret': 255, 'CSound#0.ret': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
