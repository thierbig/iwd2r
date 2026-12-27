"""0x636AA0 CScreenJournal::UpdateMainPanel, in a made-up world (tools/emu/world.py).

8 sets (3 search draws + 5 assert sets); they reach 37 of the 41
basic blocks of the original, all EQUAL (4 EQUAL(assert)).
panel-null fires 0x636AD9 (assert 1101, GetPanel(2) NULL), ctl5-null
0x636BC4 (assert 1127, GetControl(5) NULL), ctl1-null 0x636CC9
(assert 1140, GetControl(1) NULL), all via the embedded manager at
this+0x30, and chap-null fires 0x636B58 (assert 1117, GetChapterText
NULL). The pure pin key is the call tag as the emulator spells it:
the const CResRef& argument renders as the resref contents
b'CHAPTERS' (not &stack) and the chapter byte rides along; the
member plant needs the PDB name this.m_nChapter (this.field_442 is
a silent no-op). chap-empty pins the drawn list's count to 0 so the
exe's jle at 0x636B75 and ours' GetCount() > 0 guard both skip the
FetchString/assign and fall to the virtual delete. The 4 misses:
0x636AEE/0x636B6D/0x636BD9/0x636CDE are add-esp,0x10 tails behind
the noreturn UtilAssert 0x780C00 (the first behind the now-fired
0x636AD9, the second behind the now-fired 0x636B58).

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
    'chap-null': {'seed': 0, 'set': {'this.m_nChapter': 0x2A,
                                     "chitin.m_pObjectGame.GetChapterText(b'CHAPTERS',0x2a)": 0}},
    'chap-empty': {'seed': 3, 'set': {'this.m_nChapter': 0x2A,
                                      "chitin.m_pObjectGame.GetChapterText(b'CHAPTERS',0x2a).count": 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
