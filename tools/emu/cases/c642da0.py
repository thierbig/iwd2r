"""0x642DA0 CUIControlButtonMapAreaMap::OnLButtonDown, in a made-up world (tools/emu/world.py).

8 sets; they reach all 28 basic blocks of the original (24 when the row
list was made). Six plain sets from the search; two are written by hand,
a click that falls inside the view rectangle on the map (the arm the row
list missed: the click's distance from the view's corner goes into
field_722 and field_726, and field_71F is set):
- 'inside': a 200x200 button, a 400x400 map, the view at (100, 50), 1024x768;
  the click (150, 180) is the world point (400, 640), 300 and 590 from the
  view's corner.
- 'inside-double-size': the same with the manager in double size (the world
  point is halved: (200, 320), offsets 100 and 270).

The original inlines ConvertScreenToWorldCoords (0x6436B0); ours calls it.
For the bottom of the rectangle ours calls CInfinity::GetClearView, which the
original inlines as the height of rViewPort: a deliberate iwd2r difference
(the DEVIATION at GetClearView in src/CInfinity.cpp), not visible here (a
click 720 rows down a 768-row view is inside on both sides).

Not tested: CUIManager::SetCapture and CBaldurEngine::PlayGUISound are stubs
(their own cases).

Without the fix (commit ab9ad646a) the sets draw-0, draw-1, draw-3, draw-4,
draw-5 differ.
"""
import world

CASE = world.case(0x642DA0, 463, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 378},
    'draw-1': {'seed': 438},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 13, 'set': {'this.m_pPanel.m_pManager.m_pWarp': None}},
    'draw-5': {'seed': 13, 'set': {'this.m_nID': 2}},
    'inside': {'seed': 0, 'set': {'this.field_71E': 1, 'this.m_bActive': 1, 'this.m_nMouseButtons': 1,
                                  'this.m_size.0': 200, 'this.m_size.4': 200,
                                  'this.m_ptOrigin.0': 100, 'this.m_ptOrigin.4': 100,
                                  'GetSize#0.out0.0': 400, 'GetSize#0.out0.4': 400,
                                  'this.m_pArea.m_cInfinity.nNewX': 100,
                                  'this.m_pArea.m_cInfinity.nNewY': 50,
                                  'this.m_pArea.m_cInfinity.rViewPort.0': 100,
                                  'this.m_pArea.m_cInfinity.rViewPort.4': 50,
                                  'this.m_pArea.m_cInfinity.rViewPort.8': 1124,
                                  'this.m_pArea.m_cInfinity.rViewPort.12': 818,
                                  'arg0.0': 150, 'arg0.4': 180}},
    'inside-double-size': {'seed': 0, 'set': {'this.field_71E': 1, 'this.m_bActive': 1,
                                              'this.m_nMouseButtons': 1,
                                              'this.m_size.0': 200, 'this.m_size.4': 200,
                                              'this.m_ptOrigin.0': 100, 'this.m_ptOrigin.4': 100,
                                              'GetSize#0.out0.0': 400, 'GetSize#0.out0.4': 400,
                                              'this.m_pArea.m_cInfinity.nNewX': 100,
                                              'this.m_pArea.m_cInfinity.nNewY': 50,
                                              'this.m_pArea.m_cInfinity.rViewPort.0': 100,
                                              'this.m_pArea.m_cInfinity.rViewPort.4': 50,
                                              'this.m_pArea.m_cInfinity.rViewPort.8': 1124,
                                              'this.m_pArea.m_cInfinity.rViewPort.12': 818,
                                              'this.m_pPanel.m_pManager.m_bDoubleSize': 1,
                                              'arg0.0': 150, 'arg0.4': 180}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
