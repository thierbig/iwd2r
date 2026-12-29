"""0x4D9410 CUIControlEditMultiLine::CUIControlEditMultiLine, in a made-up world (tools/emu/world.py).

6 sets: the 4 search sets reach 24 of the 26 basic blocks; assert-null-panel
pins the receiver's panel argument to 0 so the `cmp [esp+0x2c],ebx / je` at
0x4D94AA takes the UtilAssert at 0x4D94BF (ours' UTIL_ASSERT(panel != NULL &&
controlInfo != NULL), ChUIControls.cpp line 2454 - both sides assert right
after the CUIControlBase ctor call); double-size pins the manager's
m_bDoubleSize (+0xAA, reached as this->m_pPanel->m_pManager) to 1 so the
`jne 0x4D94E4` arm runs and m_ptText gets controlInfo->x/y << 1 - proven by
--one: this+0x34c stores 2 where the x1 arm of the same seed stores nothing
(y = 1 would store 1).

Without the fix (commit 6d103ec55) the sets draw-0, draw-2, draw-3 differ.
"""
import world

CASE = world.case(0x4D9410, 683, 'CUIControlEditMultiLine', 'CUIControlEditMultiLine::CUIControlEditMultiLine')

SETS = {
    'draw-0': {'seed': 3, 'set': {'GetResObject#0.ret:type': 'CResCell*'}},
    'draw-1': {'seed': 0, 'set': {'GetResObject#0.ret:type': 'CResCell*'}},
    'draw-2': {'seed': 27, 'set': {'GetResObject#0.ret:type': 'CResCell*'}},
    'draw-3': {'seed': 28, 'set': {'GetResObject#0.ret:type': 'CResCell*'}},
    'assert-null-panel': {'seed': 0, 'set': {'arg0': 0, 'GetResObject#0.ret:type': 'CResCell*'}},
    'double-size': {'seed': 0, 'set': {'this.m_pPanel.m_pManager.m_bDoubleSize': 1,
                                       'GetResObject#0.ret:type': 'CResCell*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
