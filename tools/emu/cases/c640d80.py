"""0x640D80 CScreenMap::OnLButtonDblClk, in a made-up world (tools/emu/world.py).

The original takes panel 2 of the manager and its control 2, and sets
m_bSelectWorldOnUp (this+0x466) only when the control is active (0x640DD1,
byte +0x1E), its field_71E is set (0x640DDB) and the point, less the origin
of the panel, lies in the control (0x640DF9..0x640E09: four signed,
inclusive compares; the store is at 0x640E12).

3 sets found by the search reach 11 of the 14 basic blocks; no search set
sets the flag. 9 sets written by hand: the panel sits at (5,7), the control
at (10,20) with a size of 100x50, the flag starts at 0.

  'inside'        click (15,27): relative (10,20), the first pixel, and
                  outside the rectangle when the panel origin is not taken
                  off -> the flag is set on both sides
  'last-pixel'    click (115,77): relative (110,70), the last pixel -> set
  'past-right'    relative (111,70) -> not set
  'past-bottom'   relative (110,71) -> not set
  'left-above'    relative (9,19) -> not set
  'inactive'      m_bActive 0, the point inside -> not set
  'no-notes'      field_71E 0, the point inside -> not set
  'negative-origin'  the control at (-10,-10), click (0,0): relative (-5,-5)
                  is inside for a signed compare only -> set
  'no-panel'      GetPanel(2) gives NULL -> the assertion (original line
                  686) on both sides

Together the sets reach 13 of the 14 basic blocks. Not reached: 0x640DBE,
the dead add esp behind the noreturn assert. The store at 0x640E12 and the
return at 0x640E19 run in the middle of a translation block when the
compares fall through, so the counter lists 0x640E19 as missed for the
sets that set the flag: the store is in the changed list instead.
"""
import world

CASE = world.case(0x640D80, 160, 'CScreenMap', 'CScreenMap::OnLButtonDblClk')

CONTROL = 'this+0x30.GetPanel(0x2).GetControl(0x2)'
PANEL = 'this+0x30.GetPanel(0x2)'

BASE = {
    CONTROL + '.m_bActive': 1,
    CONTROL + '.field_71E': 1,
    PANEL + '.m_ptOrigin.0': 5,
    PANEL + '.m_ptOrigin.4': 7,
    'this.m_bSelectWorldOnUp': 0,
}
RECT = {
    CONTROL + '.m_ptOrigin.0': 10,
    CONTROL + '.m_ptOrigin.4': 20,
    CONTROL + '.m_size.0': 100,
    CONTROL + '.m_size.4': 50,
}


def hand(x, y, **more):
    # a CPoint argument is drawn per dword: arg0.0 is x, arg0.4 is y
    set_ = dict(BASE, **RECT)
    set_.update(more)
    set_['arg0.0'] = x
    set_['arg0.4'] = y
    return {'seed': 0, 'set': set_}


SETS = {
    'draw-0': {'seed': 28},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'inside': hand(15, 27),
    'last-pixel': hand(115, 77),
    'past-right': hand(116, 77),
    'past-bottom': hand(115, 78),
    'left-above': hand(14, 26),
    'inactive': hand(60, 40, **{CONTROL + '.m_bActive': 0}),
    'no-notes': hand(60, 40, **{CONTROL + '.field_71E': 0}),
    'negative-origin': hand(0, 0, **{
        CONTROL + '.m_ptOrigin.0': -10,
        CONTROL + '.m_ptOrigin.4': -10,
    }),
    'no-panel': {'seed': 0, 'set': {PANEL: 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
