"""0x61C1E0 CUIControlButtonCharGenRaceSelection::CUIControlButtonCharGenRaceSelection, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 17 of the
18 basic blocks of the original.
The one miss 0x61C2A0 (`add esp,0x10` / `or eax,-1` behind the
noreturn UtilAssert 0x780c00 - the switch's default arm, line
12727) never executes: UtilAssert does not return, so the exe
itself cannot reach it.
"""
import world

CASE = world.case(0x61C1E0, 290, 'CUIControlButtonCharGenRaceSelection', 'CUIControlButtonCharGenRaceSelection::CUIControlButtonCharGenRaceSelection')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 12},
    'draw-4': {'seed': 23},
    'draw-5': {'seed': 25},
    'draw-6': {'seed': 506},
    'draw-7': {'seed': 11, 'set': {'this.m_nID': 4}},
    'draw-8': {'seed': 14},
    'draw-9': {'seed': 0, 'set': {'CSound#0.ret': 4294967295, 'this.m_nID': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
