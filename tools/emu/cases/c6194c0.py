"""0x6194C0 CUIControlButtonCharGenAbilitiesPlusMinus::AdjustValue, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 27 of the 28
basic blocks of the original. The missed block 0x619627 is the dead
tail behind the default-arm UTIL_ASSERT(FALSE) at 0x619611 ( UtilAssert
0x780C00 is noreturn in the emu, so the reload at 0x619627 and the
add esp,0x10 cleanup after it are dead; the exe's compiler did not
know 780C00 never returns and laid them anyway - dead in the exe too).

The str/con/chr-arm sets pin this.m_nID to 16/20/27 (the receiver's
control id, [this+0xa]) to drive the three switch arms the search
never picked: each proves the arm's member identity on both sides
(STR +0x802, CON +0x806, CHR +0x807 in GetDeny#0.out2), and 27 is
odd so it also walks the decrement arm (stat--, points++, store) vs
the increment arm (stat++, points--). The default arm itself (the
ja 0x619611 to the assert, id 0x2a1a line 10778) is reached by the
seeded draw sets.
"""
import world

CASE = world.case(0x6194C0, 543, 'CUIControlButtonCharGenAbilitiesPlusMinus', 'CUIControlButtonCharGenAbilitiesPlusMinus::AdjustValue')

SETS = {
    'draw-0': {'seed': 868, 'set': {'chitin.m_pEngineCreateChar.m_nExtraAbilityPoints': 1}},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 868, 'set': {
        'chitin.m_pEngineCreateChar.m_nExtraAbilityPoints': 1,
        'GetDeny#0.out2.m_baseStats.m_WISBase': 2054,
    }},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 868, 'set': {'GetDeny#0.ret': 2052}},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 8},
    'str-arm': {'seed': 868, 'set': {
        'this.m_nID': 16,
        'chitin.m_pEngineCreateChar.m_nExtraAbilityPoints': 1,
        'chitin.m_pEngineCreateChar.m_nMaxSTR': 18,
        'GetDeny#0.out2.m_baseStats.m_STRBase': 10,
    }},
    'con-arm': {'seed': 868, 'set': {
        'this.m_nID': 20,
        'chitin.m_pEngineCreateChar.m_nExtraAbilityPoints': 1,
        'chitin.m_pEngineCreateChar.m_nMaxCON': 18,
        'GetDeny#0.out2.m_baseStats.m_CONBase': 10,
    }},
    'chr-arm-dec': {'seed': 868, 'set': {
        'this.m_nID': 27,
        'chitin.m_pEngineCreateChar.m_nMinCHR': 3,
        'GetDeny#0.out2.m_baseStats.m_CHRBase': 10,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
