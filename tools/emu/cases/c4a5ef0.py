"""0x4A5EF0 CGameEffectSlipperyMind::OnRemove, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 29 of the 41
basic blocks of the original.
"""
import world

CASE = world.case(0x4A5EF0, 769, 'CGameEffectSlipperyMind', 'CGameEffectSlipperyMind::OnRemove', clean=True)

SETS = {
    'draw-0': {'seed': 898},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 5, 'set': {'arg0.m_liveTypeAI.m_nRace': 4294967294}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
