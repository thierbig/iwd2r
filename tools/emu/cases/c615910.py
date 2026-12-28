"""0x615910 CUIControlButtonCharGenBack::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets reaching 10 of the 11 basic blocks of the original.
deny-retry flips the first GetDeny result to SHARED(4) so the do-while
loop-back to 0x615924 is taken (then SUCCESS(0) on the second call).
0x61597F (clamp m_nCurrentStep to m_nFirstStep) is dead in the exe: the
entry guard is `jle` (skip when step <= first), so after the dec eax is
>= first and the `jge 0x615985` always skips the clamp -- no input can
drive it; ours keeps the matching defensive clamp.
"""
import world

CASE = world.case(0x615910, 169, 'CUIControlButtonCharGenBack', 'CUIControlButtonCharGenBack::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 8},
    'deny-retry': {'seed': 0, 'set': {'GetDeny#0.ret': 4, 'GetDeny#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
