"""0x5431E0 CRuleTables::GetMaxKnownSpells, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 72 of the 92
basic blocks of the original.
"""
import world

CASE = world.case(0x5431E0, 1330, 'CRuleTables', 'CRuleTables::GetMaxKnownSpells', clean=True)

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 17},
    'draw-2': {'seed': 15, 'set': {'arg1.m_nClassMask': 4294967294}},
    'draw-3': {'seed': 14, 'set': {'arg1.m_nClassMask': 4294967295, 'arg0.0x0': 11}},
    'draw-4': {'seed': 14, 'set': {'arg1.m_nClassMask': 4294967295}},
    'draw-5': {'seed': 0, 'set': {'arg0.0x0': 4, 'arg1.m_nClassMask': 4294967295}},
    'draw-6': {'seed': 0, 'set': {'arg0.0x0': 10, 'arg1.m_nClassMask': 4294967295}},
    'draw-7': {'seed': 0},
    'draw-8': {'seed': 8, 'set': {'arg4': 1}},
    'draw-9': {'seed': 8, 'set': {'arg5.0x0': 0, 'GetClassLevel#0.ret': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
