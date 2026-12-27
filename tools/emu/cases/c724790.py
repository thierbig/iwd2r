"""0x724790 CGameSprite::GetSpellsAtLevel, in a made-up world (tools/emu/world.py).

7 sets; they reach 9 of the 12 basic blocks of the original.  draw-5
fires the nLevel >= CSPELLLIST_MAX_LEVELS assert (0x72479E, reason
0x64eb), draw-6 the spellcaster-index assert (0x7247D3, reason
0x64ee, nClass 8 is no caster: GetSpellcasterIndex falls off its
switch).  The rest are dead tails after the noreturn UtilAssert
0x780C00 (0x7247B4, 0x7247E9, 0x7247FF, 0x724829) and the re-check
assert at 0x724813, unreachable after the first nLevel assert.
"""
import world

CASE = world.case(0x724790, 176, 'CGameSprite', 'CGameSprite::GetSpellsAtLevel', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 1, 'set': {'arg1.0x0': 9}},
    'draw-6': {'seed': 1, 'set': {'arg0.0x0': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
