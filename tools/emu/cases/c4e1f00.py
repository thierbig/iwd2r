"""0x4E1F00 CUIControlTextDisplay::CopyDisplay, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 42 of the 43
basic blocks of the original (measured).
0x4E2097, the AdjustScrollBar min() clamp inlined into the tail, fires in
'clamp': the back-walk steps one GetPrev past the head so m_posTopString
ends NULL, the head-scan ends at index == count, field_5A stores count (4)
and the quotient 20*4/2=40 exceeds field_142=20, so eax is clamped to
field_142 before the field_144 store.  The scrollbar object needs
GetControl(0x1):type CUIControlScrollBar for field_142 to have a leaf, and
field_146 pinned 0 to pass the guard at 4e2069.
No set reaches the assertion at 0x4E1F53.  0x4E1F1E is the dead
`add esp,0x10` behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x4E1F00, 491, 'CUIControlTextDisplay', 'CUIControlTextDisplay::CopyDisplay')

SETS = {
    'draw-0': {'seed': 7, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n2:node:CDisplayString*:2:2',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 50,
        'this.field_A6A': 2,
        'arg0.field_A6A': 3,
    }},
    'draw-1': {'seed': 530, 'set': {
        'arg0.m_plstStrings.count': 4,
        'this.m_size.cy': 10,
        'this.field_AB6': 0,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n3:node:CDisplayString*:1:3',
        'arg0.m_size.cy': 50,
        'this.field_A6A': 6,
        'arg0.field_A6A': 2,
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 0,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n3:node:CDisplayString*:1:3',
        'this.m_size.cy': 10,
        'arg0.m_size.cy': 10,
        'this.field_A6A': 6,
        'arg0.field_A6A': 3,
    }},
    'draw-3': {'seed': 1, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n3:node:CDisplayString*:1:3',
        'this.m_size.cy': 10,
        'arg0.m_size.cy': 50,
        'this.field_A6A': 2,
        'arg0.field_A6A': 3,
    }},
    'draw-4': {'seed': 3, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n2:node:CDisplayString*:2:2',
        'this.m_size.cy': 10,
        'arg0.m_size.cy': 30,
        'this.field_A6A': 1,
        'arg0.field_A6A': 2,
    }},
    'draw-5': {'seed': 10, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n3:node:CDisplayString*:1:3',
        'this.m_size.cy': 10,
        'arg0.m_size.cy': 30,
        'this.field_A6A': 3,
        'arg0.field_A6A': 1,
    }},
    'draw-6': {'seed': 13, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n0:node:CDisplayString*:4:0',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 30,
        'this.field_A6A': 2,
        'arg0.field_A6A': 2,
    }},
    'draw-7': {'seed': 2, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 0,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n0:node:CDisplayString*:4:0',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 50,
        'this.field_A6A': 2,
        'arg0.field_A6A': 1,
    }},
    'draw-8': {'seed': 4, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n1:node:CDisplayString*:3:1',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 30,
        'this.field_A6A': 2,
        'arg0.field_A6A': 6,
    }},
    # back-walk steps one GetPrev past the head: m_posTopString ends NULL,
    # the head-scan ends at index == count, field_5A = 4; quotient
    # 20*4/2 = 40 > field_142 = 20 -> the min() clamp at 0x4E2097 fires and
    # the field_144 store takes field_142 (both sides store 0x14).
    'clamp': {'seed': 7, 'set': {
        'this.m_pPanel.GetControl(0x1):type': 'CUIControlScrollBar',
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n0:node:CDisplayString*:4:0',
        'this.m_size.cy': 10,
        'arg0.m_size.cy': 50,
        'this.field_A6A': 2,
        'arg0.field_A6A': 1,
        'this.m_pPanel.GetControl(0x1).field_142': 20,
        'this.m_pPanel.GetControl(0x1).field_146': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
