"""0x596040 CInfButtonArray::sub_596040, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 16
basic blocks of the original. 0x59604E arg0-NULL assert + dead tail 0x596064 (noreturn UtilAssert 0x780C00); 0x5960B9 fall-through TB-start never fires UC_HOOK_BLOCK (walk enters 0x5960B8 and falls into it)
"""
import world

CASE = world.case(0x596040, 160, 'CInfButtonArray', 'CInfButtonArray::sub_596040')

SETS = {
    'draw-0': {'seed': 6, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}, 'fix': {}},
    'draw-1': {'seed': 46, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}, 'fix': {}},
    'draw-2': {'seed': 0, 'set': {
        'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList',
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-3': {'seed': 1, 'set': {
        'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList',
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
