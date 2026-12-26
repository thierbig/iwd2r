"""0x5C9FD0 CSpellResRefList::Load, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 27 of the 36
basic blocks of the original.
"""
import world

CASE = world.case(0x5C9FD0, 394, 'CSpellResRefList', 'CSpellResRefList::Load', clean=True)

SETS = {
    'draw-0': {'seed': 7, 'set': {'arg1.0x0': 0}},
    'draw-1': {'seed': 0, 'set': {'arg1.0x0': 2}},
    'draw-2': {'seed': 2, 'set': {'arg1.0x0': 300}},
    'draw-3': {'seed': 4, 'set': {'arg1.0x0': 1}},
    'draw-4': {'seed': 1, 'set': {'arg1.0x0': 2, 'this.m_pList': 0}},
    'draw-5': {'seed': 1, 'set': {'arg1.0x0': 2}},
    'draw-6': {'seed': 13, 'set': {'arg1.0x0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
