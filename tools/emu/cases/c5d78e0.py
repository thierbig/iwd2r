"""0x5D78E0 CScreenCharacter::OnPortraitLClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
0x5D7947 is dead in the original itself: the loop-head `cmp di,0x6` at
0x5D7941 runs once with di==0 and always jumps to the body, the back edge
0x5D797B re-enters the body directly, and the exit test lives in the tail
(0x5D7977), so the ds:0x851878 arm has no entering edge.  0x5D795B is
entered by fallthrough from the body's TB, so the block counter never
counts it, but the call trace proves it runs: UpdateDemandCharacters fires
at indices 0, 1 and 2, and draw-0 takes its equal arm at index 2.
"""
import world

CASE = world.case(0x5D78E0, 202, 'CScreenCharacter', 'CScreenCharacter::OnPortraitLClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 0, 'set': {'arg0': 5, 'chitin.m_pObjectGame.m_nCharacters': 6}},
    'draw-4': {'seed': 0, 'set': {'arg0': 2, 'chitin.m_pObjectGame.m_nCharacters': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
