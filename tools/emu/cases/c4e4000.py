"""0x4E4000 CUIControlLabel::CUIControlLabel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 29 of the 37
basic blocks of the original.
No set reaches the assertions at 0x4E407E, 0x4E41BC. No set reaches 0x4E41AB,
0x4E4218 (CUtil::SplitString), 0x4E4230.

Without the fix (commit f65b22356) the sets draw-0, draw-1, draw-3, draw-4
differ.

Left out: the text split into lines, done into a second array under a lock in
ours.
"""
import world

CASE = world.case(0x4E4000, 637, 'CUIControlLabel', 'CUIControlLabel::CUIControlLabel', real=('CUIControlBase::CUIControlBase', 'CUIControlBase::CUIControlBase'), skip=('CUtil::SplitString', 'm_delete', 'this+0x56'))

SETS = {
    'draw-0': {'seed': 939, 'set': {
        'arg1.0x8': 1966280,
        'GetFontHeight#1.ret': 40,
        'arg1.0x12': 65,
        'arg1.0x22': 16,
        'GetFontHeight#0.ret': 5,
    }},
    'draw-1': {'seed': 9, 'set': {
        'arg1.0x12': 65,
        'arg1.0x8': 3932360,
        'arg1.0x22': 0,
        'GetFontHeight#0.ret': 5,
        'GetFontHeight#1.ret': 5,
    }},
    'draw-2': {'seed': 0, 'set': {
        'arg1.0x12': 66,
        'arg1.0x8': 655560,
        'arg1.0x22': 8,
        'GetFontHeight#0.ret': 12,
        'GetFontHeight#1.ret': 12,
    }},
    'draw-3': {'seed': 939, 'set': {
        'arg1.0x8': 1966280,
        'GetFontHeight#1.ret': 40,
        'arg1.0x12': 65,
        'arg1.0x22': 16,
        'GetFontHeight#0.ret': 5,
        'arg0.m_pManager.m_bDoubleSize': 1,
        'arg1.0x1e': 1,
    }},
    'draw-4': {'seed': 939, 'set': {
        'arg1.0x8': 1966280,
        'GetFontHeight#1.ret': 40,
        'arg1.0x12': 65,
        'arg1.0x22': 16,
        'GetFontHeight#0.ret': 5,
        'arg1.0xe': 7341,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
