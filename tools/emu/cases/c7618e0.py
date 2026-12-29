"""0x7618E0 CGameSprite::DropItem, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x7618E0, 175, 'CGameSprite', 'CGameSprite::DropItem', ours=('map', '?DropItem@CGameSprite@@QAEFPAVCItem@@@Z'))

SETS = {
    'draw-0': {'seed': 7, 'fix': {}},
    'draw-1': {'seed': 2, 'fix': {}},
    'draw-2': {'seed': 3, 'fix': {}},
    'draw-3': {'seed': 7, 'set': {'arg0': 0}, 'fix': {}},
    'draw-4': {'seed': 7, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-5': {'seed': 8, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
