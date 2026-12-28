"""0x619220 CUIControlButtonCharGenAbilitiesPlusMinus::OnLButtonDown, in a made-up world (tools/emu/world.py).

10 sets: the 9 draw sets found by the search (m_nID pins across the six
ability pairs plus m_nID 28 for the switch default) plus a null-engine set
that pins chitin.m_pEngineCreateChar to 0 so the pCreateChar != NULL
assertion at 0x61924c fires both sides (exe id 0x2963 line 10595, ours its
own id). Together they reach 27 of the 29 basic blocks of the original;
0x619261 and 0x61934a are the dead `add esp,0x10` tails behind the two
noreturn UtilAssert 0x780c00 calls (the pCreateChar assert and the m_nID
switch default at 0x619334, push 0x2991 line 10641).
"""
import world

CASE = world.case(0x619220, 624, 'CUIControlButtonCharGenAbilitiesPlusMinus', 'CUIControlButtonCharGenAbilitiesPlusMinus::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_nID': 18}},
    'draw-1': {'seed': 0, 'set': {'this.m_nID': 24}},
    'draw-2': {'seed': 1, 'set': {'this.m_nID': 23}},
    'draw-3': {'seed': 2, 'set': {'this.m_nID': 16}},
    'draw-4': {'seed': 10, 'set': {'this.m_nID': 21}},
    'draw-5': {'seed': 11, 'set': {'this.m_nID': 28}},
    'draw-6': {'seed': 17, 'set': {'this.m_nID': 27}},
    'draw-7': {'seed': 5, 'set': {'this.m_nID': 16}},
    'draw-8': {'seed': 13, 'set': {'this.m_nID': 22}},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
