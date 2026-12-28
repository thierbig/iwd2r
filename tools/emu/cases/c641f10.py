"""0x641F10 CScreenMap::ResetAreaNotePanel, in a made-up world (tools/emu/world.py).

10 sets; they reach 41 of the 45 basic blocks of the original. The three
ctrl*-null sets null one of the GetControl receivers and fire the
assertions at 0x641F41, 0x641F9A, 0x641FF0 (EQUAL(assert)). The seq-* sets
bind m_cGameAreaNotes.field_74 (the note slot, 16) and give the mapnote
control (0x10) a sequence: 0 and 7 select the first and the last flag
button and store 0 and 7 in field_8D; 8, 200 and 0x8000 (a negative SHORT)
select none and store 7, 7 and 0. 'note-null' (slot 16) and 'slot5-null'
(slot 5) answer NULL for the note control: nSequence is 0, the first flag
button is selected and field_8D gets 0 (0x64207E, 0x642090).

The 4 misses are unreachable: 0x641F56, 0x641FAF, 0x642005 are the
`add esp` tails behind the noreturn UtilAssert calls; 0x642106 is dead
(`cmp cl,7; ja` already routes cl>=8 to the 7-clamp, and cl<=7 keeps SF=0
so the following jge is always taken).

Not tested: a NULL m_pArea at the end (both sides store through it without
a check) and a NULL flag button in the loop (both sides call SetSelected
on it without a check). The area is placed with `&ar:CGameArea`, without
the star: `&ar:CGameArea*` makes world.py draw a raw 0x400-byte block,
and field_74 (0x4B0) then reads 0 whatever a set pins.
"""
import world

CASE = world.case(0x641F10, 534, 'CScreenMap', 'CScreenMap::ResetAreaNotePanel')

PANEL2 = 'this+0x30.GetPanel(0x2).'
FLAG = 'CUIControlButtonMapNoteFlagChoice'


def draw(seed, sequence=None, slot=16, note_null=False):
    """The note control in slot `slot` with `sequence`, or NULL when note_null."""
    s = {
        PANEL2 + 'GetControl(0x2):type': 'CUIControlButtonMapAreaMap',
        PANEL2 + 'GetControl(0x2).m_pArea': '&ar:CGameArea',
        'ar.m_cGameAreaNotes.field_74': slot,
    }
    if note_null:
        s[PANEL2 + 'GetControl(0x%x)' % slot] = 0
    else:
        s[PANEL2 + 'GetControl(0x%x):type' % slot] = 'CUIControlButtonMapNote'
        s[PANEL2 + 'GetControl(0x%x).m_cVidCell.m_nCurrentSequence' % slot] = sequence
    for n in range(4, 12):
        s['arg0.GetControl(0x%x):type' % n] = FLAG
    return {'seed': seed, 'set': s}


SETS = {
    'seq-0': draw(0, 0),
    'seq-7': draw(1, 7),
    'seq-8': draw(2, 8),
    'seq-200': draw(3, 200),
    'seq-8000': draw(5, 0x8000),
    'note-null': draw(6, note_null=True),
    'slot5-null': draw(7, slot=5, note_null=True),
    'ctrl0-null': {'seed': 4, 'set': {'arg0.GetControl(0x0)': 0}},
    'ctrl2-null': {'seed': 4, 'set': {'arg0.GetControl(0x2)': 0}},
    'ctrl3-null': {'seed': 4, 'set': {'arg0.GetControl(0x3)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
