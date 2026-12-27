"""0x607380 CScreenCreateChar::OnKeyDown, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module plus a hand-steered
esc-second-key set; they reach 49 of the 54 basic blocks of the
original. esc-second-key pushes a second ESC keydown through the
popup-removal loop and reaches the loop head 0x6073A6. The rest are
ternary NULL arms (0x6073F6, 0x6074A9, 0x6074D8, 0x607522) and the
epilogue tail 0x60753F, which only a fall-through enters.
"""
import world

CASE = world.case(0x607380, 451, 'CScreenCreateChar', 'CScreenCreateChar::OnKeyDown')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 102,
        'OnKeyDown#0.ret': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 11,
        'chitin.field_1A0': 0,
        'chitin.cImm.field_128': 0,
    }},
    'esc-second-key': {'seed': 2, 'set': {
        'arg0': 2,
        'this.m_pVirtualKeysFlags[0]': 102,
        'this.m_pVirtualKeysFlags[1]': 27,
        'OnKeyDown#0.ret': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 11,
        'chitin.field_1A0': 0,
        'chitin.cImm.field_128': 0,
    }},
    'draw-1': {'seed': 10, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'OnKeyDown#0.ret': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 11,
        'chitin.field_1A0': 1,
        'chitin.cImm.field_128': 1,
    }},
    'draw-2': {'seed': 8, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 37,
        'OnKeyDown#0.ret': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 11,
        'chitin.field_1A0': 0,
        'chitin.cImm.field_128': 0,
    }},
    'draw-3': {'seed': 4, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'OnKeyDown#0.ret': 1,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 51,
        'chitin.field_1A0': 1,
        'chitin.cImm.field_128': 0,
    }},
    'draw-4': {'seed': 1, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 44,
        'OnKeyDown#0.ret': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'chitin.field_1A0': 1,
        'chitin.cImm.field_128': 0,
    }},
    'draw-5': {'seed': 7, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 9,
        'OnKeyDown#0.ret': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 11,
        'chitin.field_1A0': 0,
        'chitin.cImm.field_128': 1,
    }},
    'draw-6': {'seed': 16, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'OnKeyDown#0.ret': 1,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'chitin.field_1A0': 0,
        'chitin.cImm.field_128': 0,
    }},
    'draw-7': {'seed': 12, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 9,
        'OnKeyDown#0.ret': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'chitin.field_1A0': 0,
        'chitin.cImm.field_128': 0,
    }},
    'zero-keys': {'seed': 0, 'set': {
        'arg0': 0,
    }},
    'draw-8': {'seed': 20, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 9,
        'OnKeyDown#0.ret': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 51,
        'chitin.field_1A0': 1,
        'chitin.cImm.field_128': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
