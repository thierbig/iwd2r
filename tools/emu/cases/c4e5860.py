"""0x4E5860 CUIControlScrollBar::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 19
basic blocks of the original.
up-isp-fail pins CUIControlButtonScrollBar->IsOverPixel#0.ret to 0 (seed 11,
whose plant passes the scroll-up rect) so je 0x4e58c8 is TAKEN: the
scroll-up button's rect IsOver (4 inline compares 0x4e589f..0x4e58ba)
passed but IsOverPixel (vtable slot +8, call 0x4e58c3) returned FALSE, so
0x4E58E1 (reload pt from [esp+0x10]/[esp+0x14]) counts as a TB start and
the run continues into the scroll-down rect test 0x4e58e9.  The rect-fail
arms jump straight to 0x4e58e9 and skip the reload, which is why the
block was fallthrough-invisible to the seeds.  Ours joins both paths the
same way (CUIControlScrollBar.cpp:494, statements identical).

Without the fix (commit 4ead63f6e) the sets draw-2, draw-3, draw-4 differ.
"""
import world

CASE = world.case(0x4E5860, 234, 'CUIControlScrollBar', 'CUIControlScrollBar::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 640},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
    'up-isp-fail': {'seed': 11, 'set': {'CUIControlButtonScrollBar->IsOverPixel#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
