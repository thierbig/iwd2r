"""0x56DF00 CGameObject84F14C::CGameObject84F14C, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 33 of the 40
basic blocks of the original.
"""
import world

CASE = world.case(0x56DF00, 742, 'CGameObject84F14C', 'CGameObject84F14C::CGameObject84F14C', ours=('map', '??0CGameObject84F14C@@QAE@ABVCProjectileAreaExplosion2@@PAVCGameArea@@ABVCPoint@@H2GEE@Z'))

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 23},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
