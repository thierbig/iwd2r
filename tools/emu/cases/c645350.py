"""0x645350 CUIControlButtonMapAreaMap::SetActiveNotes, in a made-up world (tools/emu/world.py).

6 sets found by the search reach 44 of the 47 basic blocks of the original.
In those no note of the list lies in the area of the map: the comparison
with the note's area (0x64547D, 0x645484) always takes the arm that
switches the note off, so the start position (GetStartPosition, inlined by
the original at 0x6453EB..0x645437), the first placement of a note
(0x645494: the control's origin less the start position, field_668) and
the explored tile (0x64555C) were never run with a note that is placed.

8 sets written by hand: the area of the map and of note 5 are AR1100, the
map control (this.m_pPanel, control 2) is 500x400 at (30,40), the frame
that CVidMosaic::GetSize gives is 100x80, so the start position is
(230,200); the note is 20x12 at (7,9).

  'first-placed'     field_668 0: the note moves to (237,209), field_668
                     becomes 1; the tile is explored -> on
  'already-placed'   field_668 1: the origin stays; the tile is not
                     explored -> off (0x6454B0 by the jump at 0x645492)
  'frame-larger'     the frame is 600x500: both differences are negative,
                     the note moves by (30,40) only
  'half-larger'      the frame is 600x80: the first difference is
                     negative, the second is not
  'null-note'        control 5 does not exist in the active arm
  'off'              bActive FALSE with two notes, the second missing
  'hidden'           m_bShowAreaNotes is FALSE: the notes are switched off
  'no-res'           m_vmMap.pRes is NULL: the notes are switched off

Not reached: 0x6454ED. The original asks for field_668 again at 0x6454D4,
after setting it to 1 at 0x6454A6 or coming from the non-zero test at
0x645490: the arm that converts the coordinates by the two divisions is
dead in the original and in ours.
The original stores field_666 (TRUE) after the two calls at 0x64556D and
0x645576, ours before them: CUIControlBase::SetActive only stores m_bActive
and CUIControlButtonMapNote::SetInactiveRender reads other members, so no
run can tell the two orders apart.
"""
import world

CASE = world.case(0x645350, 700, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::SetActiveNotes')

PANEL = 'chitin.m_pEngineMap+0x30.GetPanel(0x2)'
MAP = 'this.m_pPanel.GetControl(0x2)'


def note(nid, **more):
    """Note `nid` of the map panel, lying in the area of the map; the keys of
    `more` are the suffixes of the note's members."""
    label = f'{PANEL}.GetControl({nid:#x})'
    set_ = {label + k: v for k, v in more.items()}
    set_[label + '.m_areaResRef'] = b'AR1100'
    return set_


NOTES = {
    'arg0': 1,
    'chitin.m_pObjectGame.m_bShowAreaNotes': 1,
    'this.m_pArea.m_resRef': b'AR1100',
    'this.field_7BE.count': 1,
    'this.field_7BE.n0.data': 5,
    MAP + '.m_size.0': 500,
    MAP + '.m_size.4': 400,
    MAP + '.m_ptOrigin.0': 30,
    MAP + '.m_ptOrigin.4': 40,
    'GetSize#0.out0.0': 100,
    'GetSize#0.out0.4': 80,
}
PLACED = {
    '.field_668': 0,
    '.m_ptOrigin.0': 7,
    '.m_ptOrigin.4': 9,
    '.m_size.0': 20,
    '.m_size.4': 12,
}

SETS = {
    'draw-0': {'seed': 371, 'set': {'arg0': 1}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 570, 'set': {'arg0': 1}},
    'draw-4': {'seed': 3, 'set': {'this.field_7BE.count': 3}},
    'draw-5': {'seed': 3, 'set': {
        'CUIControlButtonMapNote->SetInactiveRender#0.ret': 4294967294,
        'this.field_7BE.count': 3,
        'CUIControlButtonMapNote->SetActive#0.ret': 0,
    }},
    'first-placed': {'seed': 0, 'set': dict(NOTES, **note(5, **PLACED), **{'IsTileExplored#0.ret': 1})},
    'already-placed': {'seed': 0, 'set': dict(
        NOTES, **note(5, **dict(PLACED, **{'.field_668': 1})), **{'IsTileExplored#0.ret': 0})},
    'frame-larger': {'seed': 0, 'set': dict(
        NOTES, **note(5, **PLACED), **{'GetSize#0.out0.0': 600, 'GetSize#0.out0.4': 500})},
    'half-larger': {'seed': 0, 'set': dict(
        NOTES, **note(5, **PLACED), **{'GetSize#0.out0.0': 600, 'GetSize#0.out0.4': 80})},
    'null-note': {'seed': 0, 'set': dict(NOTES, **{f'{PANEL}.GetControl(0x5)': 0})},
    'off': {'seed': 0, 'set': {
        'arg0': 0,
        'this.field_7BE.count': 2,
        'this.field_7BE.n0.data': 5,
        'this.field_7BE.n1.data': 7,
        f'{PANEL}.GetControl(0x7)': 0,
    }},
    'hidden': {'seed': 0, 'set': {'arg0': 1, 'chitin.m_pObjectGame.m_bShowAreaNotes': 0, 'this.field_7BE.count': 2}},
    'no-res': {'seed': 0, 'set': {
        'arg0': 1,
        'chitin.m_pObjectGame.m_bShowAreaNotes': 1,
        'this.m_vmMap.pRes': 0,
        'this.field_7BE.count': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
