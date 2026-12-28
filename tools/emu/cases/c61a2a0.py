"""0x61A2A0 CUIControlButtonCharGen61A130::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets reach 4 of the 5 basic blocks of the original.

'null-engine' pins chitin.m_pEngineCreateChar to 0 so the
pCreateChar != NULL assert at 0x61A2B0 (exe __LINE__ 11245 = 0x2bed)
fires both sides -> EQUAL(assert); same recipe as 6216E0/622580.
0x61A2C5 is the dead add esp,0x10 behind the noreturn UtilAssert
0x780C00, structurally dark.
"""
import world

CASE = world.case(0x61A2A0, 51, 'CUIControlButtonCharGen61A130', 'CUIControlButtonCharGen61A130::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
