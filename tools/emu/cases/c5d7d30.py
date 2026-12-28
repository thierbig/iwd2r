"""0x5D7D30 CScreenCharacter::UpdateAppearancePanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 18
basic blocks of the original.
'control-null' pins GetControl(0) to NULL so the line-1923 assertion
body 0x5d7d71 fires; 'panel-null' pins GetPanel(18) to NULL so
je 0x5d7d5a is taken and the epilogue block 0x5d7e10 starts its own
translation block.  The one miss is 0x5d7d86, the add esp,0x10 tail
just after the UtilAssert call 0x780c00: UtilAssert never returns,
so no input reaches it.
"""
import world

CASE = world.case(0x5D7D30, 243, 'CScreenCharacter', 'CScreenCharacter::UpdateAppearancePanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'control-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x12).GetControl(0x0)': 0,
    }},
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x12)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
