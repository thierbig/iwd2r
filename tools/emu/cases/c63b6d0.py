"""0x63B6D0 CScreenLoad::OnKeyDown, in a made-up world (tools/emu/world.py).

30 sets: the 19 search draws, three earlier pins and eight by hand for the
loop's later rounds and for arms the draws never pinned; they reach 64 of
the 66 basic blocks of the original.
Earlier pins: 0x63B916 (key-none: arg0 <= 0 goes straight to the epilogue),
0x63B6F0 (key-two: arg0 2 — the loop back-edge at tail 0x63B904),
0x63B75A/0x63B761/0x63B76A (enter-id2: ENTER with popup id 2 instead of
1, so [popup+0x20] hits the second dec and calls sub_63E440).
By hand (all EQUAL, no source change):
- round2-enter, three-keys: the second and third round act on the NEXT
  flag byte ([esi+0x1AE], inc ebp 0x63B908); the draws only ever pinned
  flag byte 0 (key-two's second byte is drawn). TAB then ENTER with popup
  id 1 calls ForceToolTip 0x4D46D0 then OnErrorButtonClick(0) 0x63E2C0;
  ESC, ENTER, TAB call OnCancelButtonClick 0x63E630, OnErrorButtonClick(0)
  and ForceToolTip in that order.
- popup-tail-enter, popup-tail-null: a stack of two popups; the inlined
  GetTopPopup reads the TAIL node ([esi+0x206] at 0x63B6F7/0x63B724) and
  its data ([+8]), never the head: ids 2 (head) and 1 (tail) call
  OnErrorButtonClick(0); a NULL tail data calls OnMainCancelButtonClick
  0x63C500 although the head holds a popup.
- end-ge5, end-lt5: END (0x63B8E4) with m_nNumGameSlots 7 stores 2 (7-5),
  with 3 stores 0 (setl cl 0x63B8F1), then UpdateMainPanel 0x63BAD0.
- enter-id3: popup id 3 with ENTER calls nothing (both dec/je miss).
- key-144: a flag byte >= 0x80 reaches CUIManager::OnKeyDown as 0x90 and
  no switch arm (unsigned 9..105 test 0x63B798/0x63B79B).
Not tested here: every callee is a stub (CUIManager::OnKeyDown 0x4D4510,
ForceToolTip, GetPanel 0x4D4000, GetControl 0x4D2CA0, the scroll bar
vcalls +0x70/+0x74/+0x7C/+0x80, CVidMode::PrintScreen +0xEC and the
CScreenLoad handlers); a key count above the 21 flag bytes reads past the
array in both builds and is not pinned.
Unreached: 0x63B7DE/0x63B7E8 are the NULL pActiveEngine arm of the
SNAPSHOT key (0x63B7CC je: [g_pBaldurChitin+0x3C4] == NULL; the original
reads [0] at 0x63B7E0 and faults). Pinned once ('chitin.pActiveEngine':
0): ours faults the same way on the NULL of its inlined
GetCurrentVideoMode(), the verdict is NULL, so that set is not kept.
"""
import world

CASE = world.case(0x63B6D0, 586, 'CScreenLoad', 'CScreenLoad::OnKeyDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 33,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-1': {'seed': 1, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 1,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-2': {'seed': 4, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 98,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 1,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 2,
    }},
    'draw-3': {'seed': 16, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 38,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 2,
    }},
    'draw-4': {'seed': 27, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 99,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 1,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 2,
    }},
    'draw-5': {'seed': 10, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'OnKeyDown#0.ret': 1,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-6': {'seed': 0, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 36,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-7': {'seed': 7, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 44,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 1,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-8': {'seed': 1, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 9,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 1,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-9': {'seed': 14, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 35,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 1,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 2,
    }},
    'draw-10': {'seed': 0, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'OnKeyDown#0.ret': 1,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-11': {'seed': 9, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 99,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 1,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 2,
    }},
    'draw-12': {'seed': 13, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 33,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 1,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-13': {'seed': 25, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 98,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 2,
    }},
    'draw-14': {'seed': 0, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 97,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-15': {'seed': 0, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 103,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-16': {'seed': 1, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 38,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 1,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-17': {'seed': 0, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 104,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-18': {'seed': 0, 'set': {
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 38,
        'OnKeyDown#0.ret': 0,
        'this.m_bCtrlKeyDown': 0,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
}


# 0x63B916: arg0 (key count, WORD at [esp+0x4]) <= 0 -> straight to the
# pop esi/ret epilogue.
SETS['key-none'] = {'seed': 0, 'set': {'arg0': 0}}
# 0x63B6F0 is the loop back-edge (tail 0x63B904: inc ebp; dec [esp+0x10];
# jne) — needs a second key to process.
SETS['key-two'] = {'seed': 0, 'set': {
    'arg0': 2,
    'this.m_pVirtualKeysFlags[0]': 33,
    'OnKeyDown#0.ret': 0,
    'this.m_bCtrlKeyDown': 0,
    'this.m_lPopupStack.count': 0,
    'this.m_lPopupStack.n0.data.m_nID': 1,
}}
# 0x63B75A/0x63B761/0x63B76A: ENTER with the popup's [popup+0x20] == 2
# (draw-1 is ENTER with id 1, which takes the 0x63E2C0 branch instead).
SETS['enter-id2'] = {'seed': 1, 'set': {
    'arg0': 1,
    'this.m_pVirtualKeysFlags[0]': 13,
    'OnKeyDown#0.ret': 0,
    'this.m_bCtrlKeyDown': 1,
    'this.m_lPopupStack.count': 1,
    'this.m_lPopupStack.n0.data.m_nID': 2,
}}
# Later rounds: flag byte 1 is TAB, byte 2 is ENTER (popup id 1).
SETS['round2-enter'] = {'seed': 0, 'set': {
    'arg0': 2,
    'this.m_pVirtualKeysFlags[0]': 9,
    'this.m_pVirtualKeysFlags[1]': 13,
    'OnKeyDown#0.ret': 0,
    'this.m_lPopupStack.count': 1,
    'this.m_lPopupStack.n0.data.m_nID': 1,
}}
SETS['three-keys'] = {'seed': 0, 'set': {
    'arg0': 3,
    'this.m_pVirtualKeysFlags[0]': 27,
    'this.m_pVirtualKeysFlags[1]': 13,
    'this.m_pVirtualKeysFlags[2]': 9,
    'OnKeyDown#0.ret': 0,
    'this.m_lPopupStack.count': 1,
    'this.m_lPopupStack.n0.data.m_nID': 1,
}}
# Two popups: only the tail node (n1) and its data decide.
SETS['popup-tail-enter'] = {'seed': 0, 'set': {
    'arg0': 1,
    'this.m_pVirtualKeysFlags[0]': 13,
    'OnKeyDown#0.ret': 0,
    'this.m_lPopupStack.count': 2,
    'this.m_lPopupStack.n0.data.m_nID': 2,
    'this.m_lPopupStack.n1.data.m_nID': 1,
}}
SETS['popup-tail-null'] = {'seed': 0, 'set': {
    'arg0': 1,
    'this.m_pVirtualKeysFlags[0]': 27,
    'OnKeyDown#0.ret': 0,
    'this.m_lPopupStack.count': 2,
    'this.m_lPopupStack.n0.data.m_nID': 1,
    'this.m_lPopupStack.n1.data': 0,
}}
# END: max(m_nNumGameSlots - 5, 0) both ways over a stale top slot 3.
SETS['end-ge5'] = {'seed': 0, 'set': {
    'arg0': 1,
    'this.m_pVirtualKeysFlags[0]': 35,
    'OnKeyDown#0.ret': 0,
    'this.m_lPopupStack.count': 0,
    'this.m_nNumGameSlots': 7,
    'this.m_nTopGameSlot': 3,
}}
SETS['end-lt5'] = {'seed': 0, 'set': {
    'arg0': 1,
    'this.m_pVirtualKeysFlags[0]': 97,
    'OnKeyDown#0.ret': 0,
    'this.m_lPopupStack.count': 0,
    'this.m_nNumGameSlots': 3,
    'this.m_nTopGameSlot': 3,
}}
SETS['enter-id3'] = {'seed': 0, 'set': {
    'arg0': 1,
    'this.m_pVirtualKeysFlags[0]': 13,
    'OnKeyDown#0.ret': 0,
    'this.m_lPopupStack.count': 1,
    'this.m_lPopupStack.n0.data.m_nID': 3,
}}
SETS['key-144'] = {'seed': 0, 'set': {
    'arg0': 1,
    'this.m_pVirtualKeysFlags[0]': 144,
    'OnKeyDown#0.ret': 0,
}}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
