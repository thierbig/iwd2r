"""0x482040 CGameContainer::SpellHitEffect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.  new-fail pins new#0.ret to 0 so the
exe's failed-allocation arm runs (je 0x4820c5 -> 0x4820df): both sides
skip the CMessageFireProjectile ctor and hand AddMessage the NULL
message, which it tolerates (verified at 0x4820a3); not counted there
is the tail 0x4820e1, entered by fallthrough mid-TB, which the seed
draws cover.
"""
import world

CASE = world.case(0x482040, 247, 'CGameContainer', 'CGameContainer::SpellHitEffect', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 15, 'fix': {}},
    'new-fail': {'seed': 0, 'set': {'new#0.ret': 0}, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-4': {'seed': 15, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
