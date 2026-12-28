"""0x691090 CScreenWorld::CancelPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 15 of the 16
basic blocks of the original (0x6910BF/0x6910C6 are the field_EA4 == 6
CScreenWorld::StopCommand arm, reached by the draw seeds).
The only unreached block is 0x6910FE, the dead add esp,0x10 tail behind
the noreturn UtilAssert 0x780C00 at 0x6910F9 (assert 0x155d, line 5469).
The switch matches the copy inlined in StartCommand 0x691140: the no-op
set is {-1, 0, 7, 17, 19, 21, 22} (the head's je 0x691101 sends 17
straight to the common pop esi/ret tail, which does NOT reset
field_EA4); 6 -> StopCommand 0x6912A0, 8 -> StopContainer 0x690EB0,
both then field_EA4 = -1.
"""
import world

CASE = world.case(0x691090, 115, 'CScreenWorld', 'CScreenWorld::CancelPopup')

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 21},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 15, 'set': {'StopContainer#0.ret': 3}},
    'draw-5': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
