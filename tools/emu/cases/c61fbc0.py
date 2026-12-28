"""0x61FBC0 CUIControlScrollBarCharGenHatedRace::InvalidateItems, in a made-up world (tools/emu/world.py).

5 sets; they reach 15 of the 16 basic blocks of the original.
null-engine pins chitin.m_pEngineCreateChar to 0 so the
pCreateChar != NULL assert at 0x61FBEC fires both sides (exe id
0x3c2c line 15404, ours its own id, EQUAL(assert)). deny-retry flips
the first GetDeny result to SHARED(4) so the do-while loop-back to
0x61FC36 is taken (then SUCCESS(0) on the second call; both lanes:
2 GetDeny calls, UpdatePopupPanel(m_pPanel->m_nID 0x36, pSprite),
ReleaseDeny). 0x61FC01 stays unreached: dead add esp,0x10 behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x61FBC0, 279, 'CUIControlScrollBarCharGenHatedRace', 'CUIControlScrollBarCharGenHatedRace::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
    'deny-retry': {'seed': 0, 'set': {'GetDeny#0.ret': 4, 'GetDeny#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
