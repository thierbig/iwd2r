"""0x621570 CUIControlButtonCharGenSoundPlay::CUIControlButtonCharGenSoundPlay, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module plus one planted here; they
reach 7 of the 8 basic blocks of the original.
pcreate-null plants chitin.m_pEngineCreateChar = 0 so the pCreateChar
!= NULL assert at 0x6215C5 fires both sides (exe 6215b9 test
ecx,ecx / 6215c3 jne 0x6215de not taken -> 6215c5 push 0x3fac = 16300,
ours' comment; ours terminates at its own assert with the same
condition - CScreenCreateChar.cpp:10627). Plain seeds keep
m_pEngineCreateChar non-NULL, so the assert leader was
fallthrough-only, never a TB start. 0x6215DB is the dead add esp,0x10
behind noreturn UtilAssert 0x780C00 - structurally dark.
"""
import world

CASE = world.case(0x621570, 175, 'CUIControlButtonCharGenSoundPlay', 'CUIControlButtonCharGenSoundPlay::CUIControlButtonCharGenSoundPlay')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'pcreate-null': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
