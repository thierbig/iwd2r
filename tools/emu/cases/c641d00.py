"""0x641D00 CScreenMap::ResetErrorPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; the official tally of the
case-corpus union is 30 of the 38 basic blocks of the original.
draw-5 pins arg0.m_nID=7: both sides take the default arm and fire the
line-1562 UTIL_ASSERT(FALSE) at 0x641d34.

Missed blocks, all unreachable:
- 0x641d4a/0x641dfd/0x641e5e/0x641e80: dead tails (add esp,0x10) after the
  noreturn UtilAssert 0x780c00 - never execute.
- 0x641de8/0x641e49: GetControl(3)/GetControl(nButton) NULL asserts - the
  stub panels answer any id, the NULL arms cannot be planted.
- 0x641e6a: the nButton<0/>=CSCREENMAP_ERROR_BUTTONS range assert - the
  switch caps m_nNumErrorButtons at 3, so nButton never leaves 0..2.
- 0x641ec7: the epilogue counts only via the m_nNumErrorButtons<=0 jump,
  impossible after the switch; the loop exit falls through mid-TB and
  never fires the block hook.

Without the fix (commit ab9ad646a) the sets draw-0, draw-1, draw-2, draw-3,
draw-4 differ.
"""
import world

CASE = world.case(0x641D00, 515, 'CScreenMap', 'CScreenMap::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_nID': 50}},
    'draw-1': {'seed': 1, 'set': {'arg0.m_nID': 3}},
    'draw-2': {'seed': 2, 'set': {'arg0.m_nID': 4}},
    'draw-3': {'seed': 7, 'set': {'arg0.m_nID': 50}},
    'draw-4': {'seed': 9, 'set': {'arg0.m_nID': 50}},
    'draw-5': {'seed': 0, 'set': {'arg0.m_nID': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
