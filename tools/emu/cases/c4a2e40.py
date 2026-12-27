"""0x4A2E40 CGameEffect::PlaySound, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 33 of the 34
basic blocks of the original.
"""
import world

CASE = world.case(0x4A2E40, 483, 'CGameEffect', 'CGameEffect::PlaySound', ours=('map', '?PlaySoundA@CGameEffect@@QAEXABVCResRef@@PAVCGameSprite@@@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 858, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.0x12c': 'void*'}},
    'draw-2': {'seed': 0, 'set': {'GetResObject#0.ret': 0}, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.0x12c': 'void*'}},
    'draw-4': {'seed': 16, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.0x12c': 'void*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
