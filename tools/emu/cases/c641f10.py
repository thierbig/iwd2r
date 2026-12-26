"""0x641F10 CScreenMap::ResetAreaNotePanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 36 of the 45
basic blocks of the original.
No set reaches the assertions at 0x641F41, 0x641F9A, 0x641FF0. No set reaches
0x64207E, 0x642090, 0x642106.
"""
import world

CASE = world.case(0x641F10, 534, 'CScreenMap', 'CScreenMap::ResetAreaNotePanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x2).GetControl(0x2):type': 'CUIControlButtonMapAreaMap',
        'this+0x30.GetPanel(0x2).GetControl(0x2).m_pArea': '&ar:CGameArea*',
        'ar.m_cGameAreaNotes.field_74': 16,
        'this+0x30.GetPanel(0x2).GetControl(0x10):type': 'CUIControlButtonMapNote',
        'this+0x30.GetPanel(0x2).GetControl(0x10).m_cVidCell.m_nCurrentSequence': 7,
        'arg0.GetControl(0x4):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x5):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x6):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x7):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x8):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x9):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0xa):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0xb):type': 'CUIControlButtonMapNoteFlagChoice',
    }},
    'draw-1': {'seed': 2, 'set': {
        'this+0x30.GetPanel(0x2).GetControl(0x2):type': 'CUIControlButtonMapAreaMap',
        'this+0x30.GetPanel(0x2).GetControl(0x2).m_pArea': '&ar:CGameArea*',
        'ar.m_cGameAreaNotes.field_74': 16,
        'this+0x30.GetPanel(0x2).GetControl(0x10):type': 'CUIControlButtonMapNote',
        'this+0x30.GetPanel(0x2).GetControl(0x10).m_cVidCell.m_nCurrentSequence': 200,
        'arg0.GetControl(0x4):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x5):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x6):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x7):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x8):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x9):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0xa):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0xb):type': 'CUIControlButtonMapNoteFlagChoice',
    }},
    'draw-2': {'seed': 1, 'set': {
        'this+0x30.GetPanel(0x2).GetControl(0x2):type': 'CUIControlButtonMapAreaMap',
        'this+0x30.GetPanel(0x2).GetControl(0x2).m_pArea': '&ar:CGameArea*',
        'ar.m_cGameAreaNotes.field_74': 16,
        'this+0x30.GetPanel(0x2).GetControl(0x10):type': 'CUIControlButtonMapNote',
        'this+0x30.GetPanel(0x2).GetControl(0x10).m_cVidCell.m_nCurrentSequence': 7,
        'arg0.GetControl(0x4):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x5):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x6):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x7):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x8):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x9):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0xa):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0xb):type': 'CUIControlButtonMapNoteFlagChoice',
    }},
    'draw-3': {'seed': 3, 'set': {
        'this+0x30.GetPanel(0x2).GetControl(0x2):type': 'CUIControlButtonMapAreaMap',
        'this+0x30.GetPanel(0x2).GetControl(0x2).m_pArea': '&ar:CGameArea*',
        'ar.m_cGameAreaNotes.field_74': 16,
        'this+0x30.GetPanel(0x2).GetControl(0x10):type': 'CUIControlButtonMapNote',
        'this+0x30.GetPanel(0x2).GetControl(0x10).m_cVidCell.m_nCurrentSequence': 0,
        'arg0.GetControl(0x4):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x5):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x6):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x7):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x8):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x9):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0xa):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0xb):type': 'CUIControlButtonMapNoteFlagChoice',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
