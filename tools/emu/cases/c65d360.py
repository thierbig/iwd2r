"""0x65D360 CScreenSave::ResetSaveAsPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 55 of the 64
basic blocks of the original.
No set reaches the assertions at 0x65D38D, 0x65D643, 0x65D6DE. No set reaches
0x65D3D7 (CGameObjectArray::GetShare), 0x65D52C.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
