"""0x6103A0 CScreenCreateChar::UpdateHelp, in a made-up world (tools/emu/world.py).

5 sets; the search's draws reach 11 of the 15 basic blocks.
panel-null / text-null plant GetPanel / GetControl NULL answers (PURE
receiver-path pins keyed by the exact call tag) to drive the pPanel /
pText assert heads 0x6103F4 / 0x610421 (EQUAL(assert)).  Their add-esp
tails 0x610409 / 0x610436 stay dark: the machine stops at the noreturn
UtilAssert 0x780C00 call, so the tail blocks never execute.
"""
import world

CASE = world.case(0x6103A0, 263, 'CScreenCreateChar', 'CScreenCreateChar::UpdateHelp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'panel-null': {'seed': 0, 'set': {'arg0': 0x5, 'this+0x30.GetPanel(0x5)': 0}},
    'text-null': {'seed': 0, 'set': {'arg0': 0x5, 'arg1': 0xb,
                                     'this+0x30.GetPanel(0x5).GetControl(0xb)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
