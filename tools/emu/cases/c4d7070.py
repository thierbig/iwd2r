"""0x4D7070 CUIControlEdit::OnRButtonDown, in a made-up world (tools/emu/world.py).

21 sets.  draw-0..4 were found by the search in that module; none of them ever
landed a click inside the field, so the compare on y (0x4D70DD) and the arm
that leaves everything alone (0x4D70E1) were not run.  The named sets plant a
field whose text starts at (100, 200) and is 50 by 20 (the panel's origin is
0, 0) and click at chosen pixels around it; together they reach all 17 basic
blocks of the original.

Not tested here:
- CVidMosaic::GetSize is a stand-in: the 50 by 20 comes from the set, nothing
  reads a mosaic.
- KillFocus on the captured control (vtable slot 0xC, 0x4D7116) is a stand-in.
- The original inlines CUIManager::KillCapture at 0x4D7108..0x4D7119; ours
  calls it (NOTE: Uninline, src/CUIControlEdit.cpp).  The callee has its own
  case (0x63C3C0).
"""
import world

CASE = world.case(0x4D7070, 187, 'CUIControlEdit', 'CUIControlEdit::OnRButtonDown')

CAPTURE = 'this.m_pPanel.m_pManager.m_pFocusedControl'
FIELD = {'this.m_bActive': 1,                      # 0x4D7074
         'this.m_ptText.0': 100, 'this.m_ptText.4': 200,
         'this.m_ptOrigin.0': 0, 'this.m_ptOrigin.4': 0,
         'GetSize#0.out0.0': 50, 'GetSize#0.out0.4': 20}
HELD = {'this.m_bFocused': 1,                      # 0x4D70AC focused, 0x4D70E3 == 1
        'this.field_89C': 1,                       # 0x4D70EC
        'this.m_sText': b'ABC', 'this.field_868': b'XYZ',
        CAPTURE: '&capture:CUIControlEdit'}


def click(x, y, **more):
    """A click at (x, y) on an active field; `more` replaces planted values."""
    plants = dict(FIELD, **more)
    plants.update({'arg0.0': x, 'arg0.4': y})
    return {'set': plants}


SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 7},
    'inactive': {'seed': 3, 'set': dict(FIELD, **{'this.m_bActive': 0})},
    # inside: 0x4D70DD compares y, 0x4D70E1 jumps to the return
    'inside-unfocused': click(120, 210, **{'this.m_bFocused': 0}),
    'inside-focused-nothing-dropped': click(120, 210, **HELD),
    'inside-first-pixel': click(100, 200, **HELD),
    'inside-last-pixel': click(149, 219, **HELD),
    'panel-origin-and-text-offset': click(315, 52, **{'this.m_ptOrigin.0': 300, 'this.m_ptOrigin.4': 40,
                                                      'this.m_ptText.0': 10, 'this.m_ptText.4': 5,
                                                      'GetSize#0.out0.0': 60, 'GetSize#0.out0.4': 15}),
    # the first pixel below the field: x is inside, so it is the compare on y that says outside
    'below-first-pixel': click(120, 220, **HELD),
    'below-unfocused': click(120, 220, **{'this.m_bFocused': 0}),
    'below-without-field-89C': click(120, 220, **dict(HELD, **{'this.field_89C': 0})),
    'below-nothing-captured': click(120, 220, **dict(HELD, **{CAPTURE: 0})),
    'below-other-control-captured': click(149, 220, **dict(HELD, **{CAPTURE: '&capture:CUIControlButton'})),
    # outside by x
    'right-first-pixel': click(150, 210, **HELD),
    'left-one-pixel': click(99, 210, **HELD),
    'right-unfocused': click(150, 219, **{'this.m_bFocused': 0}),
    # above
    'above-one-pixel': click(120, 199, **HELD),
    # 0x4D70AC tests the whole dword (the focused mosaic), 0x4D70E3 compares with 1 (no drop)
    'focused-is-2': click(120, 220, **dict(HELD, **{'this.m_bFocused': 2})),
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
