"""0x626050 CScreenInventory::GetSlotByPosition, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 18 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x626050, 235, 'CScreenInventory', 'CScreenInventory::GetSlotByPosition')

SETS = {
    'draw-0': {'seed': 19},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 19, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x32).m_nID': 10}},
    'draw-3': {'seed': 19, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x32).m_nID': 48}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
