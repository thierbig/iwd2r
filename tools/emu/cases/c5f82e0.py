"""0x5F82E0 CUIControlScrollBarCharacterSkills::InvalidateItems, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 14 of the 16
basic blocks of the original.
'chitin-null' fires the line-18318 assertion at 0x5f830c (chitin's
m_pEngineCharacter planted to 0); 'deny-shared-retry' makes the first
GetDeny return SHARED, so both sides take the retry je 0x5f8383 and
call GetDeny a second time before SUCCESS.  The two misses:
0x5f8321 the add esp,0x10 tail just after the UtilAssert call 0x780c00
(UtilAssert never returns, so no input reaches it), and 0x5f8356 the
loop head: unicorn does translate it as mid-block of the TB that
starts at 0x5f8350 (Lock's return) and the taken je lands on it
without unicorn ever reporting a block start there (the same blind
spot was proven for the identical twin 0x5F6CA0), so the block counter
cannot credit it although the second GetDeny call proves execution
passes through.
"""
import world

CASE = world.case(0x5F82E0, 279, 'CUIControlScrollBarCharacterSkills', 'CUIControlScrollBarCharacterSkills::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'chitin-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
    'deny-shared-retry': {'seed': 3, 'set': {'GetDeny#0.rets': [4, 0]}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
