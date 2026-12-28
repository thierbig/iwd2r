"""0x5E6840 CScreenCharacter::UpdateHelp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module plus 2 hand-written; they
reach 13 of the 15 basic blocks of the original.
'panel-null' (the pure GetPanel question `this+0x30.GetPanel(0xc)`
answered 0 - a ret script on the stub name does nothing, the answer is
drawn by question tag) drives the pPanel assert at 0x5E6894, 'text-null'
(the chained question GetControl(0x2) answered 0) the pText assert at
0x5E68C1, both EQUAL(assert); 0x5E68A9/0x5E68D6 are the add esp,0x10
tails behind each noreturn UtilAssert 0x780C00 and stay dead.
"""
import world

CASE = world.case(0x5E6840, 263, 'CScreenCharacter', 'CScreenCharacter::UpdateHelp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # GetPanel(0xc) NULL -> pPanel assert 0x5E6894 (line 9357), EQUAL(assert).
    'panel-null': {'seed': 0, 'set': {
        'arg0': 0xc,
        'this+0x30.GetPanel(0xc)': 0,
    }},
    # Panel valid, GetControl(0x2) NULL -> pText assert 0x5E68C1 (line 9359).
    'text-null': {'seed': 0, 'set': {
        'arg0': 0xc,
        'arg1': 0x2,
        'arg2': 0x1004,
        'this+0x30.GetPanel(0xc).GetControl(0x2)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
