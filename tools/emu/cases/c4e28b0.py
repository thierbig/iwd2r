"""0x4E28B0 CUIControlTextDisplay::OnPageDown, in a made-up world (tools/emu/world.py).

8 sets: seven found by the search in that module plus clamp-1 below; they
reach 22 of the 22 basic blocks of the original.
clamp-1 drives the min() clamp 0x4E299A inside the inlined
CUIControlScrollBar::AdjustScrollBar tail: the scroll bar's travel
field_142 is pinned negative (-10) while the page does not move
(field_5A = 0, nLines = 0 < field_A6A = 2 leaves field_5A unchanged), so
the quotient field_142*field_5A/(count-field_A6A) = 0 compares greater
than field_142 = -10 and the jge at 0x4E2998 falls into the clamp
(eax = field_142 stored at +0x144). With non-negative values the clamp
is dead here: the page body pre-clamps field_5A to count-field_A6A, so
the quotient never exceeds a positive field_142.
"""
import world

CASE = world.case(0x4E28B0, 327, 'CUIControlTextDisplay', 'CUIControlTextDisplay::OnPageDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-1': {'seed': 9, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-2': {'seed': 36, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-3': {'seed': 6, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-4': {'seed': 18, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-5': {'seed': 26, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'draw-6': {'seed': 29, 'set': {'GetControl():type': 'CUIControlScrollBar*'}},
    'clamp-1': {'seed': 9, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.m_nScrollBarID': 1,
        'this.m_plstStrings.count': 4,
        'this.field_A6A': 2,
        'this.field_5A': 0,
        'arg0': 0,
        'this.m_pPanel.GetControl(0x1).field_142': -10,
        'this.m_pPanel.GetControl(0x1).field_146': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
