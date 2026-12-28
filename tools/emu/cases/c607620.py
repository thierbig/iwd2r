"""0x607620 CScreenCreateChar::OnMouseMove, in a made-up world (tools/emu/world.py).

13 sets: 10 found by the search in that module, plus three hover sets that
drive each panel's in-bounds arm by pinning the panel active, both the panel
and its hit-test control at a known rect, and the mouse point inside it
(20,20 in control rect (10,10)+(20,20)).  They reach all 43 basic blocks of
the original.  The in-bounds arms are OnMouseMove's own: 0x607687/0x607692/
0x60769b push 9 -> GetControl(9) for panel 15, 0x607711/0x60771a push 5 for
panel 20, 0x60778e/0x607797 push 0x5b for panel 55 (the old note mislabeled
0x607692/0x60778E as CUIPanel::GetControl internals).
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
    'hover-15': {'seed': 0, 'set': {
        'arg0.0': 20, 'arg0.4': 20,
        'this+0x30.GetPanel(0xf).m_bActive': 1,
        'this+0x30.GetPanel(0xf).m_ptOrigin.0': 0, 'this+0x30.GetPanel(0xf).m_ptOrigin.4': 0,
        'this+0x30.GetPanel(0xf).GetControl(0x8).m_ptOrigin.0': 10,
        'this+0x30.GetPanel(0xf).GetControl(0x8).m_ptOrigin.4': 10,
        'this+0x30.GetPanel(0xf).GetControl(0x8).m_size.0': 20,
        'this+0x30.GetPanel(0xf).GetControl(0x8).m_size.4': 20}},
    'hover-20': {'seed': 0, 'set': {
        'arg0.0': 20, 'arg0.4': 20,
        'this+0x30.GetPanel(0xf).m_bActive': 0,
        'this+0x30.GetPanel(0x14).m_bActive': 1,
        'this+0x30.GetPanel(0x14).m_ptOrigin.0': 0, 'this+0x30.GetPanel(0x14).m_ptOrigin.4': 0,
        'this+0x30.GetPanel(0x14).GetControl(0x4).m_ptOrigin.0': 10,
        'this+0x30.GetPanel(0x14).GetControl(0x4).m_ptOrigin.4': 10,
        'this+0x30.GetPanel(0x14).GetControl(0x4).m_size.0': 20,
        'this+0x30.GetPanel(0x14).GetControl(0x4).m_size.4': 20}},
    'hover-55': {'seed': 0, 'set': {
        'arg0.0': 20, 'arg0.4': 20,
        'this+0x30.GetPanel(0xf).m_bActive': 0,
        'this+0x30.GetPanel(0x14).m_bActive': 0,
        'this+0x30.GetPanel(0x37).m_bActive': 1,
        'this+0x30.GetPanel(0x37).m_ptOrigin.0': 0, 'this+0x30.GetPanel(0x37).m_ptOrigin.4': 0,
        'this+0x30.GetPanel(0x37).GetControl(0x5c).m_ptOrigin.0': 10,
        'this+0x30.GetPanel(0x37).GetControl(0x5c).m_ptOrigin.4': 10,
        'this+0x30.GetPanel(0x37).GetControl(0x5c).m_size.0': 20,
        'this+0x30.GetPanel(0x37).GetControl(0x5c).m_size.4': 20}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
