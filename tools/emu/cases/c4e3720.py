"""0x4E3720 CUIControlTextDisplay::SetItemMarker, in a made-up world (tools/emu/world.py).

4 sets reach 7 of the 8 basic blocks of the original. arg0-null plants
arg0 (the posBossItem POSITION) = 0 so the posBossItem != NULL assert
0x4e3729 (exe line 6839) fires both sides and both stop EQUAL at the
noreturn assert (ids 0x1ab7 vs 0x384 are line-number noise, the verdict
compares callee + calls before it).
The last block, 0x4e373e, is a dead add esp,0x10 behind the noreturn
UtilAssert 0x780c00: structurally dark.
"""
import world

CASE = world.case(0x4E3720, 74, 'CUIControlTextDisplay', 'CUIControlTextDisplay::SetItemMarker')

SETS = {
    'draw-0': {'seed': 5, 'set': {
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
    }},
    'draw-1': {'seed': 0, 'set': {
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
    }},
    'draw-2': {'seed': 1, 'set': {
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
    }},
    'arg0-null': {'seed': 0, 'set': {'arg0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
