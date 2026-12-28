"""0x67D9D0 CScreenStore::GetPanelButtonSequence, in a made-up world (tools/emu/world.py).

13 sets; they reach 19 of the 21 basic blocks of the original.
draw-11 pins arg0 = 4 so the signed range check (test edi,edi / jl
0x67d9e2, cmp edi,0x4 / jl 0x67d9fb) falls through to the assert at
0x67d9e2 (id 0x205b, line 8283); draw-12 pins this.m_adwButtonPanelId[1]
= 3, a value the switch does not handle, so both sides fall into the
default UTIL_ASSERT(FALSE) at 0x67da57 (id 0x2083, line 8323) - both
end EQUAL(assert) on both sides.
The only misses are 0x67d9f8 and 0x67da6d, the dead add esp,0x10 tails
behind the noreturn UtilAssert 0x780c00 - unreachable on both sides.
Ours src/CScreenStore.cpp:5434 is arm-for-arm identical: assert 8283,
CResRef::operator!=("") 0x78ab40 against the empty literal 0x8c5cf8,
switch over m_adwButtonPanelId[nButtonIndex] with the same six cases,
default assert 8323.
"""
import world

CASE = world.case(0x67D9D0, 188, 'CScreenStore', 'CScreenStore::GetPanelButtonSequence')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 10},
    'draw-6': {'seed': 12},
    'draw-7': {'seed': 13},
    'draw-8': {'seed': 10, 'set': {'this.m_adwButtonPanelId[1]': 5}},
    'draw-9': {'seed': 8},
    'draw-10': {'seed': 17},
    'draw-11': {'seed': 10, 'set': {'arg0': 4}},
    'draw-12': {'seed': 10, 'set': {'this.m_adwButtonPanelId[1]': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
