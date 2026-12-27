"""0x6612D0 CScreenSinglePlayer::ResetPopupPanel, in a made-up world (tools/emu/world.py).

9 sets; they reach 23 of the 25 basic blocks of the original.
help-arm (arg0 2) drives the switch case 2 -> UpdateHelp block 0x661320 and
its epilogue 0x661332; assert-panel pins the pure tag GetPanel(2) to 0 so the
pPanel assertion 0x6612EA fires (EQUAL(assert)).
Missed: 0x6612FF, 0x661444 -- dead add esp,0x10 tails behind the two noreturn
UtilAssert calls 0x780C00 (ids 1120/1149), unreachable.
"""
import world

CASE = world.case(0x6612D0, 381, 'CScreenSinglePlayer', 'CScreenSinglePlayer::ResetPopupPanel')

SETS = {
    'draw-0': {'seed': 5, 'set': {'arg0': 10}},
    'draw-1': {'seed': 10, 'set': {'arg0': 8}},
    'draw-2': {'seed': 0, 'set': {'arg0': 5}},
    'draw-3': {'seed': 21, 'set': {'arg0': 3}},
    'draw-4': {'seed': 27, 'set': {'arg0': 11}},
    'draw-5': {'seed': 8, 'set': {'arg0': 10}},
    'draw-6': {'seed': 18, 'set': {'arg0': 10}},
    # case 2 -> UpdateHelp(pPanel->m_nID, 14, 11323) at 0x661320, epilogue 0x661332
    'help-arm': {'seed': 5, 'set': {'arg0': 2}},
    # GetPanel returns NULL -> UtilAssert 1120 at 0x6612EA
    'assert-panel': {'seed': 5, 'set': {'arg0': 2, 'this+0x30.GetPanel(0x2)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
