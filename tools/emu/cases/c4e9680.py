"""0x4E9680 CItem::GetAbilityEffect, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 26 of the 28
basic blocks of the original.

Not reached: 0x4E96CB and 0x4E9768, the dead add esp behind the two
noreturn asserts (Demand failed, original line 1521; demands not above 0,
line 1478, inside the inlined GetAbility).
Not tested here: CResItem::Demand, GetAbilityEffectNo, GetAbilityEffect and
GetAbility, and CGameEffect::DecodeEffect are stubs; the second empty resref
and NULL res tests (0x4E9740, 0x4E9747) can never turn, nothing between
changes the two.
"""
import world

CASE = world.case(0x4E9680, 337, 'CItem', 'CItem::GetAbilityEffect')

SETS = {
    'draw-0': {'seed': 7, 'fix': {}},
    'draw-1': {'seed': 0, 'fix': {}},
    'draw-2': {'seed': 1, 'fix': {}},
    'draw-3': {'seed': 2, 'fix': {}},
    'draw-4': {'seed': 7, 'set': {'Demand#0.ret': 0}, 'fix': {}},
    'draw-5': {'seed': 7, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 2, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
