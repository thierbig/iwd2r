"""0x5D40B0 CScreenChapter::UpdateMainPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 15 of the 18
basic blocks of the original.
assert-nobutton3 fires the __LINE__ 1027 assert at 0x5D40EA (GetControl(3)
returns NULL); assert-nobutton0 fires the __LINE__ 1032 assert at 0x5D414A
(GetControl(0) returns NULL while GetControl(3) still yields a button).
0x5D40D3, 0x5D40FF, 0x5D415F are dead `add esp,0x10` tails behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5D40B0, 209, 'CScreenChapter', 'CScreenChapter::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0, 'set': {'this.m_pMainPanel': 0}},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
    'assert-nobutton3': {'seed': 0, 'set': {'this.m_pMainPanel.GetControl(0x3)': 0}},
    'assert-nobutton0': {'seed': 0, 'set': {
        'this.m_pMainPanel.GetControl(0x3)': '&b3:CUIControlButton',
        'this.m_pMainPanel.GetControl(0x0)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
