"""0x56B340 IcewindCGameEffectRestoration::sub_56B340, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 26 of the 31
basic blocks of the original.  The five missed are all structural:
0x56b349 is the pEffect-NULL UtilAssert arm and 0x56b35e its dead
tail; 0x56b3aa is the dead tail after the noreturn assert at
0x56b394; 0x56b425 is the inner-switch default assert — unreachable
because the opcode whitelist at 0x56b361..0x56b380 admits only ids
6/10/15/19/44/49 and the jump table at 0x56b47c maps all six to real
arms, so the range check at 0x56b3c6 never falls through — and
0x56b43b is its dead tail.
"""
import world

CASE = world.case(0x56B340, 285, 'IcewindCGameEffectRestoration', 'IcewindCGameEffectRestoration::sub_56B340', clean=True)

SETS = {
    'draw-0': {'seed': 16, 'set': {'arg0.m_effectID': 6}},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 16},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 960},
    'draw-5': {'seed': 430},
    'draw-6': {'seed': 0, 'set': {'arg0.m_effectID': 10}},
    'draw-7': {'seed': 1},
    'draw-8': {'seed': 2},
    # m_dwFlags == 0 and a negative m_effectAmount return TRUE before the
    # opcode switch (5c.. of 0x56B340: case 0 at 0x56b3b3, 0x56b3ba).
    'restore-neg': {'seed': 0, 'set': {
        'arg0.m_effectID': 6,
        'arg0.m_dwFlags': 0,
        'arg0.m_effectAmount': -1,
    }},
    # Opcode 44 (0x2c) is the one whitelisted id whose arm (0x56b3d7,
    # reading the WORD stat at arg1+0x17cc) no draw ever picked; the
    # other five arms are covered by draw-0/draw-6's ids.
    'restore-44': {'seed': 0, 'set': {
        'arg0.m_effectID': 44,
        'arg0.m_dwFlags': 1,
        'arg0.m_effectAmount': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
