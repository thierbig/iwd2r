"""0x7619C0 CGameSprite::PlayBardSong, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x7619C0, 239, 'CGameSprite', 'CGameSprite::PlayBardSong')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 16},
    'draw-3': {'seed': 12, 'set': {
        'chitin.m_pObjectGame.m_group.m_memberList.count': 1,
        'SetModalState#0.ret': 7287,
        'CGameSprite->GetAIType#0.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
