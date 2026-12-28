"""0x6228A0 CUIControlButtonCharGenBiographyRevert::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets; they reach 27 of the 28 basic blocks of the original.
null-engine pins chitin.m_pEngineCreateChar to 0 so the
pCreateChar != NULL assert at 0x6228CC fires both sides (exe id
0x4236 line 16950, ours its own id, EQUAL(assert)). deny-retry flips
the first GetDeny result to SHARED(4) so the do-while loop-back to
0x6228FD is taken (then SUCCESS(0) on the second call; both lanes:
Remove, 2 GetDeny calls, ResetBiography (m_biography -> 4), SetText,
SetCapture(pEdit, KEYBOARD)). 0x6228E1 stays unreached: dead add
esp,0x10 behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x6228A0, 537, 'CUIControlButtonCharGenBiographyRevert', 'CUIControlButtonCharGenBiographyRevert::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 10},
    'draw-2': {'seed': 12},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
    'deny-retry': {'seed': 0, 'set': {'GetDeny#0.ret': 4, 'GetDeny#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
