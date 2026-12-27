"""0x636AA0 CScreenJournal::UpdateMainPanel, in a made-up world (tools/emu/world.py).

7 sets (3 search draws + 4 assert sets); they reach 36 of the 41
basic blocks of the original, all EQUAL (3 EQUAL(assert)).
panel-null fires 0x636AD9 (assert 1101, GetPanel(2) NULL), ctl5-null
0x636BC4 (assert 1127, GetControl(5) NULL) and ctl1-null 0x636CC9
(assert 1140, GetControl(1) NULL), all via the embedded manager at
this+0x30. The 5 misses: 0x636AEE/0x636B6D/0x636BD9/0x636CDE are
add-esp,0x10 tails behind the noreturn UtilAssert 0x780C00 (the first
behind the now-fired 0x636AD9); 0x636B58 is assert 1117 on the stub
draw of CRuleTables::GetChapterText -- its return is pinned by call
tag, and no key spelling (receiver/arg display) could be derived, so
it stays unreached.

Without the fix (commit 250b5cc7e) the sets draw-0, draw-1 differ.
"""
import world

CASE = world.case(0x636AA0, 658, 'CScreenJournal', 'CScreenJournal::UpdateMainPanel',
                  pure=('CRuleTables::GetChapterText',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x2)': 0}},
    'ctl5-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x5)': 0}},
    'ctl1-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x1)': 0}},
    'chap-null': {'seed': 0, 'set': {'this.field_442': 0x2A,
                                     'chitin.m_pObjectGame.GetChapterText(&stack,0x2a)': 0,
                                     'chitin.m_pObjectGame.GetChapterText(&stack)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
