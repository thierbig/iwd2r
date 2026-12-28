"""0x633F10 CUIControlButtonInventoryHistoryIcon::Render, in a made-up world (tools/emu/world.py).

10 sets; they reach 42 of the 43 basic blocks of the original (39 when the
row list was made). Six plain sets from the search; 'draw-6' has no active
engine (the NULL video mode arm 0x633FD2 and the assertion 0x634096); three
are written by hand:
- 'pRes-null': CDimm::GetResObject gives nothing for the cell, so the icon
  has no resource after SetResRef: the header flag is not stored (0x63406A)
  and the function returns TRUE without drawing.
- 'clip-double-size-centered' and 'clip-cut-by-dirty': a 300x200 button and
  double size (a 128x128 frame, centered by +86 and +36) and a dirty rect
  that cuts the frame: Render gets the cut rect on both sides.

Not tested: CVidCell::Render, SequenceSet, FrameSet, GetCurrentCenterPoint,
GetCurrentFrameSize and the CVidCell constructor and destructor are stubs
(their own cases); 0x6340AB is the dead add esp behind the assertion.

Without the fix (0x6341ED and 0x63420E, the icon is drawn at the button's
place) the sets draw-0, draw-2, draw-3, draw-4, draw-5 differ.
"""
import world

CASE = world.case(0x633F10, 872, 'CUIControlButtonInventoryHistoryIcon', 'CUIControlButtonInventoryHistoryIcon::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 20},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 1, 'set': {'chitin.pActiveEngine': 0}},
    'pRes-null': {'seed': 1, 'set': {'GetResObject#0.ret': 0}},
    'clip-double-size-centered': {'seed': 1, 'set': {'this.m_pPanel.m_pManager.m_bDoubleSize': 1,
                                                    'this.m_size.0': 300, 'this.m_size.4': 200,
                                                    'this.m_rDirty.0': -1000, 'this.m_rDirty.4': -1000,
                                                    'this.m_rDirty.8': 1000, 'this.m_rDirty.12': 1000}},
    'clip-cut-by-dirty': {'seed': 1, 'set': {'this.m_size.0': 10, 'this.m_size.4': 10,
                                             'this.m_rDirty.0': 0, 'this.m_rDirty.4': 0,
                                             'this.m_rDirty.8': 100, 'this.m_rDirty.12': 300}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
