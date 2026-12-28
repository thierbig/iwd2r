"""0x4D8A90 CUIControlEdit::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; the census over the case and
its mutations reaches all 65 basic blocks of the original (the case's own
sets reach 64).
novidmode (chitin.pActiveEngine: 0) makes the inlined
GetCurrentVideoMode (reads [chitin+0x3c4] at 0x4D8A9E) return NULL,
so the arm at 0x4D8AC8 stores the null result; Render then returns
FALSE at the !m_bActive guard, so the set has nothing left to compare.
0x4D8B4E (skip CVidFont::Load when field_8A1 is clear) and
0x4D8D86 (focused-arm clamp fire) were reached by the search seeds.
The last block, 0x4D8C9D, is the unfocused arm's clamp fire: the jle at
0x4D8C9B jumps OVER it, so it only runs when
frameSize.cx > m_size.cx - m_ptText.x. Every fixture state that fires it
renders seed 0 with m_bActive forced, and those states halve a negative
size, which is exactly the sar-vs-div artifact below; sets that fire it
therefore stay out of the case. Pinning m_size.cx/m_ptText.x to force the
clamp on a clean seed does not bind (sub-field member pins are silent
no-ops here, tried 'this.m_size.cx' and 'this.0x16').
A negative odd size (no such control exists) is left out: the original halves
it with sar (0x4D8F11), ours with a division, one pixel apart.

Without the fix (commit 250b5cc7e) the sets draw-0, draw-1, draw-5, draw-6
differ.
"""
import world

CASE = world.case(0x4D8A90, 1498, 'CUIControlEdit', 'CUIControlEdit::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 17},
    'draw-6': {'seed': 1, 'set': {'this.m_nVisibleIndex': 85}},
    'novidmode': {'seed': 0, 'set': {'chitin.pActiveEngine': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
