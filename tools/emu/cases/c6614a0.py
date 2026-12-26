"""0x6614A0 CScreenSinglePlayer::SummonPopup (docstring numbers below are the
verified in-place run; see report line 18).

Exe shape (0x6614A0-0x66161E, 382 bytes):
  0x6614A3 close the current popup (this+0x44) via its [vtbl+0xc]; 0x6614BC
  m_lPopupStack empty (this+0x448) -> create 0x661CC0, jmp 0x66152C;
  0x6614D4 head = [[esi+0x444]+8]; head==0 -> UTIL_ASSERT(1275) 0x6614E1;
  0x6614F9 GetPanel(0x4D4000, head.m_nID=[edi+0x20]) -> null -> UTIL_ASSERT(1093)
  0x66150B; 0x661523 CUIPanel::SetEnabled(0) on it; 0x66152C GetPanel(arg0) ->
  null -> UTIL_ASSERT(1281) 0x661541; 0x661559 m_stPopupTitle operator=;
  0x66156B ResetPopupPanel(0x6612D0, m_nID); 0x661570 GetPanel(m_nID) -> ebx,
  SetActive(1) 0x4D3980 / SetInactiveRender(1) 0x4D29A0 / InvalidateRect(0)
  0x4D3810 (NO null test); 0x66159F PlayGUISound "GAM_03" 0x4281B0;
  0x6615A4 GetPanel(m_nID) AGAIN -> test -> null -> UTIL_ASSERT(1093) 0x6615B5
  (UNREACHABLE: both GetPanel(m_nID) sites share one pure value, and if it is 0
  the exe has already called SetActive/SetInactiveRender/InvalidateRect on the
  null ebx at 0x661581..0x66159C before the test -> the original itself faults
  (emu verdict NULL, world.py stub NULL-receiver rule), so no run can legally
  arrive at 0x6615B5; tested with GetPanel(0x9) pinned 0 -> NULL at 0x661581);
  0x6615CD SetEnabled(1); switch on m_nID-3 (ja 7), table 0x661620
  [0x6615EB,0x661601,0x66161A,0x66161A,0x66161A,0x66161A,0x661601,0x6615F6]:
  m_nID 3 -> 0x6627C0; 4/9 -> UTIL_ASSERT(1195) 0x661601; 5-8 -> plain ret;
  10 -> UpdatePartySelectionPanel 0x664010; default -> UTIL_ASSERT(1195).

Sets: draws-a..d are plain worlds (empty/full/stack contents vary by seed);
focus-kill pins m_pFocusedControl=0 so KillFocus runs on null;
assert-panel0-null pins GetPanel(head m_nID)=0 -> 0x66150B;
assert-panel6-null pins GetPanel(arg0)=0 (arg0 6) -> 0x661541;
popup-id-10 sets arg0=3 with stack head m_nID=10 to take the switch arm
calling UpdatePartySelectionPanel (0x6615F6/0x6615FD).
Unreached at build (34/40): 0x6614F6/0x661520/0x661556/0x6615CA/0x661617 are
the add-esp continuations dead behind the noreturn UtilAssert (UtilAssert is
noreturn in the emu, exe AND ours assert-first, so those five are dead on both
sides by construction), and 0x6615B5 is unreachable per the note above.
"""
import world

CASE = world.case(0x6614A0, 382, 'CScreenSinglePlayer', 'CScreenSinglePlayer::SummonPopup')

SETS = {
    'draw-a': {'seed': 0, 'set': {}},
    'draw-b': {'seed': 2, 'set': {}},
    'draw-c': {'seed': 33, 'set': {}},
    'draw-d': {'seed': 47, 'set': {}},
    'focus-kill': {'seed': 0, 'set': {
        'this.m_cUIManager.m_pFocusedControl': 0,
        'CUIControlBase->KillFocus#0.ret': 1,
        'this.m_lPopupStack.n2.data.m_nID': 8,
    }},
    'assert-panel0-null': {'seed': 2, 'set': {'this+0x30.GetPanel(0x0)': 0}},
    'stack-head-null': {'seed': 12, 'set': {'this.m_lPopupStack.n0.data': 0}},
    'assert-panel6-null': {'seed': 488, 'set': {'this+0x30.GetPanel(0x6)': 0}},
    'popup-id-10': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1, 'arg0': 3,
        'this+0x30.GetPanel(0x3).m_nID': 10,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
