"""0x622580 CUIControlButtonCharGenBiographyClear::CUIControlButtonCharGenBiographyClear, in a made-up world (tools/emu/world.py).

4 sets reaching 7 of the 8 basic blocks of the original.
null-engine pins chitin.m_pEngineCreateChar to 0 so the
pCreateChar != NULL assert 0x6225D5 fires both sides (exe __LINE__
16880, EQUAL(assert), same recipe as 622360/621530/61fbce).
0x6225EB is the dead add esp,0x10 behind the noreturn UtilAssert 780c00.
"""
import world

CASE = world.case(0x622580, 175, 'CUIControlButtonCharGenBiographyClear', 'CUIControlButtonCharGenBiographyClear::CUIControlButtonCharGenBiographyClear')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
