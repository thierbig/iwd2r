"""0x5D4E10 CUIControlTextDisplayChapter::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
'pchapter-null' plants chitin.m_pEngineChapter = 0 and drives the
pChapter-null assert at 0x5D4E26 (both sides terminate in assert()); the
last miss is the dead `add esp,0x10` tail 0x5D4E3B behind the noreturn
UtilAssert 0x780C00.

Without the fix (commit c3e580207) the sets draw-0, draw-1, draw-4, draw-5
differ.
"""
import world

CASE = world.case(0x5D4E10, 286, 'CUIControlTextDisplayChapter', 'CUIControlTextDisplayChapter::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 1, 'set': {'chitin.m_pEngineChapter.m_nLineDelay': 1000}},
    'draw-1': {'seed': 2, 'set': {'chitin.m_pEngineChapter.m_nLineDelay': 1000}},
    'draw-2': {'seed': 3, 'set': {'chitin.m_pEngineChapter.m_nLineDelay': 2500}},
    'draw-3': {'seed': 2, 'set': {'chitin.m_pEngineChapter.m_nLineDelay': 1000, 'this.m_posTopString': 0}},
    'draw-4': {'seed': 6, 'set': {'chitin.m_pEngineChapter.m_nLineDelay': 2500}},
    'draw-5': {'seed': 10, 'set': {'chitin.m_pEngineChapter.m_nLineDelay': 1}},
    'pchapter-null': {'seed': 1, 'set': {'chitin.m_pEngineChapter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
