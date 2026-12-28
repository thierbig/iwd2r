"""0x622360 CUIControlButtonCharGenBiography::CUIControlButtonCharGenBiography, in a made-up world (tools/emu/world.py).

4 sets reaching 7 of the 8 basic blocks of the original.
null-engine pins chitin.m_pEngineCreateChar to 0 so the
pCreateChar != NULL assert 0x6223B5 fires both sides (exe __LINE__
16809, EQUAL(assert), same recipe as 621530/6228cc/61fbce).
0x6223CB is the dead add esp,0x10 behind the noreturn UtilAssert 780c00.
"""
import world

CASE = world.case(0x622360, 175, 'CUIControlButtonCharGenBiography', 'CUIControlButtonCharGenBiography::CUIControlButtonCharGenBiography')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
