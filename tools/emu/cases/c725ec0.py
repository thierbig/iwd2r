"""0x725EC0 CGameSpriteGroupedSpellList::GetNumSpells, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 10
basic blocks of the original.
"""
import world

CASE = world.case(0x725EC0, 52, 'CGameSpriteGroupedSpellList', 'CGameSpriteGroupedSpellList::GetNumSpells', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nHighestLevel': 9}},
    'draw-1': {'seed': 13, 'set': {'this.m_nHighestLevel': 0}},
    'draw-2': {'seed': 1, 'set': {'this.m_nHighestLevel': 8}},
    'draw-3': {'seed': 2, 'set': {'this.m_nHighestLevel': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
