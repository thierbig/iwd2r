"""0x681690 CUIControlButtonStoreStoreItem::OnRButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 16
basic blocks of the original.
assert-nostore fires the __LINE__ 11551 assert at 0x6816BB (m_pEngineStore
NULL, exe 0x2d1f / ours 0x1cad); assert-panel3 fires the __LINE__ 11570
UTIL_ASSERT(FALSE) at 0x68170A (m_pPanel->m_nID not 2, exe 0x2d32 / ours
0x1cc2). Missed: 0x6816D0 is a dead `add esp,0x10` tail behind the noreturn
UtilAssert 0x780C00; 0x681720 is dead behind that same noreturn call (the
compiler still emitted the join edge `mov eax,[esp+0x18]; add esp,0x10;
jmp 0x681736`); 0x681736 is a mid-TB fall-through target -- its
instructions DO execute (case 2 falls 0x681729 -> 0x681736) but the census
only counts UC block starts, so a fall-through never registers it.
"""
import world

CASE = world.case(0x681690, 258, 'CUIControlButtonStoreStoreItem', 'CUIControlButtonStoreStoreItem::OnRButtonClick')

SETS = {
    'draw-0': {'seed': 18, 'set': {'this.m_pPanel.m_nID': 2}},
    'draw-1': {'seed': 21, 'set': {'this.m_pPanel.m_nID': 2}},
    'draw-2': {'seed': 29, 'set': {'this.m_pPanel.m_nID': 2}},
    'assert-nostore': {'seed': 18, 'set': {'chitin.m_pEngineStore': 0}},
    'assert-panel3': {'seed': 18, 'set': {'this.m_pPanel.m_nID': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
