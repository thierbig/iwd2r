"""0x4E2E20 CUIControlTextDisplay::ParseAndInsertStringAfter, in a made-up world (tools/emu/world.py).

8 sets: six found by the search in that module, two by hand. In the last two
the text does not fit on one line (SplitString hands back a rest): only the
first line keeps the speaker's name (0x4E30FC), and past field_AB4 lines the
text starts at the left edge (0x4E300A).
Unreached: 0x4E2FBE and 0x4E30D0, operator new giving back NULL.

neg-ab4 plants field_AB4 = -1: the original zero-extends it before the
compare (0x4e3001 and eax,0xffff), so it reads 65535 and never resets the
offset; a signed short reads -1 and resets on every line (0x4e3006/0x4e3008).
"""
import world

CASE = world.case(0x4E2E20, 922, 'CUIControlTextDisplay', 'CUIControlTextDisplay::ParseAndInsertStringAfter', wide=('arg7',))

SETS = {
    'draw-0': {'seed': 7, 'set': {'this.field_AB4': 0, 'GetStringLength#0.ret': 30, 'SplitString#0.ret': 2}},
    'draw-1': {'seed': 131, 'set': {'this.field_AB4': 0, 'GetStringLength#0.ret': 5, 'SplitString#0.ret': 0}},
    'draw-2': {'seed': 1, 'set': {'this.field_AB4': 5, 'GetStringLength#0.ret': 5, 'SplitString#0.ret': 0}},
    'draw-3': {'seed': 13, 'set': {'this.field_AB4': 0, 'GetStringLength#0.ret': 5, 'SplitString#0.ret': 0}},
    'draw-4': {'seed': 18, 'set': {'this.field_AB4': 5, 'GetStringLength#0.ret': 30, 'SplitString#0.ret': 2}},
    'draw-5': {'seed': 25, 'set': {'this.field_AB4': 5, 'GetStringLength#0.ret': 30, 'SplitString#0.ret': 1}},
    'wraps': {'seed': 7, 'set': {'this.field_AB4': 0, 'GetStringLength#0.ret': 30, 'SplitString#0.ret': 2, 'SplitString#0.rest': b'the rest',
                                 'SplitString#1.ret': 1}},
    'wraps-past-ab4': {'seed': 7, 'set': {'this.field_AB4': 1, 'GetStringLength#0.ret': 30, 'SplitString#0.ret': 2,
                                          'SplitString#0.rest': b'the rest', 'SplitString#1.ret': 2, 'SplitString#1.rest': b'more', 'SplitString#2.ret': 1}},
    'neg-ab4': {'seed': 7, 'set': {'this.field_AB4': -1, 'this.field_AB7': 1, 'GetStringLength#0.ret': 30, 'SplitString#0.ret': 2,
                                   'SplitString#0.rest': b'the rest', 'SplitString#1.ret': 2, 'SplitString#1.rest': b'more', 'SplitString#2.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
