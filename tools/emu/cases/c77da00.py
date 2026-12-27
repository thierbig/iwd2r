"""0x77DA00 CUIControlButtonCharacterPortrait::Render, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 40 of the 43
basic blocks of the original.
draw-6 pins m_nID 1 + m_pPanel.m_nID 0x13: the panel/CResRef arm at
0x77DB17 (cmp [esi+0xa],1) selects literal 0x8e706c instead of
0x8e705c for the CResRef::operator= at 0x77DB33.
Unreached: 0x77DB47/0x77DB67/0x77DC86 all need the CVidBitmap local's
field at +0xA4 ([esp+0xfc], never stored by this function itself) to
be 0 after the real un-stubbed ctor 0x7B2A40 -- no pin reaches it;
0x77DC86 is that field==0 failure-return arm (xor eax,eax after
~CVidBitmap 0x7B2DB0).
"""
import world

CASE = world.case(0x77DA00, 694, 'CUIControlButtonCharacterPortrait', 'CUIControlButtonCharacterPortrait::Render')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 1, 'set': {'GetBitCount#1.ret': 85, '~CVidBitmap#0.ret': 2, 'this.m_bActive': 1}},
    'draw-6': {'seed': 9,
               'set': {'this.m_bActive': 1, 'this.m_nID': 1,
                       'this.m_pPanel.m_nID': 19}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
