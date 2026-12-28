"""0x6550E0 CScreenOptions::ResetPopupPanel, in a made-up world (tools/emu/world.py).

16 sets; together they reach 14 of the 15 basic blocks of the original.
Seven sets from the search: ids 3, 6, 7, 9, one outside the switch, and
id 7 with a panel whose own id is 48 (UpdateHelp then gets 48, not 7:
the id is read from the panel, 0x65511F).  Nine are written by hand, one
panel id each:
- 'id4', 'id5', 'id50': ResetErrorPanel, like id 3.
- 'id8', 'id10', 'id12': UpdateHelp with (40, 18042), (15, 18044) and
  (16, 18041); the search's sets had (33, 18038), (14, 18040), (28, 18043).
- 'id13': nothing is done; the function returns at once.
- 'id11': between the ids the switch knows; assertion (line 1443).
- 'id-large': 0xFFFFFFFF, the compare is unsigned; the same assertion.
What is left is the 'add esp' tail behind the assertion, which never runs.

Read side by side, the original does what ours does: GetPanel(nID) on the
screen's manager (this + 0x30); nID - 3 is compared unsigned with 47; a
byte table at 0x6551BC picks one of nine targets (0x655198): ids 3, 4, 5
and 50 ResetErrorPanel(pPanel); 6, 7, 8, 9, 10 and 12 call UpdateHelp
with the panel's own id and the pairs above; 13 returns; all others
assert.  The original calls UpdateHelp on
g_pBaldurChitin->m_pEngineOptions (0x655124), ours on *this: the same
object, there is one options screen (the world plants it so).

Not tested: what ResetErrorPanel and UpdateHelp do (stubbed; the row of
0x657360 is UpdateHelp's own case).
"""
import world

CASE = world.case(0x6550E0, 181, 'CScreenOptions', 'CScreenOptions::ResetPopupPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'arg0': 3}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 0, 'set': {'UpdateHelp#0.ret': 46}},
    'draw-6': {'seed': 0, 'set': {'this+0x30.GetPanel(0x7).m_nID': 48}},
    'id4': {'seed': 0, 'set': {'arg0': 4}},
    'id5': {'seed': 0, 'set': {'arg0': 5}},
    'id50': {'seed': 0, 'set': {'arg0': 50}},
    'id8': {'seed': 0, 'set': {'arg0': 8}},
    'id10': {'seed': 0, 'set': {'arg0': 10}},
    'id12': {'seed': 0, 'set': {'arg0': 12}},
    'id13': {'seed': 0, 'set': {'arg0': 13}},
    'id11': {'seed': 0, 'set': {'arg0': 11}},
    'id-large': {'seed': 0, 'set': {'arg0': 0xFFFFFFFF}},  # lint: ok
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
