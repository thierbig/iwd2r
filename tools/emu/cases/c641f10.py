"""0x641F10 CScreenMap::ResetAreaNotePanel, in a made-up world (tools/emu/world.py).

8 sets; they reach 39 of the 45 basic blocks of the original. The three
*-null sets null one of the GetPanel/GetControl receivers and fire the
assertions at 0x641F41, 0x641F9A, 0x641FF0 (EQUAL(assert)); 'note-null'
pins the mapnote control (0x10) null, so the loop selects with
nSequence=0.

The 6 misses are unreachable: 0x641F56, 0x641FAF, 0x642005 are the
`add esp` tails behind the noreturn UtilAssert calls; 0x642106 is dead
(`cmp cl,7; ja` already routes cl>=8 to the 7-clamp, and cl<=7 keeps SF=0
so the following jge is always taken); 0x64207E/0x642090 need
m_cGameAreaNotes.field_74 (the note index feeding GetControl) pinned to
an empty slot, but that nested leaf pin does not bind, so field_74 reads
0 and GetControl(0) is always nonzero.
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
    'note-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x2).GetControl(0x2):type': 'CUIControlButtonMapAreaMap',
        'this+0x30.GetPanel(0x2).GetControl(0x2).m_pArea': '&ar:CGameArea*',
        'ar.m_cGameAreaNotes.field_74': 16,
        'this+0x30.GetPanel(0x2).GetControl(0x10)': 0,
        'arg0.GetControl(0x4):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x5):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x6):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x7):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x8):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0x9):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0xa):type': 'CUIControlButtonMapNoteFlagChoice',
        'arg0.GetControl(0xb):type': 'CUIControlButtonMapNoteFlagChoice',
    }},
    'ctrl0-null': {'seed': 4, 'set': {'arg0.GetControl(0x0)': 0}},
    'ctrl2-null': {'seed': 4, 'set': {'arg0.GetControl(0x2)': 0}},
    'ctrl3-null': {'seed': 4, 'set': {'arg0.GetControl(0x3)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
