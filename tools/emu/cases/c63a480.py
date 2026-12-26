"""0x63A480 CScreenKeymaps::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 18 of the 31
basic blocks of the original.
No set reaches the assertion at 0x63A536. No set reaches 0x63A4D1, 0x63A4E3,
0x63A4EA (CScreenKeymaps::DismissPopup), 0x63A4F1, 0x63A4F6
(CScreenKeymaps::DismissPopup), 0x63A4FD (CInfGame::sub_5A9830), 0x63A50F,
0x63A51F (CScreenKeymaps::UpdateMainPanel), 0x63A526, 0x63A533, 0x63A582
(CScreenKeymaps::SetKeymap).
"""
import world

CASE = world.case(0x63A480, 439, 'CScreenKeymaps', 'CScreenKeymaps::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 898, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': -1, 'arg0': 0}},
    'draw-1': {'seed': 0, 'set': {'arg0': 0, 'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': -1}},
    'draw-2': {'seed': 35, 'set': {'arg0': 0, 'this.m_nPage': 1, 'this.m_nSelectedKeymapIndex': -1}},
    'draw-3': {'seed': 1, 'set': {'arg0': 1, 'this.m_nPage': 1, 'this.m_nSelectedKeymapIndex': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
