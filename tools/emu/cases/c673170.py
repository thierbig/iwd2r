"""0x673170 CScreenStore::DismissPopup, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 33 of the 38
basic blocks of the original.

tail-null plants a popup-stack tail node whose data pointer is NULL, so
RemoveTail hands back NULL and the __LINE__ 1598 assert (id 0x63e) fires
at 0x6731A8.

No set reaches 0x673215: it re-tests the same NULL-tail-node condition
(0x673211) after the ShowPopupPanel/EnablePopupPanel stubs, which do not
mutate the stack in the emulated world, so only the first assert of the
pair is reachable. 0x673272 gates on CUIManager::GetPanel (0x4D4000)
returning NULL and the 'GetPanel#k.ret' pin is inert here as at 0x640ED0
and 0x6416A0. 0x6731BD, 0x67322A and 0x673287 are dead `add esp,0x10`
tails after the noreturn UtilAssert 0x780C00 bodies.
"""
import world

CASE = world.case(0x673170, 369, 'CScreenStore', 'CScreenStore::DismissPopup')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 10,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 14,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 11,
        'this.m_lPopupStack.n2.data.m_nID': 12,
    }},
    'draw-2': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 10,
    }},
    'draw-3': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 10,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-4': {'seed': 7, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 12,
    }},
    'draw-5': {'seed': 21, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 11,
        'this.m_lPopupStack.n2.data.m_nID': 20,
    }},
    'tail-null': {'seed': 31, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
