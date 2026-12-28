"""0x61A130 CUIControlButtonCharGen61A130::CUIControlButtonCharGen61A130, in a made-up world (tools/emu/world.py).

4 sets; they reach 7 of the 8 basic blocks of the original.
'null-engine' pins chitin.m_pEngineCreateChar to 0 so the
pCreateChar != NULL assert at 0x61A185 (exe __LINE__ 0x2bd5 = 11221) fires
both sides -> EQUAL(assert); same recipe as 6216E0/622580/61A2A0.
0x61A19B is the dead add esp,0x10 behind the noreturn UtilAssert 0x780C00,
structurally dark.
"""
import world

CASE = world.case(0x61A130, 175, 'CUIControlButtonCharGen61A130', 'CUIControlButtonCharGen61A130::CUIControlButtonCharGen61A130')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
