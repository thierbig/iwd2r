"""0x676300 CScreenStore::UpdateBuyDrinksPanel, in a made-up world (tools/emu/world.py).

5 sets: 3 draws found by the search plus 2 assert arms at the end.

The two assert arms (0x6764e2 line 3289, 0x67650a line 10015) are the
NULL checks after the two GetControl(5) / m_pEngineStore loads at the
end of the function: planting the NULL in the 'set' fires UtilAssert on
both sides (exe line ids 0xcd9 / 0x271f; ours asserts carry the same
// __LINE__: comments).

Still unreached: 0x676530/0x676545, the m_pObjectGame NULL check (line
10017) and its tail.  Dead by construction: both sides deref
[pGame+0x4238] unconditionally at the top of the function (exe
0x676352), so with m_pObjectGame = 0 the machines crash there, before
any NULL check could run.  The add esp,0x10 tails 0x6764f7/0x67651f/
0x676545 fall through the noreturn UtilAssert and never execute.
"""
import world

CASE = world.case(0x676300, 649, 'CScreenStore', 'CScreenStore::UpdateBuyDrinksPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 367},
    'draw-2': {'seed': 656},
    'getctrl-null': {'seed': 0,
                     'set': {'this.m_pMainPanel.GetControl(0x5)': 0}},
    'engine-null': {'seed': 0,
                    'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
