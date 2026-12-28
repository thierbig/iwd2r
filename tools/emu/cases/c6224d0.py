"""0x6224D0 CUIControlButtonCharGenBiography::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets; they reach 12 of the 13 basic blocks of the original.
null-engine pins chitin.m_pEngineCreateChar to 0 so the combined
pGame/pCreateChar assert at 0x6224FB fires both sides (exe id 0x41c5
line 16837, ours its own id, EQUAL(assert)). deny-retry flips the first
GetDeny result to SHARED(4) so the do-while loop-back to 0x62251A is
taken (then SUCCESS(0) on the second call). 0x622511 stays unreached:
dead add esp,0x10 behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x6224D0, 169, 'CUIControlButtonCharGenBiography', 'CUIControlButtonCharGenBiography::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 7},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
    'deny-retry': {'seed': 0, 'set': {'GetDeny#0.ret': 4, 'GetDeny#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
