"""0x4D4B80 CUIControlButton::~CUIControlButton, in a made-up world (tools/emu/world.py).

4 sets; they reach all 8 basic blocks of the original.
The 3 search seeds leave m_pText non-NULL, so the je 0x4d4bb3 is not
taken and 0x4D4BD4 -- lea ecx,[esi+0x13e] + the inlined member teardown
(~CVidText 0x792d10 on 0x13e, 0x7ad0f0 on 0x52, base vptr 0x84c8a0,
~CString 0x7fcc1a on 0x4e) -- is entered only by fallthrough, which
never fires the block hook.  The null set pins this.m_pText to 0: the
je is TAKEN and 0x4D4BD4 counts as a TB start, while the delete[] arm
0x4d4bb5..0x4d4bd3 it skips stays covered by the seeds (delete[] NULL
is a no-op both sides).  Ours keeps the teardown out-of-line in the
base ~CUIControl; only the inlining differs, the statements match.
"""
import world

CASE = world.case(0x4D4B80, 151, 'CUIControlButton', 'CUIControlButton::~CUIControlButton')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'mptext-null': {'seed': 7, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
