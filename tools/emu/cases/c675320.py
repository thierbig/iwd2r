"""0x675320 CItem::operator==, in a made-up world (tools/emu/world.py).

4 sets; the first three were found by the search in that module, the last
is written by hand. They reach all 9 basic blocks of the original: the
seven compares (use counts, wear, flags, then the two dwords of the
resource name) and both exits. 'draw-3' is two items alike in every
compared member, so the answer is 1 (true exit is 0x675364); the search's seeds always part before the flags.
"""
import world

CASE = world.case(0x675320, 81, 'CItem', 'CItem::operator==', ours=('map', '??8CItem@@QAE_NABV0@@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 65},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    # Alike in all seven compared members: every jne is passed, the answer is 1 (0x675364).
    'draw-3': {'seed': 65, 'set': {
        'this.m_useCount1': 1,
        'this.m_useCount2': 2,
        'this.m_useCount3': 3,
        'this.m_wear': 4,
        'this.m_flags': 5,
        'this.cResRef': b'POTN52',
        'arg0.m_useCount1': 1,
        'arg0.m_useCount2': 2,
        'arg0.m_useCount3': 3,
        'arg0.m_wear': 4,
        'arg0.m_flags': 5,
        'arg0.cResRef': b'POTN52',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
