"""0x627C20 CScreenInventory::ResetHistoryPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 40 of the 44
basic blocks of the original.
No set reaches the assertion at 0x627E54. No set reaches 0x627DFB, 0x627EDD
(CGameObjectArray::ReleaseDeny).
"""
import world

CASE = world.case(0x627C20, 755, 'CScreenInventory', 'CScreenInventory::ResetHistoryPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 281},
    'draw-3': {'seed': 267},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
