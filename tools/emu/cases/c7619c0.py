"""0x7619C0 CGameSprite::PlayBardSong, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x7619C0, 239, 'CGameSprite', 'CGameSprite::PlayBardSong')

SETS = {
    'draw-0': {'seed': 32, 'fix': {}},
    'draw-1': {'seed': 1, 'fix': {}},
    'draw-2': {'seed': 101, 'fix': {}},
    'draw-3': {'seed': 32, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-4': {'seed': 16, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
