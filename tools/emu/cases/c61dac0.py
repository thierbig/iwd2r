"""0x61DAC0 CUIControlButtonCharGenHairSkinAppearance::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 48 of the 87
basic blocks of the original. draw-0 pins GetShare#0.ret=5 (DENIED) so the
retry loop runs (backedge 0x61DC55) before the second call succeeds;
draw-7 pins GetShare#0.ret=3 (BAD_INDEX) so the rc-fail cleanup arm
0x61DCD1 runs and the fn returns 0 unrendered. Missed lists count
BRANCH-TARGET block starts, not call sites: the other sets DO run the full
middle (GetShare, IntersectRect, new CGameArea, CGameArea ctor,
CalculateFxRect, 13-arg Render, dtor, delete, ReleaseShare). Truly
unreached: dead inlined ~CVidCell branches (vcAppearance never loads a res
here), SHARED-arm blocks 0x61DC97-0x61DCCC, double-size arm 0x61DDD4,
vidmode-NULL arm 0x61DDFD, nCounter parity arm 0x61DE36+, 3 exe-only
asserts 2113/2071/2106.
"""
import world

CASE = world.case(0x61DAC0, 1467, 'CUIControlButtonCharGenHairSkinAppearance', 'CUIControlButtonCharGenHairSkinAppearance::Render')

SETS = {
    'draw-0': {'seed': 1, 'set': {'GetShare#0.ret': 5}, 'fix': {}},
    'draw-1': {'seed': 0, 'fix': {}},
    'draw-2': {'seed': 2, 'fix': {}},
    'draw-3': {'seed': 1, 'fix': {}},
    'draw-4': {'seed': 4, 'fix': {}},
    'draw-5': {'seed': 3, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 5, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # GetShare#0.ret=3 (BAD_INDEX): first call fails the retry loop outright,
    # so the rc-fail cleanup arm 0x61DCD1 runs and the fn returns 0 unrendered.
    'draw-7': {'seed': 1, 'set': {'GetShare#0.ret': 3}, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
