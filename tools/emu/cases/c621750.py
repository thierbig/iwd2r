"""0x621750 CUIControlTextDisplayCharGenSoundSounds::OnItemSelected, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 5
basic blocks of the original.
'null-engine' pins chitin.m_pEngineCreateChar to 0 so the pCreateChar != NULL
assert at 0x621760 fires both sides (exe __LINE__ 0x3ffd = 16381) ->
EQUAL(assert); same recipe as 61A130/622580/61A2A0.
0x621775 is the dead add esp,0x10 behind the noreturn UtilAssert 0x780C00,
structurally dark.
"""
import world

CASE = world.case(0x621750, 56, 'CUIControlTextDisplayCharGenSoundSounds', 'CUIControlTextDisplayCharGenSoundSounds::OnItemSelected')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
