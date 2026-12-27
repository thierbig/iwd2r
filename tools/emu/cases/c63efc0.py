"""0x63EFC0 CUIControlButtonLoadPortrait::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original. The two misses are the assert at 0x63f06f
(noreturn UtilAssert 0x780c00 when the screen-manager slot at
ds:0x8cf6dc+0x1c70 is NULL) and its dead `add esp,0x10` tail 0x63f084.

The first search of the deeper sets DIFFed on every run past the early
guards: the exe passes the clip rect to CScreenLoad::DrawPortrait by
value (callee 0x63d720 pops 0x1c, caller copies it at 0x63f0e4) while
ours passed const CRect& — fixed in src (1ee64817b, both DrawPortrait
siblings), after which all sets run EQUAL.
"""
import world

CASE = world.case(0x63EFC0, 387, 'CUIControlButtonLoadPortrait', 'CUIControlButtonLoadPortrait::Render')

SETS = {
    'draw-0': {'seed': 1, 'fix': {}},
    'draw-1': {'seed': 2, 'fix': {}},
    'draw-2': {'seed': 0, 'fix': {}},
    'draw-3': {'seed': 4, 'fix': {}},
    'draw-4': {'seed': 1, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-5': {'seed': 3, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
