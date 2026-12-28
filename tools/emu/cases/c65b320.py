"""0x65B320 CScreenSave::OnSaveButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 19
basic blocks of the original.
0x65B3C5: the GetPanel(0) == NULL assert, fired by 'assert-panel' (both sides record
the bare assert: exe UtilAssert arg 0x39f, ours 0x25d, emu drops args).
0x65B38C: dead — duplicate of the arg0 range check; the noreturn assert at 0x65B34A
already killed every out-of-range arg0 (VC6 re-emitted the check after the CString ctor).
0x65B360 / 0x65B3A2 / 0x65B3DA: dead add esp,0x10 tails behind the noreturn UtilAssert
0x780C00.
"""
import world

CASE = world.case(0x65B320, 261, 'CScreenSave', 'CScreenSave::OnSaveButtonClick')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 12},
    'assert-panel': {'seed': 3, 'set': {'this+0x30.GetPanel(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
