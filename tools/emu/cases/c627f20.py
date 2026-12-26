"""0x627F20 CScreenInventory::ResetAbilitiesPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 40 of the 44
basic blocks of the original.
No set reaches the assertion at 0x6280AC. No set reaches 0x627FB7
(CGameObjectArray::GetDeny), 0x62807C.
"""
import world

CASE = world.case(0x627F20, 607, 'CScreenInventory', 'CScreenInventory::ResetAbilitiesPanel')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 1, 'set': {'this.m_pAbilities': 0}},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
