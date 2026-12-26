"""0x67E890 CScreenStore::UpdateRequesterPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 20 of the 29
basic blocks of the original.
No set reaches the assertions at 0x67E924, 0x67E94A, 0x67E971. No set reaches
0x67E9D8 (CItem::GetItemIcon), 0x67E9E2 (CResRef::operator=), 0x67EA04.
"""
import world

CASE = world.case(0x67E890, 388, 'CScreenStore', 'CScreenStore::UpdateRequesterPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
