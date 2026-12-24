"""0x4D4620 CUIManager::InvalidateCursorRect(const CRect& r) -- cursor-rect
double-buffer update (docs/survey rows: evidence kind new).

Exe listing (annotate 0x4D4620): copies field_8A (this+0x8A, CRect) into
field_7A (+0x7A) dword-by-dword, copies the caller's rect into field_8A,
then folds both into field_9A (+0x9A): left/top with signed min (jl),
right/bottom with signed max (jg) -- 0x4d4666/0x4d467e/0x4d4696/0x4d46b4.
Pure member arithmetic, no callees, so the case runs with ZERO stubs (the
Task-208 no-stub tripwire: any unexpected callee becomes a call DIFF).
field_mapped stays OFF: the exe offsets 0x7A/0x8A/0x9A are compared raw
against ours (CUIManager.h pins field_7A/8A/9A at those offsets, and
layout has two CCriticalSection members before them that the PDB records
twice).  Sets drive the signed-min arm, the signed-max arm, the equal
fold, and an all-negative pair (the exe compares SIGNED: -100 < -30).
"""

import struct

CASE = {
    'name': 'CUIManager::InvalidateCursorRect',
    'short': 'UIManager::InvalidateCursorRect',
    'exe': 0x4D4620,
    'ours': '?InvalidateCursorRect@CUIManager@@QAEXABVCRect@@@Z',
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': ('field_7A', 'field_8A', 'field_9A'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xCA)
    rect = blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xCA,
                [('rect', rect, 16, 'ref')])
    m.set_arg('rect', 0, struct.pack('<4i', *inp['rect']))
    m.uc.mem_write(this + 0x7A, struct.pack('<4i', *inp['old']))
    m.uc.mem_write(this + 0x8A, struct.pack('<4i', *inp['cur']))
    return m


SETS = {
    # min arms win on left/top (rect smaller), max arms win on right/bottom
    'set1-min-from-rect-max-from-old':
        dict(old=(10, 10, 50, 50), cur=(3, 3, 40, 44), rect=(0, 0, 40, 60)),
    # max arms win on right/bottom (rect larger)
    'set2-max-from-rect':
        dict(old=(0, 0, 10, 10), cur=(5, 5, 30, 30), rect=(5, 5, 80, 90)),
    # equal everywhere
    'set3-equal':
        dict(old=(7, 8, 9, 10), cur=(1, 2, 3, 4), rect=(1, 2, 3, 4)),
    # all-negative pair: signed compares, NOT unsigned
    'set4-negative':
        dict(old=(-100, -50, 0, 20), cur=(-20, -10, 5, 6),
             rect=(-30, -80, 10, -5)),
}
