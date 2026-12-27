"""0x67DD30 CScreenStore::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 26 of the 32
basic blocks of the original.
assert-8634 (chitin.m_pObjectGame = 0) fires the game-pointer assert
0x21BA at 0x67DD84.
Unreached: 0x67DD72/0x67DD9A/0x67DDE6/0x67DE08/0x67DE30/0x67DE55 are
dead add esp,0x10 tails behind the noreturn UtilAssert 0x780C00 (range
assert 0x21B8 and the per-m_nErrorState button-count asserts 0x21D0/
0x21DD/0x21EA/0x21F0, whose heads the draw sets already reach).
"""
import world

CASE = world.case(0x67DD30, 364, 'CScreenStore', 'CScreenStore::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 9, 'set': {'this.m_nErrorState': 2}},
    'draw-1': {'seed': 18},
    'draw-2': {'seed': 26},
    'draw-3': {'seed': 32},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 14, 'set': {'this.m_nErrorState': 2}},
    'draw-7': {'seed': 12, 'set': {'this.m_nErrorState': 0}},
    'draw-8': {'seed': 14, 'set': {'this.m_nNumErrorButtons': 9, 'arg0': 0}},
    'assert-8634': {'seed': 9, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
