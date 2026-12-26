"""0x4BC8C0 CGameEffectLearnSpell::ApplyEffect, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 63 of the 94
basic blocks of the original.
"""
import world

CASE = world.case(0x4BC8C0, 1256, 'CGameEffectLearnSpell', 'CGameEffectLearnSpell::ApplyEffect', real=('CInfGame::GetSpellcasterIndex',), clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 24},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 3, 'set': {'GetSpellLevel#1.ret': 9, 'new#0.0x4': 242}},
    'draw-7': {'seed': 3, 'set': {'GetSpellLevel#1.ret': 9, 'new#0.0x8': 63}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
