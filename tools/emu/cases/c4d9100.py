"""0x4D9100 CUIControlEdit::AdjustVisibleIndex, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 22 of the 30
basic blocks of the original.
No set reaches 0x4D919A, 0x4D91B0 (CVidFont::GetStringLength), 0x4D91C8,
0x4D921F, 0x4D9270, 0x4D928E (CVidFont::GetStringLength), 0x4D92A0, 0x4D92F3.
"""
import world

CASE = world.case(0x4D9100, 597, 'CUIControlEdit', 'CUIControlEdit::AdjustVisibleIndex')

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'GetStringLength#0.ret': 1,
        'GetStringLength#1.ret': 0,
        'GetStringLength#2.ret': 5,
        'GetStringLength#3.ret': 10,
        'GetStringLength#4.ret': 1,
        'GetStringLength#5.ret': 1,
        'GetStringLength#6.ret': 10,
        'GetStringLength#7.ret': 10,
        'GetStringLength#8.ret': 0,
        'GetStringLength#9.ret': 0,
        'GetStringLength#10.ret': 5,
        'GetStringLength#11.ret': 1,
        'GetStringLength#12.ret': 1,
        'GetStringLength#13.ret': 0,
        'this.m_sText': b'ABCDEFGHIJ',
        'this.m_nVisibleIndex': 1,
        'this.m_nCursorIndex': 10,
        'chitin.field_1A0': 1,
        'GetSize#0.out0.cx': 30,
    }},
    'draw-1': {'seed': 4, 'set': {
        'GetStringLength#0.ret': 1,
        'GetStringLength#1.ret': 1,
        'GetStringLength#2.ret': 5,
        'GetStringLength#3.ret': 10,
        'GetStringLength#4.ret': 1,
        'GetStringLength#5.ret': 1,
        'GetStringLength#6.ret': 10,
        'GetStringLength#7.ret': 10,
        'GetStringLength#8.ret': 0,
        'GetStringLength#9.ret': 0,
        'GetStringLength#10.ret': 5,
        'GetStringLength#11.ret': 1,
        'GetStringLength#12.ret': 1,
        'GetStringLength#13.ret': 0,
        'this.m_sText': b'ABCDEFGHIJ',
        'this.m_nVisibleIndex': 1,
        'this.m_nCursorIndex': 10,
        'chitin.field_1A0': 1,
        'GetSize#0.out0.cx': 30,
    }},
    'draw-2': {'seed': 4, 'set': {
        'GetStringLength#0.ret': 1,
        'GetStringLength#1.ret': 0,
        'GetStringLength#2.ret': 5,
        'GetStringLength#3.ret': 10,
        'GetStringLength#4.ret': 1,
        'GetStringLength#5.ret': 1,
        'GetStringLength#6.ret': 10,
        'GetStringLength#7.ret': 10,
        'GetStringLength#8.ret': 0,
        'GetStringLength#9.ret': 0,
        'GetStringLength#10.ret': 5,
        'GetStringLength#11.ret': 1,
        'GetStringLength#12.ret': 1,
        'GetStringLength#13.ret': 0,
        'this.m_sText': b'ABCDEFGHIJ',
        'this.m_nVisibleIndex': 1,
        'this.m_nCursorIndex': 10,
        'chitin.field_1A0': 0,
        'GetSize#0.out0.cx': 30,
        'GetStringLength#16.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
