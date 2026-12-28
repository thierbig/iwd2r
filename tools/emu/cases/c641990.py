"""0x641990 CScreenMap::SummonPopup, in a made-up world (tools/emu/world.py).

25 sets; they reach 38 of the 47 basic blocks of the original, which is
all that a stub world can reach. The draw-* sets were found by the search
in that module; the rest are hand sets.

GetPanel is a pure lookup here: a question that no set answers gets a
panel of its own, named by the question, whose m_nID is the id asked
(a set may pin `this+0x30.GetPanel(<id>).m_nID`), and one question is
always answered alike. One popup on the stack is `count: 1` with the
popup at `this.m_lPopupStack.n0.data`; a set may answer a GetPanel
question with it.

What the hand sets show (all EQUAL):
- tail-3, tail-4, tail-0x50-1344, summon-*: the tail is disabled by its
  own id (0x6419F0), then the summoned panel is added, and ResetPopupPanel
  asks for it AGAIN by its m_nID (0x641A5B) and switches on the id of that
  answer (0x641A7E, byte table 0x641B68): 3, 4 and 50 (0x32) go to
  ResetErrorPanel 0x641D00, 5 to ResetAreaNotePanel 0x641F10, anything
  else to the assert of line 1344 (2, 6, 0x31, 0x33, 0x50; `add eax,-3`
  then `ja` is unsigned, so ids below 3 wrap). The note that stood here
  said id 4 took 0x641F10 and 0x50 the error arm; both were wrong, and
  the old sets reached one arm or the assert only, because the second
  GetPanel question was never answered.
- refetch-*: the summoned panel is found by id 4 but carries another id:
  the arm follows the panel the second GetPanel hands back (with id 3
  that is the tail: ResetErrorPanel and SetEnabled(TRUE) hit the tail),
  and show / enable / update then ask for the first panel's id
  (0x641AC5, 0x641AF9, 0x641B31). refetch-null-1328 answers the second
  question with NULL: the assert at 0x641A66 (line 1328).
- main-5: no popup yet, the main panel is disabled (0x6416A0) instead of
  a tail. stack2-tail: of two popups the tail (n1) is disabled.
- tail-none-1450: the tail's data is NULL, assert at 0x6419D1.
  enable1-null-1301: the tail's id is not found, assert at 0x6419FB.
  main-null-1456: the summoned id is not found, assert at 0x641A31.

NOT tested, and why:
- 0x6419E6, 0x641A10, 0x641A46, 0x641A7B, 0x641AC2, 0x641B1F, 0x641B53:
  the `add esp,0x10` after UtilAssert 0x780C00, which does not return.
- 0x641B0A (EnablePopupPanel .. TRUE finds nothing, line 1301) and
  0x641B3E (UpdatePopupPanel finds nothing, line 1372): both ask the same
  GetPanel question that was answered a moment before, so they cannot
  fire in the game and not here either.
- A NULL tail NODE: 0x6419CA reads it without a check (a fault in the
  original); our source asserts on the node instead.
- Every callee is a recording stub; their own cases test them.
"""
import world

CASE = world.case(0x641990, 457, 'CScreenMap', 'CScreenMap::SummonPopup')

MANAGER = 'this+0x30'    # CScreenMap::m_cUIManager
TAIL = '&this.m_lPopupStack.n0.data'    # count 1: the one popup on the stack


def _over(popup, tail=3, **extra):
    """Summon `popup` over one popup of id `tail`, the whole path long: the tail
    is disabled, the new panel is added, reset, shown, enabled and updated."""
    return {
        'arg0': popup,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': tail,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        f'{MANAGER}.GetPanel(0x{tail:x})': TAIL,
        **extra,
    }


SETS = {
    'draw-0': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 8, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1, 'arg0': 5}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1, 'SetEnabled#1.ret': 3}},
    'draw-5': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1, 'InvalidateRect#0.ret': 2}},
    'tail-3': {'seed': 0, 'set': {
        'arg0': 3,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        'this+0x30.GetPanel(0x3)': '&this.m_lPopupStack.n0.data',
    }},
    'tail-4': {'seed': 0, 'set': {
        'arg0': 4,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 4,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        'this+0x30.GetPanel(0x4)': '&this.m_lPopupStack.n0.data',
    }},
    # Id 0x50: the switch index is 77, above the table (cmp eax,0x2f / ja at
    # 0x641A84), so the default arm asserts (line 1344).
    'tail-0x50-1344': {'seed': 0, 'set': _over(0x50, 0x50)},
    'tail-none-1450': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': 0,
        'chitin.m_pObjectGame': 'CInfGame*',
    }},
    'enable1-null-1301': {'seed': 0, 'set': {
        'arg0': 3,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        'this+0x30.GetPanel(0x3)': 0,
    }},
    'main-null-1456': {'seed': 0, 'set': {
        'arg0': 4,
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        'this+0x30.GetPanel(0x3)': '&this.m_lPopupStack.n0.data',
        'this+0x30.GetPanel(0x4)': 0,
    }},
    # A GetPanel question that no set answers gets a panel of its own, named by
    # the question, whose m_nID is the id asked. ResetPopupPanel asks again by
    # the summoned panel's m_nID and switches on the id of THAT answer
    # (0x641A7E); table 0x641B68: 3, 4 and 50 (0x32) reset the error panel,
    # 5 the area-note panel, every other id asserts.
    'summon-5': {'seed': 0, 'set': _over(5)},
    'summon-50': {'seed': 0, 'set': _over(0x32)},
    'summon-49-1344': {'seed': 0, 'set': _over(0x31)},
    'summon-51-1344': {'seed': 0, 'set': _over(0x33)},
    'summon-6-1344': {'seed': 0, 'set': _over(6)},
    'summon-2-1344': {'seed': 0, 'set': _over(2)},
    # The summoned panel is found by id 4 but is of another id: the arm follows
    # the panel the second GetPanel hands back, and show / enable / update ask
    # for the first panel's id.
    'refetch-5': {'seed': 0, 'set': _over(4, **{f'{MANAGER}.GetPanel(0x4).m_nID': 5})},
    'refetch-50': {'seed': 0, 'set': _over(4, **{f'{MANAGER}.GetPanel(0x4).m_nID': 0x32})},
    'refetch-3-tail': {'seed': 0, 'set': _over(4, **{f'{MANAGER}.GetPanel(0x4).m_nID': 3})},
    'refetch-9-1344': {'seed': 0, 'set': _over(4, **{f'{MANAGER}.GetPanel(0x4).m_nID': 5,
                                                       f'{MANAGER}.GetPanel(0x5).m_nID': 9})},
    # The second GetPanel has no panel: the assert at 0x641A66 (line 1328).
    'refetch-null-1328': {'seed': 0, 'set': _over(4, **{f'{MANAGER}.GetPanel(0x4).m_nID': 7,
                                                        f'{MANAGER}.GetPanel(0x7)': 0})},
    # No popup yet: the main panel is disabled instead of a tail.
    'main-5': {'seed': 0, 'set': {
        'arg0': 5,
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
    }},
    # Two popups: the tail (n1) is disabled, not the head.
    'stack2-tail': {'seed': 0, 'set': {
        'arg0': 5,
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 9,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.0xc': 'void*',
        'chitin.m_pObjectGame': 'CInfGame*',
        f'{MANAGER}.GetPanel(0x3)': '&this.m_lPopupStack.n1.data',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
