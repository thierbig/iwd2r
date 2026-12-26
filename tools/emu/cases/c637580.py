"""0x637580 CScreenJournal::ResetAnnotatePanel, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module (5 with --steer); they reach 50
of the 57 basic blocks of the original. 5 of the 7 unreached blocks are the
add esp continuations behind noreturn UtilAsserts: 0x637675, 0x637691,
0x6376AD, 0x6376C9 (per-button) and 0x63787B (default entry type). The
assert call blocks themselves are covered: the assert-* sets pin exactly one
GetControl pure tag to 0 so the matching UTIL_ASSERT at 0x637660 (pBtDone),
0x63767C (pBtCancel), 0x637698 (pBtDelete) or 0x6376B4 (pBtRevert) fires.

The other two, 0x63784A/0x637852 (entry type 2/4 with IsEntryChanged == 0),
are unreachable in this world: the plant gives entry i m_wType == i and
m_bChanged == i, so any type in {2,4} walks with IsEntryChanged != 0 (the
jne at 0x63787E exits). Their content, pBtRevert->SetEnabled(FALSE), is the
same call the case 0 tail at 0x6377D4 and the no-entry branch already
compare.

entrytype-3 walks the GetEntryType switch with entry type 3, which hits the
UTIL_ASSERT(FALSE) default at 0x637865 (FetchString 1645).

Switch shape checked against the jump table at 0x637894 in iwd2.exe:
[0x6377d4, 0x63781f, 0x637828, 0x637865, 0x637828] -- case 0 shares the
0x6377d4 tail (pBtRevert->SetEnabled(FALSE)) with the no-entry branch, and
case 1 falls through into case 2/4 exactly as our source's fallthrough does.
No difference found.
"""
import world

CASE = world.case(0x637580, 785, 'CScreenJournal', 'CScreenJournal::ResetAnnotatePanel')

SETS = {
    'draw-0': {'seed': 191},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 191, 'set': {
        'SetEnabled#1.ret': 1,
        'SetEnabled#2.ret': 11,
        'CUIControlButton->SetText#0.ret': 3,
    }},
    'draw-4': {'seed': 191, 'set': {'FetchString#3.ret': 3}},
    'assert-btdone': {'seed': 234, 'set': {
        'this.field_E9C': 5,
        'this+0x30.GetPanel(0x9).GetControl(0x1)': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'assert-btcancel': {'seed': 13, 'set': {
        'this.field_E9C': 2,
        'this+0x30.GetPanel(0x9).GetControl(0x2)': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'assert-btdelete': {'seed': 816, 'set': {
        'this.field_E9C': 0,
        'this+0x30.GetPanel(0x9).GetControl(0x4)': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'assert-btrevert': {'seed': 74, 'set': {
        'this.field_E9C': 3,
        'this+0x30.GetPanel(0x9).GetControl(0x3)': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'entrytype-3': {'seed': 0, 'set': {
        'this.field_E9C': 3,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}

def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
