"""0x639790 CScreenKeymaps::OnLButtonDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 27 of the 33
basic blocks of the original.
No set reaches 0x639815 (CUIPanel::GetControl), 0x639822
(CUIPanel::GetControl), 0x639838 (CUIControlLabel::SetForegroundColor),
0x639846 (CUIControlLabel::SetForegroundColor), 0x639852
(CScreenKeymaps::SelectKeymap), 0x6398CE.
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
