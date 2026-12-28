"""0x61A630 CUIControlScrollBarCharGenSkills::InvalidateItems, in a made-up world (tools/emu/world.py).

5 sets; they reach 15 of the 16 basic blocks of the original.
'null-engine' plants chitin.m_pEngineCreateChar = 0 so the
pCreateChar != NULL assert at 0x61A65C fires on both sides (orig
UtilAssert id 0x2cb5 = __LINE__ 11445; ours its own id; both lanes
end ('assert',) and compare EQUAL(assert)).  'loop' scripts
GetDeny#0.ret SHARED(4) -> GetDeny#1.ret SUCCESS(0) so the do-while
retry `je 0x61a6a6` is taken for real and both lanes make two
GetDeny 0x599c70 calls before the UpdatePopupPanel 0x60ceb0 +
ReleaseDeny 0x59a010 success arm and the converging CSingleLock
Unlocks 0x7e6cf7.  No set reaches 0x61a671, the dead
`add esp,0x10` behind the noreturn UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x61A630, 279, 'CUIControlScrollBarCharGenSkills', 'CUIControlScrollBarCharGenSkills::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'loop': {'seed': 0, 'set': {'GetDeny#0.ret': 4, 'GetDeny#1.ret': 0}},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
