"""0x4E4000 CUIControlLabel::CUIControlLabel, in a made-up world (tools/emu/world.py).

1 sets, found by the search in that module; they reach 7 of the 37
basic blocks of the original.
No set reaches the assertions at 0x4E407E, 0x4E41BC. No set reaches 0x4E40BE
(CResRef::CResRef), 0x4E40C8 (CVidFont::SetResRef), 0x4E40E2, 0x4E40E8
(CVidFont::SetColor), 0x4E40F9 (CVidFont::GetFontHeight), 0x4E4102, 0x4E4120,
0x4E412A (CTlkTable::Fetch), 0x4E4144 (CVidFont::GetFontHeight), 0x4E414D,
0x4E4157, 0x4E415A, 0x4E417C, 0x4E418F and 11 further blocks.
Every set stops at one of the original's own assertions, after the base
constructor. A label whose text is split differs on purpose: ours splits into a
new array under a lock and swaps it in, the original into the member.
The set differs without the fix: the timer flag of the base constructor.
"""
import world

CASE = world.case(0x4E4000, 637, 'CUIControlLabel', 'CUIControlLabel::CUIControlLabel')

SETS = {
    'draw-0': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
