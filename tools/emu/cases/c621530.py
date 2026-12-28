"""0x621530 CUIControlTextDisplayCharGenImportCharacters::OnItemSelected, in a made-up world (tools/emu/world.py).

4 sets; they reach 4 of the 5 basic blocks of the original.
null-engine pins chitin.m_pEngineCreateChar to 0 so the
pCreateChar != NULL assertion at 0x621540 fires both sides (exe
__LINE__ 16272, ours its own id, EQUAL(assert)).
0x621555 stays unreached: dead add esp,0x10 behind the noreturn
UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x621530, 56, 'CUIControlTextDisplayCharGenImportCharacters', 'CUIControlTextDisplayCharGenImportCharacters::OnItemSelected')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
