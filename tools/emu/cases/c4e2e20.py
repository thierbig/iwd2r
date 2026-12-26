"""0x4E2E20 CUIControlTextDisplay::ParseAndInsertStringAfter, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 49 of the 55
basic blocks of the original.
No set reaches 0x4E2FBE, 0x4E2FEE, 0x4E300A, 0x4E30D0, 0x4E3114, 0x4E3119.
"""
import world

CASE = world.case(0x4E2E20, 922, 'CUIControlTextDisplay', 'CUIControlTextDisplay::ParseAndInsertStringAfter', wide=('arg7',))

SETS = {
    'draw-0': {'seed': 7, 'set': {'this.field_AB4': 0, 'GetStringLength#0.ret': 30, 'SplitString#0.ret': 2}},
    'draw-1': {'seed': 131, 'set': {'this.field_AB4': 0, 'GetStringLength#0.ret': 5, 'SplitString#0.ret': 0}},
    'draw-2': {'seed': 1, 'set': {'this.field_AB4': 5, 'GetStringLength#0.ret': 5, 'SplitString#0.ret': 0}},
    'draw-3': {'seed': 13, 'set': {'this.field_AB4': 0, 'GetStringLength#0.ret': 5, 'SplitString#0.ret': 0}},
    'draw-4': {'seed': 18, 'set': {'this.field_AB4': 5, 'GetStringLength#0.ret': 30, 'SplitString#0.ret': 2}},
    'draw-5': {'seed': 25, 'set': {'this.field_AB4': 5, 'GetStringLength#0.ret': 30, 'SplitString#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
