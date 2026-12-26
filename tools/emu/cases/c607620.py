"""0x607620 CScreenCreateChar::OnMouseMove, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 39 of the 43
basic blocks of the original.
No set reaches 0x607692 (CUIPanel::GetControl), 0x60769B, 0x60778E
(CUIPanel::GetControl), 0x607797.
"""
import world

CASE = world.case(0x607620, 435, 'CScreenCreateChar', 'CScreenCreateChar::OnMouseMove')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this+0x30.GetPanel(0xf).m_bActive': 0}},
    'draw-1': {'seed': 15},
    'draw-2': {'seed': 489},
    'draw-3': {'seed': 329},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 4},
    'draw-6': {'seed': 7},
    'draw-7': {'seed': 10},
    'draw-8': {'seed': 22},
    'draw-9': {'seed': 0, 'set': {'OnMouseMove#0.ret': 3, 'this+0x30.GetPanel(0xf).m_bActive': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
