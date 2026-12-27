"""0x614450 CScreenCreateChar::OnSoundItemSelect, in a made-up world (tools/emu/world.py).

7 sets: 4 draws from the search plus 3 assert-firing sets; they reach
25 of the 30 basic blocks of the original.
Asserts fired: 0x6144BB (7999 m_pSounds NULL via this.m_pSounds: 0),
0x6144E5 (8003 GetPanel(19) NULL via this+0x30.GetPanel(0x13): 0),
0x61450C (8005 GetControl(45) NULL via
this+0x30.GetPanel(0x13).GetControl(0x2D): 0).
Still missed, all dead: the add-esp,0x10 tails 0x6144D1, 0x6144FA,
0x614521 behind the noreturn assert 0x780C00; 0x614582 is the NULL
branch of the inlined GetTopPopup at [this+0x53e] whose only successor
derefs eax at 0x614588 (mov eax,[eax+0x20]) so it faults instead of
asserting; 0x61445B is a mid-tail-block fall-through (the loop head
entered by falling out of 0x614455) and never fires UC_HOOK_BLOCK.
"""
import world

CASE = world.case(0x614450, 365, 'CScreenCreateChar', 'CScreenCreateChar::OnSoundItemSelect')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 5, 'set': {'this.m_lPopupStack.count': 1}},
    'sounds-null': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_pSounds': 0}},
    'panel-null': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1,
                                      'this+0x30.GetPanel(0x13)': 0}},
    'text-null': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1,
                                     'this+0x30.GetPanel(0x13).GetControl(0x2d)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
