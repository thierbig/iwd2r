"""0x61F220 CUIControlButtonCharGenAbilitiesHotArea::OnHotAreaClick, in a made-up world (tools/emu/world.py).

10 sets; they reach 20 of the 22 basic blocks of the original.
'null-engine' plants chitin.m_pEngineCreateChar = 0 so the
pCreateChar != NULL assert at 0x61f24c fires on both sides (orig
UtilAssert id 0x3a14 = __LINE__ 14868; ours its own id; both lanes
end ('assert',) and compare EQUAL(assert)).  No set reaches
0x61f261 / 0x61f34a, the dead `add esp,0x10` tails behind the two
noreturn UtilAssert 0x780c00 calls (pCreateChar assert and the
m_nID-30 switch default, which pushes 0x3a3c = __LINE__ 14908).
"""
import world

CASE = world.case(0x61F220, 494, 'CUIControlButtonCharGenAbilitiesHotArea', 'CUIControlButtonCharGenAbilitiesHotArea::OnHotAreaClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 33, 'this.m_pPanel.m_nID': 30}},
    'draw-1': {'seed': 1, 'set': {'this.m_nID': 32, 'this.m_pPanel.m_nID': 33}},
    'draw-2': {'seed': 2, 'set': {'this.m_nID': 35, 'this.m_pPanel.m_nID': 35}},
    'draw-3': {'seed': 3, 'set': {'this.m_nID': 31, 'this.m_pPanel.m_nID': 34}},
    'draw-4': {'seed': 8, 'set': {'this.m_nID': 34, 'this.m_pPanel.m_nID': 32}},
    'draw-5': {'seed': 10, 'set': {'this.m_nID': 36, 'this.m_pPanel.m_nID': 36}},
    'draw-6': {'seed': 21, 'set': {'this.m_nID': 30, 'this.m_pPanel.m_nID': 33}},
    'draw-7': {'seed': 4, 'set': {'this.m_nID': 32, 'this.m_pPanel.m_nID': 34}},
    'draw-8': {'seed': 5, 'set': {'this.m_nID': 33, 'this.m_pPanel.m_nID': 31}},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
