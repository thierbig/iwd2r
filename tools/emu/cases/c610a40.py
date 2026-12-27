"""0x610A40 CScreenCreateChar::OnPortraitSmallItemSelect, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 25 of the 30
basic blocks of the original.
assert-6140 (this+0x30.GetPanel(0x12) = 0) fires assert 0x17FC at
0x610AD5; assert-6142 (the panel's GetControl(0x4) = 0) fires assert
0x17FE at 0x610AFC.
Unreached: 0x610A4B is the mid-TB fall-through into the GetDeny loop
(the 0x599C70 result never matches globals 0x851870/0x851871, and
fall-through entries do not fire the block hook); 0x610AC1/0x610AEA/
0x610B11 are dead add esp,0x10 tails behind the noreturn UtilAssert
0x780C00; 0x610B68 is the [this+0x53E] NULL arm, which then faults on
[eax+0x20] at 0x610B6E.
"""
import world

CASE = world.case(0x610A40, 355, 'CScreenCreateChar', 'CScreenCreateChar::OnPortraitSmallItemSelect')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_pPortraits': 0}},
    'draw-3': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'assert-6140': {'seed': 0,
                    'set': {'this.m_lPopupStack.count': 1,
                            'this+0x30.GetPanel(0x12)': 0}},
    'assert-6142': {'seed': 0,
                    'set': {'this.m_lPopupStack.count': 1,
                            'this+0x30.GetPanel(0x12).GetControl(0x4)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
