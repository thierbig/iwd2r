"""0x686DE0 CScreenWorld::EngineGameInit, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 65 of the 66
basic blocks of the original.
No set reaches 0x68729F.

Without the fix (0x687207, the byte at 0x1204 was not cleared) the sets draw-1,
draw-4 differ.
"""
import world

# skip: the first use of iwd2r::CurrentScreenLayout() fills our own layout table (not in the exe).
CASE = world.case(0x686DE0, 1253, 'CScreenWorld', 'CScreenWorld::EngineGameInit',
                  skip=('new#0+0x4', 'new#0+0x8', 'new#0+0xc'))

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.field_4A2C[0]': 1,
        'chitin.field_4A2C[1]': 0,
        'this.m_deathSoundList.n2.data.m_pTrigger': 0,
    }},
    'draw-1': {'seed': 3, 'set': {'chitin.field_4A2C[0]': 0, 'chitin.field_4A2C[1]': 0}},
    'draw-2': {'seed': 4, 'set': {'chitin.field_4A2C[0]': 0, 'chitin.field_4A2C[1]': 0}},
    'draw-3': {'seed': 0, 'set': {'chitin.field_4A2C[0]': 1, 'chitin.field_4A2C[1]': 0}},
    'draw-4': {'seed': 5, 'set': {'chitin.field_4A2C[0]': 1, 'chitin.field_4A2C[1]': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
