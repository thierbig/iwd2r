"""0x665820 CUIControlButtonSinglePlayerPortrait::Render, in a made-up world (tools/emu/world.py).

15 sets: draw-0 to draw-6 found by the search in that module, the other
eight written by hand next to the original (task 258). Together they
reach all 33 basic blocks of the original.

The hand-written sets (CResHelper::SetResRef 0x47A5C0 runs for real on
both sides: CDimm::GetResObject, CRes::Request, CRes::CancelRequest):
- pres-null: GetResObject answers NULL for the portrait resref, so
  pRes == NULL at 0x665911 and the silhouette arm 0x66591C..0x66594A
  runs (CResRef "NOPORTSM" 0x78A970, second SetResRef).
- pres-null-silhouette-missing: the same, and the silhouette is not
  found either (three SetResRef calls, RenderDirect with pRes NULL).
- bits-24: the first GetBitCount answers 24, 0x665960 jumps over the
  silhouette arm (the third SetResRef never runs).
- bits-8: the first GetBitCount answers 0, the second 8 (0x665971).
- empty-resref: eight zero bytes planted in m_portraitResRef (+0x666):
  CResRef::operator!=("") 0x78AB40 answers false, je 0x6658E7 jumps to
  0x665A6C over the whole portrait block (no SetResRef, no draw).
- double-size: m_pPanel->m_pManager->m_bDoubleSize is 1: the three DWORD
  stores into the bitmap's +0xB6 (0x665913/0x66594A/0x6659A1) store 1.
- clip-dirty, clip-dirty-double: m_rDirty (+0x22) planted as
  (0, 0, 400, 300), so the clip rect is the control rect itself and
  RenderDirect 0x7B3190 receives the rect math in its by-value rClip:
  (36, 0, 78, 41) single size and (36, 0, 120, 83) with m_bDoubleSize
  set, i.e. 42 * (1 + m_bDoubleSize) at 0x6659D9..0x665A22 on both
  sides. With the drawn dirty rects of the other sets the intersection
  is always empty and only (0, 0, 0, 0) was compared.

The original was read start to end next to ours: m_bActive +0x1E and
m_bInactiveRender +0x32 (0x665847/0x665859), WORD m_nRenderCount +0x132
and bForce (0x66587B/0x66588C), CUIControlButton::Render 0x4D5070,
CResRef::operator!= "" 0x78AB40, the three SetResRef 0x47A5C0
(resref, 1, 0) each followed by the DWORD store of
m_pPanel->m_pManager->m_bDoubleSize into +0xB6, GetBitCount(FALSE)
twice compared with 24 (0x66595C) then 8 (0x66596D),
rControlRect = panel origin + control origin, + 42 * (1 + m_bDoubleSize
!= 0), IntersectRect 0x8474D0, RenderDirect
(0, left, top, rClip, 0, FALSE) 0x7B3190: the same, no source change.

Not compared: rControlRect itself (a stack local, 0x6659D9..0x665A22):
it reaches the comparison only through the arguments of IntersectRect
and RenderDirect (the sets clip-dirty and clip-dirty-double).
"""
import world

CASE = world.case(0x665820, 638, 'CUIControlButtonSinglePlayerPortrait', 'CUIControlButtonSinglePlayerPortrait::Render')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 13},
    'draw-6': {'seed': 1, 'set': {'Render#0.ret': 3, 'this.m_bActive': 1, 'this.m_nRenderCount': 1}},
    'pres-null': {'seed': 5, 'set': {
        'GetResObject#0.ret': 0,
    }},
    'pres-null-silhouette-missing': {'seed': 5, 'set': {
        'GetResObject#0.ret': 0,
        'GetResObject#1.ret': 0,
    }},
    'bits-24': {'seed': 5, 'set': {
        'GetBitCount#0.ret': 24,
    }},
    'bits-8': {'seed': 5, 'set': {
        'GetBitCount#0.ret': 0,
        'GetBitCount#1.ret': 8,
    }},
    'empty-resref': {'seed': 5, 'set': {
        'this.m_portraitResRef': b'\0\0\0\0\0\0\0\0',
    }},
    'double-size': {'seed': 5, 'set': {
        'this.m_pPanel.m_pManager.m_bDoubleSize': 1,
    }},
    'clip-dirty': {'seed': 5, 'set': {
        'this.m_rDirty.0': 0, 'this.m_rDirty.4': 0,
        'this.m_rDirty.8': 400, 'this.m_rDirty.12': 300,
    }},
    'clip-dirty-double': {'seed': 5, 'set': {
        'this.m_pPanel.m_pManager.m_bDoubleSize': 1,
        'this.m_rDirty.0': 0, 'this.m_rDirty.4': 0,
        'this.m_rDirty.8': 400, 'this.m_rDirty.12': 300,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
