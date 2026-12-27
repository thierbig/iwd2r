"""0x5E76D0 CScreenCharacter::UpdateCustomizePanel, in a made-up world (tools/emu/world.py).

7 sets: the 4 search draws plus three NULL-guard fires -- GetPanel(17)
and the two GetControl buttons answered 0, hitting the UTIL_ASSERTs at
5e76e5 (9962), 5e7731 (9975) and 5e7760 (9979).  Together they reach
15 of the 18 basic blocks; the three unreached blocks (5e76fa, 5e7746,
5e7775) are the add esp,0x10 tails behind the noreturn UtilAssert.
"""
import world

CASE = world.case(0x5E76D0, 182, 'CScreenCharacter', 'CScreenCharacter::UpdateCustomizePanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 24},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    # NULL GetPanel(17) -> the UTIL_ASSERT at 5e76e5 (line 9962).
    'assert-null-panel': {'seed': 0, 'set': {'this+0x30.GetPanel(0x11)': 0}},
    # NULL GetControl(0) -> the UTIL_ASSERT at 5e7731 (line 9975).
    'assert-null-btn0': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x11).GetControl(0x0)': 0}},
    # NULL GetControl(1) -> the UTIL_ASSERT at 5e7760 (line 9979).
    'assert-null-btn1': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x11).GetControl(0x1)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
