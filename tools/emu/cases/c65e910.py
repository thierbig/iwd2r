"""0x65E910 CUIControlButtonSaveScreenShot::~CUIControlButtonSaveScreenShot, in a made-up world (tools/emu/world.py).

4 sets; they reach all 8 basic blocks of the original.
The 3 search seeds leave m_pText non-NULL, so the exe's inlined base-dtor
`delete[] m_pText` (the free arm 0x65e945..0x65e963) runs and 0x65E964 --
the je 0x65e943 target -- is entered only by fallthrough, which never
fires the block hook.  The null set pins this.m_pText to 0: the je is
TAKEN and 0x65E964 counts as a TB start (lea ecx,[esi+0x13e] +
~CVidFont 0x792d10 on m_cVidFont 0x13e), while the free arm it skips
stays covered by the seeds (delete[] NULL is a no-op on ours too --
~CUIControlButton 0x4d4b80 holds ours' out-of-line delete[]).
"""
import world

CASE = world.case(0x65E910, 151, 'CUIControlButtonSaveScreenShot', 'CUIControlButtonSaveScreenShot::~CUIControlButtonSaveScreenShot')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'mptext-null': {'seed': 7, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
