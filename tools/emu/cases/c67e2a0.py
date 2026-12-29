"""0x67E2A0 CScreenStore::IsCharacterViewable, in a made-up world (tools/emu/world.py).

6 sets; they reach 15 of the 16 basic blocks of the original.
draw-5 plants chitin.m_pObjectGame = 0 so the exe test esi,esi at
0x67e2af falls through to the assert at 0x67e2b6 (id 0x2326, line 8998
"pGame != NULL"), and both sides record CUtil::UtilAssert and end
EQUAL(assert).
Only miss 0x67e2cb = the dead add esp,0x10 behind the noreturn
UtilAssert 0x780c00 - unreachable on both sides.
Ours src/CScreenStore.cpp:5914 is arm-for-arm identical: fetch pGame,
assert line 8998, GetCharacterId (exe inlines it: cmp [this+0x28]
against [pGame+0x3846] signed, INVALID static 0x851878, portraits
[pGame+ecx*4+0x382e] - ours calls it out-of-line, NOTE: Uninline),
GetShare 0x599a50 loop on SHARED/DENIED, SUCCESS arm = InControl
(exe inlines the field compares) + ReleaseShare 0x599e70, else
return FALSE.
"""
import world

CASE = world.case(0x67E2A0, 220, 'CScreenStore', 'CScreenStore::IsCharacterViewable')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
