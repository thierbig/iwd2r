"""0x60E080 CScreenCreateChar::UpdateCustomPortraitsPanel, in a made-up world (tools/emu/world.py).

8 sets (5 search draws + 3 assert sets); they reach 38 of the 43
basic blocks of the original, all EQUAL (3 EQUAL(assert)).
engine-null (chitin.m_pObjectGame: 0) fires 0x60E0BF (assert 4067,
pGame NULL), ctl1-null (arg0.GetControl(0x1): 0) fires 0x60E0F9
(assert 4072), ctl0-null (arg0.GetControl(0x0): 0) fires 0x60E1C4
(assert 4085). The 5 misses are all add-esp,0x10 tails behind the
noreturn UtilAssert 0x780C00: 0x60E0D4/0x60E10E/0x60E1D9 behind the
three now-fired asserts, 0x60E150/0x60E21B behind asserts 4077/4090
(m_pPortraits->FindIndex NULL) that the draw sets already fire.
"""
import world

CASE = world.case(0x60E080, 581, 'CScreenCreateChar', 'CScreenCreateChar::UpdateCustomPortraitsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 16},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'ctl1-null': {'seed': 0, 'set': {'arg0.GetControl(0x1)': 0}},
    'ctl0-null': {'seed': 0, 'set': {'arg0.GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
