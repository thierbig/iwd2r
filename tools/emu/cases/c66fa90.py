"""0x66FA90 CScreenStart::EnableMainPanel, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search in that module and 1 written by hand; together
they reach 16 of the 17 basic blocks of the original.

Read against the listing: GetPanel(0) 0x66FA9D, assert 0x4F9 (line 1273),
SetEnabled 0x4D29D0, then SCREENWIDTH / (field_4A28 != 0 ? 2 : 1) (idiv at
0x66FAEC) compared with 800 (0x66FAF7): the four border panels -5..-2 follow
only when it is not 800, and PlayGUISound(RESREF_SOUND_WINDOWCLOSE) 0x4281B0
only when bEnabled is set (0x66FB3F). The three seeds cover both sides of the
compare and of the test. panel-null-1273 (hand): GetPanel(0) answers NULL, the
assert fires on both sides.
iwd2r: the original calls SetEnabled on the border panels without a NULL
check (0x66FB07, 0x66FB18, 0x66FB29, 0x66FB3A); ours keeps them and guards them
(the panels are absent where the margin is zero), so the guarded calls are
single-sided in our set.
No set reaches 0x66FABD: the stack repair behind the assert, which does not
return.
"""
import world

CASE = world.case(0x66FA90, 198, 'CScreenStart', 'CScreenStart::EnableMainPanel')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 13},
    'panel-null-1273': {'seed': 2, 'set': {'this+0x30.GetPanel(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
