"""0x615680 CUIControlButtonCharGenImport::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets reach all 13 basic blocks of the original: the 3 search sets
(draw-0/1/2) drive the SUCCESS arm; 'retry' (added by hand) pins the
GetDeny stub's returns - first call DENIED (5), second SUCCESS (0) - so
the retry je 0x615704 (rc == DENIED; its SHARED twin 0x61570c) fires once
and the loop head 0x6156D7, which the first pass enters by fallthrough
from the inlined GetSpriteId read 0x6156d1, counts as a block.
Not tested here: the SEH frame, and everything behind the GetDeny /
SummonPopup / CSingleLock stubs (the exe builds CSingleLock out of line,
ours in compat/mfc_sync.h - waived in parity).
"""
import world

CASE = world.case(0x615680, 244, 'CUIControlButtonCharGenImport', 'CUIControlButtonCharGenImport::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'retry': {'seed': 1, 'set': {'GetDeny#0.ret': 5, 'GetDeny#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
