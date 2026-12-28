"""0x4E22F0 CUIControlTextDisplay::AdjustScrollBar, in a made-up world (tools/emu/world.py).

6 sets reach all 14 basic blocks of the original. draw-5 pins
m_plstStrings.count = 0 (the old raw-cell pin this.m_plstStrings.0xc
was a silent no-op) so the exe's inlined CUIControlScrollBar::
AdjustScrollBar takes the count<=field_A6A else arm and the
count==0 zero-store path 0x4e2384 (store 0 into the scrollbar's
+0x144, InvalidateRect; 0x4e2392 is its pop ebx). The exe inlines the
callee; ours calls CUIControlScrollBar::AdjustScrollBar out-of-line,
so the case stubs the scrollbar's InvalidateRect and compares the
scrollbar state. Side-by-side read: exe [ctrl+0x146] hidden-test,
signed low-word math, min-clamp on the >A6A arm all match ours.
"""
import world

CASE = world.case(0x4E22F0, 167, 'CUIControlTextDisplay', 'CUIControlTextDisplay::AdjustScrollBar')

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 765, 'set': {'this.field_A6A': 3}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 765},
    'draw-4': {'seed': 15},
    'draw-5': {'seed': 765, 'set': {
        'CUIControlScrollBar->InvalidateRect#0.ret': 0,
        'this.m_plstStrings.count': 0,
        'this.field_5A': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
