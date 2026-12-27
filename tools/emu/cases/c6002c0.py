"""0x6002C0 CScreenConnection::ResetTCPIPPanel, in a made-up world (tools/emu/world.py).

6 sets: the 3 seed draws plus three NULL-guard fires (NULL GetPanel(5),
GetControl(1), GetControl(6) via pure-lookup receiver-path keys). Together
they reach 13 of the 16 basic blocks; the three unreached blocks 6002ea,
600311, 600338 are the add esp tails behind the noreturn UtilAsserts.
"""
import world

CASE = world.case(0x6002C0, 161, 'CScreenConnection', 'CScreenConnection::ResetTCPIPPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # NULL GetPanel(5) -> the UTIL_ASSERT at 6002d5 (line 4900).
    'assert-null-panel': {'seed': 0, 'set': {'this+0x30.GetPanel(0x5)': 0}},
    # NULL GetControl(1) (CUIControlEdit) -> the UTIL_ASSERT at 6002fc (4902).
    'assert-null-edit': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x5).GetControl(0x1)': 0}},
    # NULL GetControl(6) (CUIControlTextDisplay) -> assert 600323 (4906).
    'assert-null-text': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x5).GetControl(0x6)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
