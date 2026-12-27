"""0x6734F0 CScreenStore::sub_6734F0, in a made-up world (tools/emu/world.py).

8 sets; they reach 36 of the 40 basic blocks of the original.
New against the search draft: 'item-null' (this.field_5A4 0 -> the 0x67352C
assert) and 'ctrl7-null'/'ctrl5-null'/'ctrl2-null' (arg0 a placed CUIPanel
whose GetControl(7/5/2) answers 0 -> the 0x673566 / 0x6735A7 / 0x67365D
asserts, EQUAL(assert) each).

Still missed, all structural: 0x673541, 0x67357B, 0x6735BC, 0x673672 - the
`add esp` dead tails after the four noreturn UtilAssert 0x780C00 calls.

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
    'item-null': {'seed': 0, 'set': {'this.field_5A4': 0}},
    'ctrl7-null': {'seed': 0, 'set': {'this.field_5A4': '&itm:CItem*', 'arg0': '&panel:CUIPanel*', 'panel.GetControl(0x7)': 0}},
    'ctrl5-null': {'seed': 0, 'set': {'this.field_5A4': '&itm:CItem*', 'arg0': '&panel:CUIPanel*', 'panel.GetControl(0x5)': 0}},
    'ctrl2-null': {'seed': 0, 'set': {'this.field_5A4': '&itm:CItem*', 'arg0': '&panel:CUIPanel*', 'panel.GetControl(0x2)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
