"""0x4ADC90 CGameEffectDeath::DisplayString, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
"""
import world

CASE = world.case(0x4ADC90, 34, 'CGameEffectDeath', 'CGameEffectDeath::DisplayString', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
