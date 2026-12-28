"""0x6216E0 CUIControlButtonCharGenSoundPlay::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets reaching 4 of the 5 basic blocks of the original.
null-engine pins chitin.m_pEngineCreateChar to 0 so the
pCreateChar != NULL assert 0x6216F0 fires both sides (exe __LINE__
16327, EQUAL(assert), same recipe as 622360/621530/61fbce).
The remaining block is the dead add esp,0x10 behind the noreturn
UtilAssert 0x780C00, structurally dark.
"""
import world

CASE = world.case(0x6216E0, 51, 'CUIControlButtonCharGenSoundPlay', 'CUIControlButtonCharGenSoundPlay::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
