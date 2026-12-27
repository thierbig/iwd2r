"""0x6627C0 CScreenSinglePlayer::UpdateModifyCharacterPanel, in a made-up world (tools/emu/world.py).

9 sets: 6 found by the search in that module plus 3 steered panel/control
NULL-answer sets; they reach 37 of the 46 basic blocks of the original.
The assert heads at 0x662808, 0x662835, 0x662857, 0x662934, 0x66297A are
reached (EQUAL(assert)); the 9 missed blocks are all the add-esp,0x10
continuations right behind those UtilAssert calls, dead because the
assert never returns.
"""
import world

CASE = world.case(0x6627C0, 543, 'CScreenSinglePlayer', 'CScreenSinglePlayer::UpdateModifyCharacterPanel', skip=('CMultiplayerSettings::GetCharacterControlledByPlayer', 'CMultiplayerSettings::GetCharacterControlledByPlayer'))

SETS = {
    'draw-0': {'seed': 888},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 23},
    'panel-null': {'seed': 888, 'set': {'this+0x30.GetPanel(0x3)': 0}},
    'ctrl0-null': {'seed': 888, 'set': {'this+0x30.GetPanel(0x3).GetControl(0x0)': 0}},
    'ctrl3-null': {'seed': 888, 'set': {'this+0x30.GetPanel(0x3).GetControl(0x0)': 1,
                                        'this+0x30.GetPanel(0x3).GetControl(0x3)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
