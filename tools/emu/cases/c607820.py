"""0x607820 CScreenCreateChar::GetRangerHatedRaceStrref, in a made-up world (tools/emu/world.py).

19 sets reaching 19 of the 20 basic blocks of the original.
oob pins arg0=100 (below the 0x71..0xBF table range, and eax,0xff keeps
it there) so the `ja 0x6078c4` default arm runs and the UtilAssert 780c00
(__LINE__ 1183) fires both sides -- EQUAL(assert).
0x6078DA is the dead `add esp,0x10` behind the noreturn UtilAssert 780c00.
"""
import world

CASE = world.case(0x607820, 195, 'CScreenCreateChar', 'CScreenCreateChar::GetRangerHatedRaceStrref')

SETS = {
    'oob': {'seed': 0, 'set': {'arg0': 100}},
    'draw-0': {'seed': 0, 'set': {'arg0': 161}},
    'draw-1': {'seed': 1, 'set': {'arg0': 182}},
    'draw-2': {'seed': 2, 'set': {'arg0': 113}},
    'draw-3': {'seed': 3, 'set': {'arg0': 165}},
    'draw-4': {'seed': 4, 'set': {'arg0': 160}},
    'draw-5': {'seed': 5, 'set': {'arg0': 167}},
    'draw-6': {'seed': 6, 'set': {'arg0': 174}},
    'draw-7': {'seed': 8, 'set': {'arg0': 191}},
    'draw-8': {'seed': 11, 'set': {'arg0': 166}},
    'draw-9': {'seed': 13, 'set': {'arg0': 181}},
    'draw-10': {'seed': 15, 'set': {'arg0': 180}},
    'draw-11': {'seed': 19, 'set': {'arg0': 153}},
    'draw-12': {'seed': 27, 'set': {'arg0': 118}},
    'draw-13': {'seed': 29, 'set': {'arg0': 168}},
    'draw-14': {'seed': 0, 'set': {'arg0': 157}},
    'draw-15': {'seed': 1, 'set': {'arg0': 155}},
    'draw-16': {'seed': 7, 'set': {'arg0': 160}},
    'draw-17': {'seed': 9, 'set': {'arg0': 182}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
