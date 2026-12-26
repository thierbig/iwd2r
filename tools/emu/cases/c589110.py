"""0x589110 CInfButtonArray::SetState, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 44 of the 168
basic blocks of the original.
No set reaches the assertions at 0x589ADC, 0x589D86. No set reaches 0x589189
(CResRef::operator=), 0x5891A0, 0x5891C2 (CResRef::operator=), 0x5891D9,
0x589237 (CResRef::CResRef), 0x5892AB (CResRef::operator=), 0x5892C2, 0x5892E4
(CResRef::operator=), 0x5892FB, 0x589359 (CResRef::CResRef), 0x58939C,
0x5893A1, 0x5893A6, 0x5893AC and 106 further blocks.

Left out: the state stack is a std::deque in the original and a CList in ours.
"""
import world

CASE = world.case(0x589110, 3701, 'CInfButtonArray', 'CInfButtonArray::SetState')

SETS = {
    'draw-0': {'seed': 3, 'set': {'chitin.field_4A2C[0]': 0, 'chitin.field_4A2C[1]': 0}},
    'draw-1': {'seed': 4, 'set': {'chitin.field_4A2C[0]': 0, 'chitin.field_4A2C[1]': 0}},
    'draw-2': {'seed': 3, 'set': {
        'chitin.field_4A2C[0]': 0,
        'chitin.field_4A2C[1]': 0,
        'Request#1.ret': 0,
        'ClearTooltip#0.ret': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
