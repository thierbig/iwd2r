"""0x6734F0 CScreenStore::sub_6734F0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 32 of the 40
basic blocks of the original.
No set reaches the assertions at 0x67352C, 0x673566, 0x6735A7, 0x67365D.

Without the fix (0x67367F, the item's name is fetched by its number; ours
crashed) the sets draw-0, draw-1, draw-2, draw-3 differ.
"""
import world

CASE = world.case(0x6734F0, 589, 'CScreenStore', 'CScreenStore::sub_6734F0')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.field_5A4': '&itm:CItem*'}},
    'draw-1': {'seed': 0, 'set': {'this.field_5A4': '&itm:CItem*', 'itm.0x20': 1}},
    'draw-2': {'seed': 1, 'set': {'this.field_5A4': '&itm:CItem*'}},
    'draw-3': {'seed': 2, 'set': {'this.field_5A4': '&itm:CItem*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
