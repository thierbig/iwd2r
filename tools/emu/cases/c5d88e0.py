"""0x5D88E0 CScreenCharacter::ResetBiographyPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module plus 2 hand-written; they
reach 15 of the 17 basic blocks of the original.
'panel-null' (the pure GetPanel question `this+0x30.GetPanel(0xc)`
answered 0 - a ret script on the stub name does nothing, the answer is
drawn by question tag) drives the pPanel assert at 0x5D8908, 'text-null'
(the chained question GetControl(0x0) answered 0) the pText assert at
0x5D892F, both EQUAL(assert); the add esp,0x10 tails behind each noreturn UtilAssert
0x780C00 (0x5D891D, 0x5D8944) stay dead.
Arm-for-arm: the exe passes arg5 of DisplayString 0x4E20F0 from the
global ds:0x84C960 where ours passes the literal -1 - the exe never
writes that global (census of all 332 references: reads only), it is the
compiler-folded -1 sentinel; behavior identical.
"""
import world

CASE = world.case(0x5D88E0, 292, 'CScreenCharacter', 'CScreenCharacter::ResetBiographyPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # GetPanel(12) NULL -> pPanel assert 0x5D8908 (line 2658), EQUAL(assert).
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0xc)': 0}},
    # Panel valid, GetControl(0) NULL -> pText assert 0x5D892F (line 2661).
    'text-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0xc).GetControl(0x0)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
