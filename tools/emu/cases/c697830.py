"""0x697830 CUIControlButtonWorldContainerClose::~CUIControlButtonWorldContainerClose, in a made-up world (tools/emu/world.py).

4 sets reach all 8 basic blocks of the original (union).
0x697884 (~CVidFont head, je 0x697863 target) needs m_pText == NULL so
the je is TAKEN; when m_pText != NULL it is entered by mid-TB
fallthrough out of the delete[] block and never counts.  The delete[]
body blocks 0x697865/0x69787a/0x697880 conversely need m_pText != NULL
and are covered by the seed sets.  The dtor is a byte-clone of
~CUIControlButton 0x4D4B80 (delete[] m_pText, ~CVidFont +0x13e,
~CVidCell +0x52, ~CString +0x4e, vptrs 0x84c984 -> 0x84c8a0); ours
reaches the same calls out of line via the base dtor.
"""
import world

CASE = world.case(0x697830, 151, 'CUIControlButtonWorldContainerClose', 'CUIControlButtonWorldContainerClose::~CUIControlButtonWorldContainerClose')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-text': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
