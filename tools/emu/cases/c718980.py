"""0x718980 CGameSprite::CheckLauncherType, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 32 of the 44
basic blocks of the original.
"""
import world

CASE = world.case(0x718980, 388, 'CGameSprite', 'CGameSprite::CheckLauncherType', clean=True)

SETS = {
    'draw-0': {'seed': 4, 'set': {'arg0.launcherType': 0, 'arg1': 0}},
    'draw-1': {'seed': 18, 'set': {'arg0.launcherType': 4, 'arg1': 0}},
    'draw-2': {'seed': 30, 'set': {'arg0.launcherType': 2, 'arg1': 0}},
    'draw-3': {'seed': 1, 'set': {'arg0.launcherType': 3, 'arg1': 0}},
    'draw-4': {'seed': 1, 'set': {'arg0.launcherType': 3, 'arg1': 0, 'arg0.0x10': 3}},
    'draw-5': {'seed': 8, 'set': {'arg0.launcherType': 2, 'arg1': 0}},
    'draw-6': {'seed': 9, 'set': {'arg0.launcherType': 3, 'arg1': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
