"""0x63B6D0 CScreenLoad::OnKeyDown, in a made-up world (tools/emu/world.py).

22 sets: the 19 search draws plus three pins; they reach 64 of the 66
basic blocks of the original.
New: 0x63B916 (key-none: arg0 <= 0 goes straight to the epilogue),
0x63B6F0 (key-two: arg0 2 — the loop back-edge at tail 0x63B904),
0x63B75A/0x63B761/0x63B76A (enter-id2: ENTER with popup id 2 instead of
1, so [popup+0x20] hits the second dec and calls sub_63E440).
Unreached: 0x63B7DE/0x63B7E8 dereference a NULL g_pBaldurChitin
(ds:0x8cf6dc, then mov edx,[ecx=0]) — a crash path, not a reachable
state in this world.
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


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
