"""0x5E0E70 CScreenCharacter::SummonPopup, in a made-up world (tools/emu/world.py).

8 sets: the 5 from the search reach 25 of 34 blocks; three more fire the
asserts at 0x5E0EB7 (tail node data NULL, line 6771), 0x5E0F17 (line 6777,
GetPanel(dwPopupId) NULL) and 0x5E0EE1 (line 6446, the exe's inlined
EnablePopupPanel re-asking GetPanel on the tail panel). The remaining misses
are 0x5E0E8E (focused-control branch — opening it aborts NULL, the planted
control cannot survive the exe's vcall [focused+0xc]), 0x5E0F97 (needs a
second inlined re-ask to answer 0, also aborts NULL), and four dead
add-esp tails behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5E0E70, 350, 'CScreenCharacter', 'CScreenCharacter::SummonPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 6, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
}

# The focused-control branch (exe 0x5e0e74: vcall [focused+0xc], field_1B8=0),
# the GetTail assert at 0x5e0eb7 (line 6771: tail node data NULL — the node is
# plantable as n0.data), the assert at 0x5e0f17 (line 6777: GetPanel(dwPopupId)
# NULL — GetPanel is a PURE lookup, so the pin names the question), and the
# inlined-EnablePopupPanel asserts at 0x5e0ee1/0x5e0f97 (line 6446): the exe
# re-finds the panel by id inside its inlined copy, ours stubs that call, so
# those two pairs only open if a re-asked GetPanel question answers 0.
SETS['tail-null'] = {'seed': 0, 'set': {
    'arg0': 5, 'this.m_lPopupStack.count': 1,
    'this.m_lPopupStack.n0.data': 0,
}}
SETS['getpanel-null'] = {'seed': 0, 'set': {
    'arg0': 5, 'this.m_lPopupStack.count': 0,
    'this+0x30.GetPanel(0x5)': 0,
}}
SETS['inlined-enable-null'] = {'seed': 0, 'set': {
    'arg0': 5, 'this.m_lPopupStack.count': 1,
    'this.m_lPopupStack.n0.data.m_nID': 9,
    'this+0x30.GetPanel(0x9)': 0,
}}
# Dropped: 'focused-nonnull' (&focus:CUIControl plant — the exe's vcall
# [focus+0xc] then runs the real slot fn on a bare-placed control and aborts
# NULL) and 'inlined-enable2-null' (2nd inlined re-ask, aborts NULL at the
# exe's inlined Show on that NULL panel).


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
