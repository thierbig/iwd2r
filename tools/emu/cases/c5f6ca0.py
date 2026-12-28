"""0x5F6CA0 CUIControlScrollBarCharacterFeats::InvalidateItems, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 14 of the 16
basic blocks of the original.
'chitin-null' fires the line-17235 assertion at 0x5f6ccc (chitin's
m_pEngineCharacter planted to 0); 'deny-shared-retry' makes the first
GetDeny return SHARED, so both sides take the retry je 0x5f6d43 and
call GetDeny a second time before SUCCESS (the --one call log shows
two GetDeny calls on each side).  The two misses:
0x5f6ce1 the add esp,0x10 tail just after the UtilAssert call 0x780c00
(UtilAssert never returns, so no input reaches it), and 0x5f6d16 the
loop head: unicorn does translate it as mid-block of the TB that
starts at 0x5f6d10 (Lock's return) and the taken je 0x5f6d43 lands on
it without unicorn ever reporting a block start there (a hook without
a begin/end range was tried too), so the block counter cannot credit
it although the second GetDeny call proves execution passes through.
"""
import world

CASE = world.case(0x5F6CA0, 279, 'CUIControlScrollBarCharacterFeats', 'CUIControlScrollBarCharacterFeats::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'chitin-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
    'deny-shared-retry': {'seed': 3, 'set': {'GetDeny#0.rets': [4, 0]}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
