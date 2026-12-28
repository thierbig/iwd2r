"""0x63A640 CScreenKeymaps::CancelEngine, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 3 of the 4
basic blocks of the original.
'tail-null-data' hangs one empty node off the stack: the exe reads
m_pTail [this+0x456], takes the non-null arm and loads the node's
data at 0x63a64a, sees NULL and returns after one pass.  Ours
re-reads the list through GetTopPopup each pass, gets NULL at once
and returns without entering the loop; no writes either side.
The last miss 0x63a646 is the spin loop's own back-edge target
(jne 0x63a64f -> 0x63a646): a second pass only ever happens when
the frozen node's data was non-null, and nothing can clear it, so
the original spins there forever -- the FIXME'd infinite loop at
src/CScreenKeymaps.cpp:1175 -- and no terminating input can count
the block (mutants that unpin the data run out of instructions:
verdict NULL, no contract).
"""
import world

CASE = world.case(0x63A640, 18, 'CScreenKeymaps', 'CScreenKeymaps::CancelEngine')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
    'tail-null-data': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1,
                                          'this.m_lPopupStack.n0.data': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
