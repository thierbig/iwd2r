"""0x6F2990 CGameSprite::DoesIntersect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x6F2990, 242, 'CGameSprite', 'CGameSprite::DoesIntersect')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 53, 'fix': {}},
    'draw-2': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-4': {'seed': 1, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
