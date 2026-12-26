"""0x762890 CGameSprite::SetFeatValue, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 23 of the 113
basic blocks of the original.
"""
import world

CASE = world.case(0x762890, 1236, 'CGameSprite', 'CGameSprite::SetFeatValue', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 17},
    'draw-1': {'seed': 33},
    'draw-2': {'seed': 58},
    'draw-3': {'seed': 66},
    'draw-4': {'seed': 4, 'set': {'arg1': 0, 'arg0': 8}},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 4},
    'draw-7': {'seed': 49},
    'draw-8': {'seed': 66, 'set': {'arg1': 3}},
    'draw-9': {'seed': 58, 'set': {'arg1': 67}},
    'draw-10': {'seed': 1, 'set': {'arg0': 3, 'arg1': 76}},
    'draw-11': {'seed': 17, 'set': {'arg1': 31, 'arg0': 8}},
    'draw-12': {'seed': 1},
    'draw-13': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
