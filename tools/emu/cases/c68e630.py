"""0x68E630 CScreenWorld::UpdateContainerStatus, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 17
basic blocks of the original.  draw-4 pins panel 8's GetControl(7) stub
to NULL, so both sides fire the pControl != NULL assert at 0x68E6B9
(id 0xfcc, InfScreenWorld.cpp line 4044) and end EQUAL(assert).  The one
missed block 0x68E6CE is the dead `add esp,0x10` right behind the
noreturn CUtil::UtilAssert 0x780C00: no set can reach it.
"""
import world

CASE = world.case(0x68E630, 174, 'CScreenWorld', 'CScreenWorld::UpdateContainerStatus')

SETS = {
    'draw-0': {'seed': 18},
    'draw-1': {'seed': 612},
    'draw-2': {'seed': 18, 'set': {'this+0x30.GetPanel(0x8).m_bActive': 1}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 31, 'set': {'this+0x30.GetPanel(0x8).m_bActive': 1,
                                   'arg0': 5, 'arg1': 7,
                                   'this.m_nTopContainerRow': 0,
                                   'chitin.m_pObjectGame.m_iContainer': 5,
                                   'this+0x30.GetPanel(0x8).GetControl(0x7)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
