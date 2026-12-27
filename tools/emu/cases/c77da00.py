"""0x77DA00 CUIControlButtonCharacterPortrait::Render, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 43 of the 43
basic blocks of the original.
draw-6 pins m_nID 1 + m_pPanel.m_nID 0x13: the panel/CResRef arm at
0x77DB17 (cmp [esi+0xa],1) selects literal 0x8e706c instead of
0x8e705c for the CResRef::operator= at 0x77DB33.
res-0-null/res-all-null pin GetResObject#k.ret: 0 (the CDimm::GetResObject
inside the real un-stubbed CVidBitmap::SetResRef is a stub) so the
CVidBitmap field at +0xA4 ([esp+0xfc], pRes) stays 0: res-0-null fails
the first two loads, driving the pRes==0 arm 0x77DB47 (the second
SetResRef 0x47A5C0 with args 1,1 and its m_bDoubleSize store 0x77DB67)
while the silhouette load #2 still succeeds and the draw runs;
res-all-null fails all three, so the test at 0x77DBB7 takes the
failure-return arm 0x77DC86 (xor eax,eax after ~CVidBitmap 0x7B2DB0,
returns FALSE).  A NULL GetResObject is followed by no CRes::Request
on either side -- the real SetResRef guards the NULL.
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
    'res-0-null': {'seed': 5,
                   'set': {'this.m_bActive': 1, 'GetBitCount#1.ret': 85,
                           '~CVidBitmap#0.ret': 2,
                           'GetResObject#0.ret': 0, 'GetResObject#1.ret': 0}},
    'res-all-null': {'seed': 5,
                     'set': {'this.m_bActive': 1, 'GetBitCount#1.ret': 85,
                             '~CVidBitmap#0.ret': 2,
                             'GetResObject#0.ret': 0, 'GetResObject#1.ret': 0,
                             'GetResObject#2.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
