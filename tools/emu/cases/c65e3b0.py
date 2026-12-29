"""0x65E3B0 CUIControlButtonSaveDelete::~CUIControlButtonSaveDelete, in a made-up world (tools/emu/world.py).

4 sets; they reach all 8 basic blocks of the original.
The 3 search seeds leave m_pText non-NULL, so the exe's inlined base-dtor
`delete[] m_pText` (the free arm 0x65e3e5..0x65e403) runs and 0x65E404 --
the je 0x65e3e3 target -- is entered only by fallthrough, which never
fires the block hook.  The null set pins this.m_pText to 0: the je is
TAKEN and 0x65E404 counts as a TB start, while the free arm it skips
stays covered by the seeds (delete[] NULL is a no-op on ours too --
~CUIControlButton 0x4d4b80 holds ours' out-of-line delete[]).
"""
import world

CASE = world.case(0x65E3B0, 151, 'CUIControlButtonSaveDelete', 'CUIControlButtonSaveDelete::~CUIControlButtonSaveDelete')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'mptext-null': {'seed': 7, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
