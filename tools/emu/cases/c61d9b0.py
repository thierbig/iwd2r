"""0x61D9B0 CUIControlButtonCharGenAppearanceCustom::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 16
basic blocks of the original. The do-while GetDeny loop head 0x61DA23
is entered by fallthrough on the first pass, so the counter misses it
until the retry je is real: 'loop' pins GetDeny#0.ret to SHARED (4)
and GetDeny#1.ret to SUCCESS (0), so both sides retry through
0x61DA23 before the SUCCESS arm (SummonPopup(18, pSprite) 0x6179D0,
ReleaseDeny) and the converging CSingleLock Unlocks 0x7E6CF7.
'null-engine' plants chitin.m_pEngineCreateChar = 0, so the
pCreateChar != NULL assertion at 0x61D9D9 fires on both sides - the
exe's UtilAssert id 0x35c5 (__LINE__ 13765), ours its own id; both
normalize to EQUAL(assert). No set reaches 0x61D9EE, the dead
add esp,0x10 behind the noreturn UtilAssert 0x780C00 (dead in the
exe too).
"""
import world

CASE = world.case(0x61D9B0, 272, 'CUIControlButtonCharGenAppearanceCustom', 'CUIControlButtonCharGenAppearanceCustom::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'loop': {'seed': 0, 'set': {
        'GetDeny#0.ret': 4,
        'GetDeny#1.ret': 0,
    }},
    'null-engine': {'seed': 0, 'set': {
        'chitin.m_pEngineCreateChar': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
