"""0x5E9BD0 CScreenCharacter::OnPortraitSmallItemSelect, in a made-up world (tools/emu/world.py).

8 sets; they reach 30 of the 35 basic blocks of the original.
New against the search draft: 'pgame-null' (chitin.m_pObjectGame 0 -> the
0x5E9BEC assert), 'panel-null' (this+0x30.GetPanel(0x13) 0 -> 0x5E9CB0) and
'ctrl3-null' (GetControl(0x3) 0 on that panel -> 0x5E9CD7), EQUAL(assert)
each.

Still missed, all structural: 0x5E9C01, 0x5E9CC5, 0x5E9CEC are the `add esp`
dead tails after the noreturn UtilAssert calls; 0x5E9D42 needs
m_lPopupStack.count 0 at 0x5E9D33, but an empty popup stack trips ours'
own empty-stack guard first (the count-0 set draws a NULL verdict).
"""
import world

CASE = world.case(0x5E9BD0, 430, 'CScreenCharacter', 'CScreenCharacter::OnPortraitSmallItemSelect')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_pPortraits': 0}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'pgame-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'panel-null': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x13)': 0}},
    'ctrl3-null': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x13).GetControl(0x3)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
