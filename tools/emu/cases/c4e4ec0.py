"""0x4E4EC0 CUIControlScrollBar::OnLButtonUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 15
basic blocks of the original.
'click-in-rect' drives the IsOver hit arm: m_bActive (this+0x1e, exe
tests it at 0x4e4f08) = 1, the thumb rect m_ptOrigin/m_size at
exe offsets 0xe/0x12/0x16/0x1a (0,0,100,100) and pt (10,20) via the
POD CPoint cells arg0.0/arg0.4, so all four signed jl/jg compares
(0x4e4f16/0x4e4f21/0x4e4f2e/0x4e4f37) pass into the virtual
OnLButtonClick call [vtbl+0x68] at 0x4e4f39 (0x4E50B0, stubbed both
sides); field_146 = 0 keeps the capture arm out of the way.
"""
import world

CASE = world.case(0x4E4EC0, 147, 'CUIControlScrollBar', 'CUIControlScrollBar::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 128},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 5},
    'click-in-rect': {'seed': 0, 'set': {
        'this.field_146': 0,      # not captured -> first arm off
        'this.m_bActive': 1,      # +0x1e, exe tests it at 0x4e4f08
        'this.m_ptOrigin.0': 0,   # +0xe ptOrigin.x
        'this.m_ptOrigin.4': 0,   # +0x12 ptOrigin.y
        'this.m_size.0': 100,     # +0x16 size.cx
        'this.m_size.4': 100,     # +0x1a size.cy
        'arg0.0': 10,             # pt.x inside
        'arg0.4': 20,             # pt.y inside
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
