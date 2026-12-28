"""0x673B60 CScreenStore::CheckEnablePanels, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 30 of the 40
basic blocks of the original. 0x673b8b 0x673bb5 0x673bdc 0x673c34 0x673c6d 0x673c8f are add-esp after the noreturn UtilAssert 0x780C00 (asserts 0x807/0x809/0x80b/0x834/0x7af/0x203b); 0x673c79 is the line-0x203b assert arm, dead by domination: the loop at 0x673c37 bounds edi to 0..3 (cmp at 0x673ccc/0x673cd1) so its edi<0||edi>=4 guard cannot fail. The three assert push blocks 0x673ba0/0x673bc7/0x673c58 stay on the missed list even when their asserts fire: they are entered by fallthrough from a not-taken jcc mid-TB, so the block counter (TB starts only) never credits them -- draw-7 provably fires assert 0x809 (EQUAL(assert) both sides); 0x673bc7/0x673c58 would need GetPanel to hand back one-of-two-panels / GetControl IDs outside 1..4, i.e. CPtrList node plumbing
"""
import world

CASE = world.case(0x673B60, 412, 'CScreenStore', 'CScreenStore::CheckEnablePanels')

SETS = {
    'draw-0': {'seed': 2, 'set': {'this.m_pMainPanel.m_nID': 5}, 'fix': {}},
    'draw-1': {'seed': 0, 'fix': {}},
    'draw-2': {'seed': 2, 'fix': {}},
    'draw-3': {'seed': 0, 'set': {'this.m_pMainPanel': 0}, 'fix': {}},
    'draw-4': {'seed': 2, 'set': {
        'this.m_pMainPanel.m_nID': 5,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-5': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # case 7 reuses the bEnable==0 arm: jump-table entry 6 (m_nID 7) points at
    # 0x673bf0 (push 0 SetEnabled on esi), not at the 0x673c13 TRUE arm
    'draw-6': {'seed': 0, 'set': {'this.m_pMainPanel.m_nID': 7}, 'fix': {}},
    # m_bInitialized=0 makes CUIManager::GetPanel 0x4D4000 return NULL for
    # panel 1 -> the line-2057 assert fires (0x673ba0 push block: EQUAL(assert)
    # both sides, but mid-TB fallthrough so the counter never credits it)
    'draw-7': {'seed': 0, 'set': {'this.m_cUIManager.m_bInitialized': 0}, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
