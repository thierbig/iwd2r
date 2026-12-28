"""0x67DA90 CScreenStore::GetPanelButtonToolTip, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 20 of the 22
basic blocks of the original.  The case 5 arm ("Healing" 12138,
0x67DAED) runs whenever a draw seed plants
m_adwButtonPanelId[nButtonIndex] == 5 behind a non-empty m_cResStore.
Still unreached: 0x67DAB8 and 0x67DB39, the dead add esp,0x10 tails
behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x67DA90, 200, 'CScreenStore', 'CScreenStore::GetPanelButtonToolTip')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 1, 'set': {'arg0': 0}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 10},
    'draw-6': {'seed': 12},
    'draw-7': {'seed': 13},
    'draw-8': {'seed': 8},
    'draw-9': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
