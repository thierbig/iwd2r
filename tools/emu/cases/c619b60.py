"""0x619B60 CUIControlButtonCharGenAbilitiesRecall::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 20
basic blocks of the original.
deny-retry makes the first GetDeny return SHARED (4) so the do-while
loops once through 0x619B79 before SUCCESS; memory-all-ff pins all six
m_nMemory bytes to 0xFF and m_nMemoryExtra to -1 so the guard's last
test takes the `jl 0x619C76` path that skips the recall; bstats-null
pins GetDeny's out sprite to 0xFFFFFA5C so &m_baseStats wraps to NULL
and the assert at __LINE__: 10980 (0x619C0A) fires. The last block is
the dead `add esp,0x10` behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x619B60, 322, 'CUIControlButtonCharGenAbilitiesRecall', 'CUIControlButtonCharGenAbilitiesRecall::OnLButtonClick', ret='BOOLEAN')

SETS = {
    'draw-0': {'seed': 25},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'deny-retry': {'seed': 0, 'set': {
        'GetDeny#0.ret': 4, 'GetDeny#1.ret': 0,
    }},
    'memory-all-ff': {'seed': 0, 'set': {
        'chitin.m_pEngineCreateChar.m_nMemorySTR': 0xFF,
        'chitin.m_pEngineCreateChar.m_nMemoryDEX': 0xFF,
        'chitin.m_pEngineCreateChar.m_nMemoryCON': 0xFF,
        'chitin.m_pEngineCreateChar.m_nMemoryINT': 0xFF,
        'chitin.m_pEngineCreateChar.m_nMemoryWIS': 0xFF,
        'chitin.m_pEngineCreateChar.m_nMemoryCHR': 0xFF,
        'chitin.m_pEngineCreateChar.m_nMemoryExtra': -1,
    }},
    'bstats-null': {'seed': 0, 'set': {
        'GetDeny#0.out2': 0xFFFFFA5C,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
