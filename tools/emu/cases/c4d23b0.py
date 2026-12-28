"""0x4D23B0 CUIControlBase::CUIControlBase, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 12
basic blocks of the original.
'control-null' passes controlInfo = NULL so the assertion at
0x4D23EF (ChUI.cpp line 104) fires on both sides.  The last
unreached block is the dead add esp,0x10 tail 0x4D2401 behind the
noreturn UtilAssert 0x780C00, undrivable.
"""
import world

CASE = world.case(0x4D23B0, 304, 'CUIControlBase', 'CUIControlBase::CUIControlBase')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'control-null': {'seed': 8, 'set': {'arg1': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
