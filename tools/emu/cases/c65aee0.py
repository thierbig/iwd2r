"""0x65AEE0 CScreenSave::UpdateMainPanel, in a made-up world (tools/emu/world.py).

Four search draws reach 54 of the 74 basic blocks of the original. Eight
hand-steered sets pin the pure lookups (CUIManager::GetPanel at 0x4D4000 and
CUIPanel::GetControl are PURE: answered by receiver and id) plus the two
chitin engine pointers to fire every compiled UTIL_ASSERT - panel null
0x65AF0E, scrollbar GetControl(23) 0x65AF5E, GetControl(55+nSlot),
GetControl(60+nSlot) 0x65B013, GetControl(1+nSlot) 0x65B111,
GetControl(25+nSlot*6+nPortrait) 0x65B152, chitin.m_pEngineSave (read
0x65AF7B, tested 0x65AF81, body 0x65AF85), chitin.m_pObjectGame (read
0x65AF9F, tested 0x65AFA9, body 0x65AFAD) - each side dies in its own
assert, EQUAL(assert). 62 of 74 blocks reached.
The twelve still missed are all dead: ten are the `add esp,0x10` tails
after the noreturn UtilAssert calls (0x65AF23 0x65AF73 0x65AF9A 0x65AFC3
0x65B028 0x65B04A 0x65B098 0x65B0BA 0x65B126 0x65B167), two are the nSlot
range assert bodies 0x65B034/0x65B0A4 - nSlot is the 0..5 loop counter, so
`test ebx,ebx / jl` and `cmp ebx,5 / jl` can never fire.
"""

import world

CASE = world.case(0x65AEE0, 1083, 'CScreenSave', 'CScreenSave::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 24},
    'draw-3': {'seed': 37},
    # GetPanel(0) answered null -> the assert at 0x65AF0E before any use.
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0)': 0}},
    # GetControl(23) null -> the scrollbar assert at 0x65AF5E.
    'scrollbar-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0).GetControl(0x17)': 0}},
    # GetControl(55+nSlot) null on the first pass -> its UTIL_ASSERT.
    'slotbtn-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0).GetControl(0x37)': 0}},
    # GetControl(60+nSlot) null on the first pass -> the assert at 0x65B013.
    'loadbtn-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0).GetControl(0x3c)': 0}},
    # GetControl(1+nSlot) null on the first pass -> the assert at 0x65B111.
    'cancel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0).GetControl(0x1)': 0}},
    # GetControl(25+...) null on the first pass -> the assert at 0x65B152.
    'portrait-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0).GetControl(0x19)': 0}},
    # m_pEngineSave null -> assert body 0x65AF85 (read 0x65AF7B, test 0x65AF81).
    'enginesave-null': {'seed': 0, 'set': {'chitin.m_pEngineSave': 0}},
    # m_pObjectGame null -> assert body 0x65AFAD (read 0x65AF9F, test 0x65AFA9).
    'objectgame-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
