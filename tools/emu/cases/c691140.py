"""0x691140 CScreenWorld::StartCommand, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 34 of the 35
basic blocks of the original.  popup-19 covers the >0x11 ==0x13 (19)
no-op arm (0x69118C, 0x691191); popup-17 proves the ==0x11 (17)
no-op arm - the head's `je 0x6911B1` sends 17 straight to the common
tail, so the silent no-op set is {-1, 0, 7, 17, 19, 21, 22} in both
exe copies of the switch (inlined here and out-of-line CancelPopup
0x691090), matching ours' `case 17: break;`.  The only unreached
block is the dead add esp,0x10 tail behind the noreturn UtilAssert
0x780C00.
"""
import world

CASE = world.case(0x691140, 305, 'CScreenWorld', 'CScreenWorld::StartCommand')

SETS = {
    'draw-0': {'seed': 5, 'set': {'this.field_EA4': 6}},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 1, 'set': {'this.field_EA4': 21}},
    'draw-5': {'seed': 5, 'set': {
        'this.field_EA4': 6,
        'SetActive#1.ret': 49,
        'CUIControlBase->SetActive#3.ret': 11,
    }},
    'draw-6': {'seed': 15, 'set': {'StopContainer#0.ret': 3}},
    'popup-19': {'seed': 5, 'set': {'this.field_EA4': 19}},
    'popup-17': {'seed': 5, 'set': {'this.field_EA4': 17}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
