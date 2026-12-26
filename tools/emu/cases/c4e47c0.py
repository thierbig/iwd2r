"""0x4E47C0 CUIControlScrollBar::CUIControlScrollBar, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 40 of the 43
basic blocks of the original.
No set reaches 0x4E4885 (CVidCell::SequenceSet), 0x4E49CE, 0x4E4B1D.

Left out: the members of the two buttons it makes, which sit two bytes further
in ours (0x668 for 0x666).

Without the fix (0x4E4803, 0x4E4816) the sets draw-0, draw-1, draw-2, draw-3,
draw-4, draw-5 differ.
"""
import world

CASE = world.case(0x4E47C0, 1050, 'CUIControlScrollBar', 'CUIControlScrollBar::CUIControlScrollBar', real=('CUIControlBase::CUIControlBase', 'CUIControlBase::CUIControlBase'), skip=('new#0+0x0', 'new#0+0x666', 'new#0+0x668', 'new#0+0x66a', 'new#0+0x66c', 'new#0+0x10066b', 'new#1+0x0', 'new#1+0x666', 'new#1+0x668', 'new#1+0x66a', 'new#1+0x66c', 'new#1+0x10066b', 'new#0+0x0', 'new#0+0x666', 'new#0+0x668', 'new#0+0x66a', 'new#0+0x66c', 'new#0+0x10066b', 'new#1+0x0', 'new#1+0x666', 'new#1+0x668', 'new#1+0x66a', 'new#1+0x66c', 'new#1+0x10066b'))

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'this.m_cVidCell.pRes': '&vr:CResCell*',
        'arg0.m_pManager.m_bDoubleSize': 1,
    }},
    'draw-1': {'seed': 13, 'set': {
        'this.m_cVidCell.pRes': '&vr:CResCell*',
        'arg0.m_pManager.m_bDoubleSize': 0,
    }},
    'draw-2': {'seed': 17, 'set': {
        'this.m_cVidCell.pRes': '&vr:CResCell*',
        'arg0.m_pManager.m_bDoubleSize': 0,
    }},
    'draw-3': {'seed': 19, 'set': {
        'this.m_cVidCell.pRes': '&vr:CResCell*',
        'arg0.m_pManager.m_bDoubleSize': 0,
    }},
    'draw-4': {'seed': 19, 'set': {
        'this.m_cVidCell.pRes': '&vr:CResCell*',
        'arg0.m_pManager.m_bDoubleSize': 0,
        'arg1.0x8': 1,
    }},
    'draw-5': {'seed': 19, 'set': {
        'this.m_cVidCell.pRes': '&vr:CResCell*',
        'arg0.m_pManager.m_bDoubleSize': 0,
        'arg1.0x22': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
