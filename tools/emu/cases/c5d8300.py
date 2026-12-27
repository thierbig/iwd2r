"""0x5D8300 CScreenCharacter::ResetCustomSoundsPanel, in a made-up world (tools/emu/world.py).

6 sets, 3 from the search in that module plus 3 deeper ones; they reach 20
of the 23 basic blocks of the original.
'pgame-null' pins chitin.m_pObjectGame to 0 (assert 0x5D833D, exe __LINE__
2137, ours CScreenCharacter.cpp 2112), 'panel-null' pins arg0 to 0
(0x5D836A, 2146/2118), 'text-null' pins arg0.GetControl(0x5) to 0
(0x5D8391, 2148/2124). Not reached: 0x5D8352, 0x5D837F, 0x5D83A6 are the
dead add-esp tails behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5D8300, 398, 'CScreenCharacter', 'CScreenCharacter::ResetCustomSoundsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'pgame-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'panel-null': {'seed': 0, 'set': {'arg0': 0}},
    'text-null': {'seed': 0, 'set': {'arg0.GetControl(0x5)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
