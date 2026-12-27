"""0x4E2E20 CUIControlTextDisplay::ParseAndInsertStringAfter, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 49 of the 55
basic blocks of the original.
Unreached: 0x4E2FBE and 0x4E30D0 are operator-new failure arms (je
right after the 0x7FC95B/0x7FB3A6 allocs; harness allocations never
fail) -- structurally unreachable. 0x4E2FEE/0x4E300A/0x4E3114/
0x4E3119 all need a second loop iteration, i.e. a non-empty
sStrings[1] out-token: 0x4E300A is the field_AB4 offset-reset arm
(nNumLines >= field_AB4), 0x4E2FEE/0x4E3114+0x4E3119 are the
sStringCopy = sStrings[1] assignment with a non-empty source (0x4E3114
is the alloc-copy arm, 0x4E30FC the "" operator= arm, taken instead).
The SplitString stub writes no token content into the stack out-array
(arg 5, STACK* in the records), so the loop always exits after one
iteration.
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
