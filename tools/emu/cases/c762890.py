"""0x762890 CGameSprite::SetFeatValue, in a made-up world (tools/emu/world.py).

56 sets, found by the search in that module; they reach 86 of the 113
basic blocks of the original.
"""
import world

CASE = world.case(0x762890, 1236, 'CGameSprite', 'CGameSprite::SetFeatValue', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 17},
    'draw-1': {'seed': 33},
    'draw-2': {'seed': 58},
    'draw-3': {'seed': 66},
    'draw-4': {'seed': 24, 'set': {'arg0': 39}},
    'draw-5': {'seed': 24, 'set': {'arg0': 44}},
    'draw-6': {'seed': 24, 'set': {'arg0': 63}},
    'draw-7': {'seed': 24, 'set': {'arg0': 38}},
    'draw-8': {'seed': 24, 'set': {'arg0': 41}},
    'draw-9': {'seed': 14, 'set': {'arg0': 40}},
    'draw-10': {'seed': 4, 'set': {'arg1': 0, 'arg0': 8}},
    'draw-11': {'seed': 24, 'set': {'arg0': 60, 'arg1': 12}},
    'draw-12': {'seed': 17, 'set': {'arg0': 22, 'arg1': 10}},
    'draw-13': {'seed': 17, 'set': {'arg0': 55, 'arg1': 4097}},
    'draw-14': {'seed': 17, 'set': {'arg0': 43}},
    'draw-15': {'seed': 17, 'set': {'arg0': 53}},
    'draw-16': {'seed': 17, 'set': {'arg0': 21}},
    'draw-17': {'seed': 17, 'set': {'arg0': 20}},
    'draw-18': {'seed': 1, 'set': {'arg0': 18, 'arg1': 2}},
    'draw-19': {'seed': 1, 'set': {'arg0': 57, 'arg1': 8268}},
    'draw-20': {'seed': 1, 'set': {'arg0': 64, 'arg1': 78}},
    'draw-21': {'seed': 24, 'set': {'arg0': 42, 'arg1': 4}},
    'draw-22': {'seed': 1, 'set': {'arg0': 54, 'arg1': 16460}},
    'draw-23': {'seed': 1, 'set': {'arg0': 62, 'arg1': 14}},
    'draw-24': {'seed': 17, 'set': {'arg0': 69, 'arg1': 66}},
    'draw-25': {'seed': 17, 'set': {'arg0': 23, 'arg1': 7}},
    'draw-26': {'seed': 0},
    'draw-27': {'seed': 4},
    'draw-28': {'seed': 49},
    'draw-29': {'seed': 66, 'set': {'arg1': 3}},
    'draw-30': {'seed': 58, 'set': {'arg1': 67}},
    'draw-31': {'seed': 1, 'set': {'arg0': 3, 'arg1': 76}},
    'draw-32': {'seed': 17, 'set': {'arg1': 31, 'arg0': 8}},
    'draw-33': {'seed': 24, 'set': {'arg0': 39, 'arg1': 4}},
    'draw-34': {'seed': 24, 'set': {'arg0': 44, 'arg1': 4}},
    'draw-35': {'seed': 24, 'set': {'arg0': 38, 'arg1': 4}},
    'draw-36': {'seed': 24, 'set': {'arg0': 63, 'arg1': 3}},
    'draw-37': {'seed': 24, 'set': {'arg0': 41, 'arg1': 4}},
    'draw-38': {'seed': 14, 'set': {'arg0': 40, 'arg1': 4}},
    'draw-39': {'seed': 24, 'set': {'arg0': 60, 'arg1': 2}},
    'draw-40': {'seed': 17, 'set': {'arg0': 22}},
    'draw-41': {'seed': 17, 'set': {'arg0': 55}},
    'draw-42': {'seed': 17, 'set': {'arg0': 43, 'arg1': 4}},
    'draw-43': {'seed': 17, 'set': {'arg0': 53, 'arg1': 4}},
    'draw-44': {'seed': 17, 'set': {'arg0': 21, 'arg1': 4}},
    'draw-45': {'seed': 17, 'set': {'arg0': 20, 'arg1': 4}},
    'draw-46': {'seed': 1, 'set': {'arg0': 57, 'arg1': 3}},
    'draw-47': {'seed': 1, 'set': {'arg0': 18, 'arg1': 4}},
    'draw-48': {'seed': 1, 'set': {'arg0': 64, 'arg1': 2}},
    'draw-49': {'seed': 24, 'set': {'arg0': 42, 'arg1': 3}},
    'draw-50': {'seed': 1, 'set': {'arg0': 62, 'arg1': 2}},
    'draw-51': {'seed': 1, 'set': {'arg0': 54, 'arg1': 3}},
    'draw-52': {'seed': 17, 'set': {'arg0': 69}},
    'draw-53': {'seed': 17, 'set': {'arg0': 23}},
    'draw-54': {'seed': 1},
    'draw-55': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
