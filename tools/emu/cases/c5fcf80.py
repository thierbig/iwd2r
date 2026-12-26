"""0x5FCF80 CScreenConnection::QuickLoadGame, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 25
basic blocks of the original.
No set reaches the assertion at 0x5FCF93.

Without the fix (commit 0bd7ce2c7) the sets draw-0, draw-2, draw-3, draw-4
differ.
"""
import world

CASE = world.case(0x5FCF80, 279, 'CScreenConnection', 'CScreenConnection::QuickLoadGame', real=('CInfGame::GetCharacterSlot',))

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
