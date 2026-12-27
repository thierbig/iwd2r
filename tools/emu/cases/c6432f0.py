"""0x6432F0 CUIControlButtonMapAreaMap::OnRButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 46 of the 51
basic blocks of the original.
enginemap-null (draw-0's field_71E:1 plus
`chitin.m_pObjectGame.m_bShowAreaNotes: 1` -- the exe byte at pGame+0x4A8F,
CInfGame.h:551 -- and `chitin.m_pEngineMap: 0`) fires the assertion at
0x643363 (push 0x9f1).
The rest: dead `add esp,0x10` tail 0x643378, the 0x6433E0 ternary arm,
and the visibility-grid entry == -1 arm 0x643514 with its virtual call
0x64352C / jmp 0x643533.
"""
import world

CASE = world.case(0x6432F0, 953, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::OnRButtonClick')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.field_71E': 1}},
    'draw-1': {'seed': 337},
    'draw-2': {'seed': 33},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
    'enginemap-null': {'seed': 3, 'set': {
        'this.field_71E': 1,
        'chitin.m_pObjectGame.m_bShowAreaNotes': 1,
        'chitin.m_pEngineMap': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
