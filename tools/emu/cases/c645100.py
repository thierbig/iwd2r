"""0x645100 CUIControlButtonMapAreaMap::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 21 of the 26
basic blocks of the original.
No set reaches 0x645230, 0x645250, 0x645255, 0x645280, 0x645286
(CGameObjectArray::ReleaseShare).

Without the fix (commit ab9ad646a) the set draw-1 differs.
"""
import world

CASE = world.case(0x645100, 475, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 17},
    'draw-2': {'seed': 8, 'set': {'GetShare#0.ret': 254, 'chitin.m_pObjectGame.m_nCharacters': 1}},
    'draw-3': {'seed': 8, 'set': {'GetShare#0.ret': 5, 'SetRenderCharacter#0.ret': 1}},
    'draw-4': {'seed': 8, 'set': {
        'GetShare#0.out2.m_pArea': None,
        'this.m_pArea': None,
        'SetRenderCharacter#0.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
