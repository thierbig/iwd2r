"""0x65D360 CScreenSave::ResetSaveAsPanel, in a made-up world (tools/emu/world.py).

7 sets: 5 found by the search in that module, 2 hand-added; together
they reach 57 of the 64 basic blocks of the original.
The hand sets answer GetControl with NULL: the search always planted a
control there, and the panel walk in CUIPanel::GetControl then always
found one.  button-null answers `arg0.GetControl(0x7)` with 0 so the
non-NULL assert at 0x65D643 (line 0x8bd) fires, edit-null answers
`arg0.GetControl(0x3)` with 0 for the assert at 0x65D6DE (line 0x8ca);
in both the answer is only used after the assert, so nothing dangling.
Still unreached: 0x65D38D + 0x65D3A2 (the line-0x87d assert, which
needs the manager pointer at [ds:0x8CF6DC+0x1C54] to be NULL -- that
global is unnamed and the world has no key for it), 0x65D3D7 (the
straight-line tail of the CGameObjectArray::GetShare call at 0x65D3D0,
which no set expressed), 0x65D52C (the arm for vtable slot 1 of the
CInfGame::GetVariables 0x4286A0 result returning NULL), and the dead
`add esp,0x10` tails 0x65D592 / 0x65D658 / 0x65D6F3 behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x65D360, 1024, 'CScreenSave', 'CScreenSave::ResetSaveAsPanel')

SETS = {
    'draw-0': {'seed': 15, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 3,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    'draw-2': {'seed': 15, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
        'GetShare#0.out2.m_baseStats.m_name': 4294967295,
        'GetChapterText#0.ret': 0,
    }},
    'draw-3': {'seed': 2, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    'draw-4': {'seed': 3, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 0,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
    'button-null': {'seed': 15, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3):type': 'CUIControlEdit',
        'arg0.GetControl(0x7)': 0,
    }},
    'edit-null': {'seed': 15, 'set': {
        'this.m_aGameSlots.count': 4,
        'this.m_nCurrentGameSlot': 2,
        'GetShare#0.ret': 0,
        'arg0.GetControl(0x3)': 0,
        'arg0.GetControl(0x7):type': 'CUIControlButton',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
