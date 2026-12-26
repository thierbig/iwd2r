"""0x71A550 CGameSprite::sub_71A550, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 50 of the 53
basic blocks of the original.
"""
import world

CASE = world.case(0x71A550, 1579, 'CGameSprite', 'CGameSprite::sub_71A550', real=('CInfGame::SetLastTarget',), clean=True)

SETS = {
    'draw-0': {'seed': 28},
    'draw-1': {'seed': 7, 'set': {'this.m_currentUseButton.m_abilityId.m_itemType': 4}},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
