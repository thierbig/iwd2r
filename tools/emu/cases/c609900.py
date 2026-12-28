"""0x609900 CScreenCreateChar::ResetNamePanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 16
basic blocks of the original.

edit-null pins the CUIPanel::GetControl(2) PURE lookup to 0 so the
pEdit != NULL assert at 0x60999c fires on both sides (push 0x8c1 =
2241, ours' comment) -- a plain seed's GetControl answer is never
NULL, so the je 0x6099a arm stayed dark. Note the pin key is the
PURE tag 'arg0.GetControl(0x2)', not a 'GetControl#0.ret' stub key:
pure lookups are answered from sh.set by tag and a .ret pin is a
silent no-op here. The 16th block, 0x6099b1, is the dead
add esp,0x10 behind the noreturn UtilAssert 0x780c00, structurally
dark.
"""
import world

CASE = world.case(0x609900, 272, 'CScreenCreateChar', 'CScreenCreateChar::ResetNamePanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'edit-null': {'seed': 0, 'set': {'arg0.GetControl(0x2)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
