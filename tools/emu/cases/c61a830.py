"""0x61A830 CUIControlButtonCharGenSkillsPlusMinus::OnLButtonDown, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 23 of the 24
basic blocks of the original.
The one miss 0x61a8ad (add esp,0x10 / or ecx,-1) is the dead tail behind
the noreturn UtilAssert 0x780c00 of the switch default arm -- unreachable
in the exe itself. Assert arm driven (m_nID=36) as EQUAL(assert).
"""
import world

CASE = world.case(0x61A830, 260, 'CUIControlButtonCharGenSkillsPlusMinus', 'CUIControlButtonCharGenSkillsPlusMinus::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_nID': 15}},
    'draw-1': {'seed': 0, 'set': {'this.m_nID': 21}},
    'draw-2': {'seed': 1, 'set': {'this.m_nID': 29}},
    'draw-3': {'seed': 2, 'set': {'this.m_nID': 18}},
    'draw-4': {'seed': 4, 'set': {'this.m_nID': 31}},
    'draw-5': {'seed': 5, 'set': {'this.m_nID': 36}},
    'draw-6': {'seed': 6, 'set': {'this.m_nID': 33}},
    'draw-7': {'seed': 8, 'set': {'this.m_nID': 22}},
    'draw-8': {'seed': 9, 'set': {'this.m_nID': 17}},
    'draw-9': {'seed': 13, 'set': {'this.m_nID': 25}},
    'draw-10': {'seed': 18, 'set': {'this.m_nID': 26}},
    'draw-11': {'seed': 24, 'set': {'this.m_nID': 35}},
    'draw-12': {'seed': 20, 'set': {'this.m_nID': 33}},
    'draw-13': {'seed': 7, 'set': {'this.m_nID': 21}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
