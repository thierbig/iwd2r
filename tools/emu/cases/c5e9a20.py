"""0x5E9A20 CScreenCharacter::OnPortraitLargeItemSelect, in a made-up world (tools/emu/world.py).

8 sets: 5 found by the search in that module, 3 deeper sets added later.
They reach 30 of the 35 basic blocks of the original.
The assertions at 0x5E9A3C (11436 pGame), 0x5E9AD7 (11456 m_pPortraits),
0x5E9B00 (11460 GetPanel(19)) and 0x5E9B27 (11462 GetControl(2)) are each
fired by one set. The remaining misses 0x5E9A51, 0x5E9AED, 0x5E9B15 and
0x5E9B3C are the add esp,0x10 tails behind the noreturn assert 0x780C00.
0x5E9B92 (xor eax,eax) is the null branch of the inlined GetTopPopup at
[this+0x632]; the exe dereferences eax unconditionally at 0x5E9B98
(mov edx,[eax+0x20]), so a set reaching it faults and cannot be EQUAL.
"""
import world

CASE = world.case(0x5E9A20, 430, 'CScreenCharacter', 'CScreenCharacter::OnPortraitLargeItemSelect')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_pPortraits': 0}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'pgame-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'panel-null': {'seed': 0,
                   'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x13)': 0}},
    'text-null': {'seed': 0,
                  'set': {'this.m_lPopupStack.count': 1,
                          'this+0x30.GetPanel(0x13).GetControl(0x2)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
