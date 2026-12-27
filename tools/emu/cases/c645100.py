"""0x645100 CUIControlButtonMapAreaMap::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

6 sets; they reach 25 of the 26 basic blocks of the original.
area-equal drives the GetArea()==m_pArea match arm (0x645250..0x645286):
GetShare rc 0 and both area pointers pinned to the same value, so the
GetPos/GetVisualRange virtual calls run and this+0x76E/0x772 are stored.
Note draw-4's None pins mean "unset", not NULL, so they take the
nVisualRange=0 arm instead.
Missed: 0x645230 -- dead add esp,0x10 tail behind noreturn UtilAssert
0x780C00, unreachable.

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
    # rc SUCCESS and pSprite->GetArea() == m_pArea -> the match arm:
    # GetPos/GetVisualRange virtual calls, stores to this+0x76E/0x772
    'area-equal': {'seed': 8, 'set': {
        'GetShare#0.ret': 0,
        'GetShare#0.out2.m_pArea': 0x41234,
        'this.m_pArea': 0x41234,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
