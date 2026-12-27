"""0x639790 CScreenKeymaps::OnLButtonDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 27 of the 33
basic blocks of the original.  The 6 missed blocks are dead or
lottery-narrow, proven on instructions:

- 0x639815/0x639822 (GetControl), 0x639838/0x639846
  (CUIControlLabel::SetForegroundColor), 0x639852 (SelectKeymap): the
  highlight arm needs [ebx+0x770] (m_nSelectedKeymapIndex) < 0 at
  0x6397fa and >= 0 at the 0x63980b reload, with only the side-effect
  free CUIManager::GetPanel (0x4D4000, src/CUIManager.cpp:200) between
  them -- dead in the original (VC6 kept a reload it could not prove
  non-aliased).  Ours has the same impossible pair at
  src/CScreenKeymaps.cpp:641/646, so the arm is dead in our build too.
- 0x6398CE: the fall-through jmp of the inlined pNameLabel->IsOver hit
  test (y in [top, top+height] but x right of the label).  Reachable in
  principle; a 460-set search plus 16 sets pinning the CPoint arg
  ('arg0.0'/'arg0.4', the only spellings for a 2-dword param) with
  x = 0x40000 (x_adj past every drawn right edge) and y rolled over
  0..0x400 and 0x1000 never landed y inside a drawn top/height window.
  One jmp, no logic of its own; left unchased.
"""
import world

CASE = world.case(0x639790, 420, 'CScreenKeymaps', 'CScreenKeymaps::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 429, 'set': {'OnLButtonDown#0.ret': 0, 'this.m_nPage': 0}},
    'draw-1': {'seed': 0, 'set': {'OnLButtonDown#0.ret': 0, 'this.m_nPage': 0}},
    'draw-2': {'seed': 27, 'set': {'OnLButtonDown#0.ret': 0, 'this.m_nPage': 1}},
    'draw-3': {'seed': 1, 'set': {'OnLButtonDown#0.ret': 0, 'this.m_nPage': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
