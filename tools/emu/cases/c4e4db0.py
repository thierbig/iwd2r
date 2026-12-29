"""0x4E4DB0 CUIControlScrollBar::OnLButtonDown, in a made-up world (tools/emu/world.py).

8 sets; they reach 25 of the 25 basic blocks of the original.
up-isp-fail pins CUIControlButtonScrollBar->IsOverPixel#0.ret to 0 (seed 15,
whose plant passes the scroll-up rect) so je 0x4e4dfd is TAKEN: the
scroll-up button's rect IsOver (4 inline compares 0x4e4dc9..0x4e4def,
same inline convenience as 0x4E5860) passed but IsOverPixel (vtable
slot +8, call 0x4e4df8) returned FALSE, so the target 0x4E4E20 (reload
ebx=pt.y / edx=pt.x for the scroll-down rect test) counts as a TB start.
The rect-fail arms jump straight to 0x4e4e2e and skip it, which is why
the seeds never counted it.  Ours joins both paths the same way
(CUIControlScrollBar.cpp:174, IsOver is the same inline convenience).
"""
import world

CASE = world.case(0x4E4DB0, 265, 'CUIControlScrollBar', 'CUIControlScrollBar::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 12},
    'draw-2': {'seed': 15},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 5},
    'up-isp-fail': {'seed': 15, 'set': {'CUIControlButtonScrollBar->IsOverPixel#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
