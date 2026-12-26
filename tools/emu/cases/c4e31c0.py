"""0x4E31C0 CUIControlTextDisplay::Render, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 77 of the 78
basic blocks of the original.
No set reaches 0x4E3226.

Without the fix (0x4E34AA, 0x4E35B9: the line the speaker's name is drawn on)
the set name-1 differs.
"""
import world

CASE = world.case(0x4E31C0, 1361, 'CUIControlTextDisplay', 'CUIControlTextDisplay::Render', skip=('CVidFont::GetBaseLineHeight', 'CVidFont::GetBaseLineHeight', 'CVidFont::GetBaseLineHeight'))

SETS = {
    'draw-0': {'seed': 972, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
    }},
    'draw-1': {'seed': 3, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
    }},
    'draw-2': {'seed': 5, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2:node:CDisplayString*:0:2',
    }},
    'draw-3': {'seed': 16, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
    }},
    'draw-4': {'seed': 7, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
    }},
    'draw-5': {'seed': 39, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2:node:CDisplayString*:0:2',
    }},
    'name-1': {'seed': 1, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n0.data.0x1c': 0x10000,
        'this.m_plstStrings.n1.data.0x1c': 0x20001,
        'this.m_plstStrings.n2.data.0x1c': 0x30000,
        'GetBaseLineHeight#0.ret': 9,
        'GetBaseLineHeight#1.ret': 9,
        'GetBaseLineHeight#2.ret': 9,
        'Release#1.ret': 254,
        'this.m_labelFont.m_rgbForegroundColor': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
