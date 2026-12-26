"""0x4B4BB0 CGameEffectSkillUnsummon::DisplayString, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 3
basic blocks of the original.
"""
import world

CASE = world.case(0x4B4BB0, 19, 'CGameEffectSkillUnsummon', 'CGameEffectSkillUnsummon::DisplayString', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
