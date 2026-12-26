"""0x4E1A90 CUIControlTextDisplay::CUIControlTextDisplay, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 33 of the 40
basic blocks of the original.
No set reaches the assertion at 0x4E1B27. No set reaches 0x4E1BC2, 0x4E1C5E,
0x4E1CA9 (CVidFont::SetColor), 0x4E1CB3.

Left out: ours makes one more object, the lock of the display, so the objects
made later are numbered differently.
"""
import world

CASE = world.case(0x4E1A90, 699, 'CUIControlTextDisplay', 'CUIControlTextDisplay::CUIControlTextDisplay')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 922, 'set': {'SetNeedAsyncUpdate#0.ret': 21, 'arg1.0x12': 2, 'arg2': 0}},
    'draw-3': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
