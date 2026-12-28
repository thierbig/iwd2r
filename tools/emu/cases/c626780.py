"""0x626780 CScreenInventory::UpdateContainerStatus, in a made-up world (tools/emu/world.py).

11 sets: the first 7 were found by the search in that module, the other 4
were written by hand. They reach 29 of the 31 basic blocks of the original.

The original: pMainPanel = GetPanel(2) (0x4D4000). GetTopPopup() is
inlined: the list head at +0x498 and its data pointer. With a popup the
switch on its m_nID (+0x20): 4 calls UpdateRequesterPanel (0x631640),
5 UpdateHistoryPanel(FALSE) (0x631790), 6 UpdateAbilitiesPanel
(0x631A20), any other id returns (0x626848 'jne'). Without one:
FetchGroundPile(m_nSelectedCharacter, FALSE) (0x626940) must equal
nContainerId (arg0, 0x6267BE); then nSlotNum (arg1) -1 invalidates the
controls 68 to 81 of the main panel one by one (0x6267D3..0x6267E6, the
counter is compared after the call, so 81 is included), any other slot
outside 68..81 (signed word compares 0x6267EF and 0x6267F5) returns, and
a slot in between gets one control (asserted not NULL, line 1494,
0x62680C) invalidated. Ours does the same.

The hand sets (seed 25 is the seed whose nContainerId equals what the
FetchGroundPile stand-in returns):
  no-control   slot 5, control 73 missing -> the assert (0x62680C)
  slot-81      slot 13 (button 81, the last one) -> one control
  slot-14      slot 14 (button 82) -> nothing
  slot-minus-2 slot -2 -> nothing (slot -1 is the loop, the search sets)

Not reached: 0x62683B, the NULL arm of the second test of the same list
head (0x626832 'test eax,eax'), which 0x62679F has already found non-NULL
and nothing has changed since: the original can never run it. 0x626821 is
the dead 'add esp, 0x10' behind the assertion.
"""
import world

CASE = world.case(0x626780, 247, 'CScreenInventory', 'CScreenInventory::UpdateContainerStatus')

SETS = {
    'draw-0': {'seed': 25, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-2': {'seed': 12, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 4}},
    'draw-4': {'seed': 15, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 5}},
    'draw-5': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-6': {'seed': 3, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 5}},
    'no-control': {'seed': 25, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'arg1': 5,
        'this+0x30.GetPanel(0x2).GetControl(0x49)': 0,
    }},
    'slot-81': {'seed': 25, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 6, 'arg1': 13}},
    'slot-14': {'seed': 25, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 6, 'arg1': 14}},
    'slot-minus-2': {'seed': 25, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 6, 'arg1': -2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
