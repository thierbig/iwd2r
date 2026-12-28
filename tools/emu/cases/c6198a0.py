"""0x6198A0 CUIControlButtonCharGenAbilitiesStore::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 11 of the 12
basic blocks of the original. The do-while GetDeny loop head 0x6198BA
is entered by fallthrough on the first pass, so the counter misses it
until a set makes the retry je real: 'loop' pins GetDeny#0.ret to
SHARED (4) and GetDeny#1.ret to SUCCESS (0), so the call runs twice
and both sides retry through 0x6198BA before the SUCCESS arm copies
the six m_nMemory* stat bytes and calls UpdatePopupPanel/ReleaseDeny.
'null-sprite' plants the out param value 0xFFFFFA5C (pSprite), so
pBStats = pSprite+0x5a4 wraps to 0 and the UTIL_ASSERT(pBStats != NULL)
at 0x61990E fires on both sides - the exe's UtilAssert id 0x2a91
(__LINE__ 10897), ours its own id; both normalize to EQUAL(assert).
No set reaches 0x619923, the dead add esp,0x10 behind the noreturn
UtilAssert 0x780C00 (the exe laid it anyway; dead in both).
"""
import world

CASE = world.case(0x6198A0, 301, 'CUIControlButtonCharGenAbilitiesStore', 'CUIControlButtonCharGenAbilitiesStore::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
    'loop': {'seed': 868, 'set': {
        'GetDeny#0.ret': 4,
        'GetDeny#1.ret': 0,
        'GetDeny#1.out2.m_baseStats.m_WISBase': 2054,
    }},
    'null-sprite': {'seed': 868, 'set': {
        'GetDeny#0.ret': 0,
        'GetDeny#0.out2': 0xFFFFFA5C,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
