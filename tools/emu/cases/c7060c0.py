"""0x7060C0 CGameSprite::Unselect, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 20 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x7060C0, 350, 'CGameSprite', 'CGameSprite::Unselect')

SETS = {
    'draw-0': {'seed': 126, 'set': {'CGameSprite->GetObjectType#0.ret': 3435973681}, 'fix': {}},
    'draw-1': {'seed': 35, 'set': {'GetDeny#0.ret': 3435973637}, 'fix': {}},
    'draw-2': {'seed': 4, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-3': {'seed': 6, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
