"""0x63BAD0 CScreenLoad::UpdateMainPanel, in a made-up world (tools/emu/world.py).

Three search draws reach 41 of the 61 basic blocks of the original. Eight
hand-steered sets pin the pure lookups (CUIManager::GetPanel at 0x4D4000 and
CUIPanel::GetControl are PURE: answered by receiver and id) plus the two
chitin engine pointers to fire every compiled UTIL_ASSERT - panel null
0x63BAFE, scrollbar GetControl(23) 0x63BB4E, chitin.m_pEngineLoad (read
0x63BB6B off +0x1C70) body 0x63BB75, chitin.m_pObjectGame (read 0x63BB93
off +0x1C54) body 0x63BB9D, GetControl(0x37) body 0x63BBFD, GetControl(0x3c)
body 0x63BC67, GetControl(0x1) body 0x63BCD1, GetControl(0x19) body
0x63BD12 - each side dies in its own assert, EQUAL(assert). 49 of 61
blocks reached.
The twelve still missed are all dead: ten are the `add esp,0x10` tails
after the noreturn UtilAssert calls (0x63BB13 0x63BB63 0x63BB8A 0x63BBB3
0x63BC12 0x63BC34 0x63BC7C 0x63BC9E 0x63BCE6 0x63BD27), two are the nSlot
range assert bodies 0x63BC1E/0x63BC88 - nSlot is the 0..5 loop counter, so
`test ebx,ebx / jl` and `cmp ebx,5 / jl` can never fire.
"""

import world

CASE = world.case(0x63BAD0, 934, 'CScreenLoad', 'CScreenLoad::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 6},
    # GetPanel(0) answered null -> the assert at 0x63BAFE before any use.
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0)': 0}},
    # GetControl(23) null (both fetches) -> the scrollbar assert at 0x63BB4E.
    'scrollbar-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0).GetControl(0x17)': 0}},
    # m_pEngineLoad null -> assert body 0x63BB75 (read 0x63BB6B, test 0x63BB71).
    'engineload-null': {'seed': 0, 'set': {'chitin.m_pEngineLoad': 0}},
    # m_pObjectGame null -> assert body 0x63BB9D (read 0x63BB93, test 0x63BB99).
    'objectgame-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    # GetControl(0x3c) null on the first pass -> the assert at 0x63BC67.
    'loadbtn-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0).GetControl(0x3c)': 0}},
    # GetControl(0x37) null on the first pass -> the assert at 0x63BBFD.
    'slotbtn-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0).GetControl(0x37)': 0}},
    # GetControl(0x1) null on the first pass -> the assert at 0x63BCD1.
    'cancel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0).GetControl(0x1)': 0}},
    # GetControl(0x19) null on the first pass -> the assert at 0x63BD12.
    'portrait-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0).GetControl(0x19)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
