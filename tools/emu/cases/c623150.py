"""0x623150 CUIControlButtonCharGenFeatsPlusMinus::OnLButtonDown, in a made-up world (tools/emu/world.py).

14 sets: 13 draws pin this.m_nID to one id per jump-table pair
(14/15..34/35 -> offset 0..10; the exe byte table at 0x623280 decoded from
the raw exe is [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10] with dword
targets 0x62316d..0x6231b0 -- ours' switch pairs exactly), plus
feats-default pins m_nID=13 so eax=13-14 underflows to 0xffffffff and the
cmp 0x15/ja default arm fires UTIL_ASSERT 0x6231b7 both sides
(EQUAL(assert), exe __LINE__ push 0x6231c3 0x4411 = 17425 -- our source
comment said 11586, the twin 0x61A830 SkillsPlusMinus' number, fixed).
They reach 23 of the 24 basic blocks; 0x6231cd is the dead add esp,0x10
behind the noreturn UtilAssert 0x780c00, structurally dark.
"""
import world

CASE = world.case(0x623150, 260, 'CUIControlButtonCharGenFeatsPlusMinus', 'CUIControlButtonCharGenFeatsPlusMinus::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_nID': 23}},
    'draw-1': {'seed': 0, 'set': {'this.m_nID': 19}},
    'draw-2': {'seed': 1, 'set': {'this.m_nID': 20}},
    'draw-3': {'seed': 2, 'set': {'this.m_nID': 24}},
    'draw-4': {'seed': 5, 'set': {'this.m_nID': 35}},
    'draw-5': {'seed': 6, 'set': {'this.m_nID': 33}},
    'draw-6': {'seed': 7, 'set': {'this.m_nID': 14}},
    'draw-7': {'seed': 9, 'set': {'this.m_nID': 17}},
    'draw-8': {'seed': 20, 'set': {'this.m_nID': 27}},
    'draw-9': {'seed': 31, 'set': {'this.m_nID': 31}},
    'draw-10': {'seed': 33, 'set': {'this.m_nID': 29}},
    'draw-11': {'seed': 13, 'set': {'this.m_nID': 16}},
    'draw-12': {'seed': 30, 'set': {'this.m_nID': 15}},
    'feats-default': {'seed': 0, 'set': {'this.m_nID': 13}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
