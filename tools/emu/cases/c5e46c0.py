"""0x5E46C0 CScreenCharacter::OnInformationButtonClick, in a made-up world (tools/emu/world.py).

5 sets; they reach 17 of the 18 basic blocks of the original.
The last miss is the dead `add esp,0x10` tail 0x5E4701 behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5E46C0, 274, 'CScreenCharacter', 'CScreenCharacter::OnInformationButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    # pGame null -> assert 0x5E46EC (line 8345 = 0x2099), EQUAL(assert).
    'game-null': {'seed': 1, 'set': {
        'chitin.m_pObjectGame': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
