"""0x4A2E40 CGameEffect::PlaySound, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 31 of the 34
basic blocks of the original.
"""
import world

CASE = world.case(0x4A2E40, 483, 'CGameEffect', 'CGameEffect::PlaySound', ours=('map', '?PlaySoundA@CGameEffect@@QAEXABVCResRef@@PAVCGameSprite@@@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 858},
    'draw-2': {'seed': 16},
    'draw-3': {'seed': 0, 'set': {'Request#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
