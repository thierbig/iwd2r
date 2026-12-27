"""0x600470 CScreenConnection::ResetPlayerNamePanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 25 of the 28
basic blocks of the original.
The three new sets pin pure-callee answers (CUIManager::GetPanel /
CUIPanel::GetControl never execute on either side; the pin keys are the
answer tags from the record tokens) to NULL, firing the guard asserts:
0x6004B3 GetPanel(0x8)==NULL (exe __LINE__ 5040 / ours
CScreenConnection.cpp 3074), 0x6004DA GetControl(0x3)==NULL (5042 /
3080), 0x6005AB GetControl(0x5)==NULL (5067 / 3111). The three blocks
still unreached, 0x6004C8 / 0x6004EF / 0x6005C0, are the `add esp`
tails behind the noreturn UtilAssert 0x780C00 - dead by construction.
"""
import world

CASE = world.case(0x600470, 394, 'CScreenConnection', 'CScreenConnection::ResetPlayerNamePanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x8)': 0}},
    'control3-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x8).GetControl(0x3)': 0}},
    'control5-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x8).GetControl(0x5)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
