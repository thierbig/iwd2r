"""0x5E9600 CScreenCharacter::OnCustomizeButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 27 of the 28
basic blocks of the original.
'game-null' plants chitin.m_pObjectGame = 0 and drives the pGame-null
assert at 0x5E9653 (both sides terminate in assert()); the last miss is
the dead `add esp,0x10` tail 0x5E9668 behind the noreturn UtilAssert.
"""
import world

CASE = world.case(0x5E9600, 499, 'CScreenCharacter', 'CScreenCharacter::OnCustomizeButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1, 'set': {'GetDeny#0.out2.m_special2Script': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
    'game-null': {'seed': 1, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
