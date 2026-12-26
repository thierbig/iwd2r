"""0x728270 CGameSprite::PlaySound, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 26 of the 33
basic blocks of the original.
"""
import world

CASE = world.case(0x728270, 481, 'CGameSprite', 'CGameSprite::PlaySound', ours=('map', '?PlaySoundA@CGameSprite@@QAEXABVCResRef@@@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'GetResObject#0.ret': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
