"""0x5D7F70 CScreenCharacter::UpdateCustomPortraitsPanel, in a made-up world (tools/emu/world.py).

8 sets, the five search draws plus three hand sets; they reach 34 of the 40
basic blocks of the original.  The search never NULLs a pointer, so its draws
always walk the happy path.  p-game-null sets chitin.m_pObjectGame to 0 so the
pGame assert at 0x5D7FD0 (line 2015) fires; portrait-small-null and
portrait-large-null answer `this+0x30.GetPanel(0x13).GetControl(0x1)` /
`...GetControl(0x0)` with 0 so the pPortrait asserts at 0x5D7FF9 (line 2019)
and 0x5D80A2 (line 2032) fire — each answer is only used after its assert
(SetPortrait/UpdateLabel), so nothing dangles.
Still unreached: the FindIndex-pos asserts at 0x5D804B (line 2024) and
0x5D80F4 (line 2037) already fire in search draws, but their `add esp,0x10`
continuations 0x5D8050/0x5D80F9 — like the tails 0x5D7FE5/0x5D800E/0x5D80B7
behind the other UtilAssert 0x780C00 calls — can never run.  0x5D816E, the
epilogue chunk after the CString dtor call 0x7FCC1A@0x5D8167, is never
recorded either although every draw completes the function (s_dtor in every
stream): the tracer starts that epilogue at 0x5D816C, so 0x5D816E is only its
middle.
"""
import world

CASE = world.case(0x5D7F70, 529, 'CScreenCharacter', 'CScreenCharacter::UpdateCustomPortraitsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 8},
    'p-game-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'portrait-small-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x13).GetControl(0x1)': 0}},
    'portrait-large-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x13).GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
