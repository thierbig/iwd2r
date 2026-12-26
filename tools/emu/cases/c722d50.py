"""0x722D50 CGameSprite::ApplyClassAbilities, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 62 of the 103
basic blocks of the original.
"""
import world

CASE = world.case(0x722D50, 1526, 'CGameSprite', 'CGameSprite::ApplyClassAbilities', clean=True)

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 441},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 1, 'set': {'GetClassAbilityTable#0.ret': 0}},
    'draw-5': {'seed': 18},
    'draw-6': {'seed': 20},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
