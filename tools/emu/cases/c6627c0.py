"""0x6627C0 CScreenSinglePlayer::UpdateModifyCharacterPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 35 of the 46
basic blocks of the original.
No set reaches the assertions at 0x662808, 0x662835, 0x662857, 0x662934,
0x66297A.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
