"""0x67D7B0 CScreenStore::StopStore, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 39 of the 44
basic blocks of the original.
No set reaches 0x67D86D, 0x67D8B4, 0x67D8E9 (CResRef::operator=), 0x67D93C,
0x67D943.
"""
import world

CASE = world.case(0x67D7B0, 534, 'CScreenStore', 'CScreenStore::StopStore')

SETS = {
    'draw-0': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.field_1B8': 0}},
    'draw-1': {'seed': 4, 'set': {'chitin.m_pEngineCharacter.field_1B8': 1}},
    'draw-2': {'seed': 4, 'set': {'chitin.m_pEngineCharacter.field_1B8': 1, 'this.m_pStore': 0}},
    'draw-3': {'seed': 12, 'set': {'chitin.m_pEngineCharacter.field_1B8': 0}},
    'draw-4': {'seed': 3, 'set': {'chitin.m_pEngineCharacter.field_1B8': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
