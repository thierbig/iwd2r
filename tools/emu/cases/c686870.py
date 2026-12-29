"""0x686870 CScreenWorld::GetSelectedCharacter, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach all 24 basic
blocks of the original.

draw-5 walks the whole portrait loop with m_nCharacters=6, portraits
0..4 = INVALID_INDEX (the -1 marker skips GetShare) and portrait 5 =
0x1234 with GetShare#0 answering 0 (SUCCESS at ds:0x85186C): the found
flag is set on the LAST iteration, so the loop exits through 0x686991's
test/jne into 0x6869AB (mov esi,[esp+0x10] + fallthrough 0x6869AF
movsx eax,di -> [this+0x28]=6, return 6) -- the only leader no other
set counts, because found at i<5 leaves through the loop-top
`test bl,bl; jne 0x6869AF`, which skips 0x6869AB.

Without the fix (0x686986) the set draw-2 differs.
"""
import world

CASE = world.case(0x686870, 333, 'CScreenWorld', 'CScreenWorld::GetSelectedCharacter')

SETS = {
    'draw-0': {'seed': 22, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
    }},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 22, 'set': {'chitin.m_pObjectGame.m_nCharacters': 1}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 22, 'set': {
        'GetGroupLeader#0.ret': -1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'chitin.cNetwork.m_nServiceProvider': 0,
        'chitin.m_pObjectGame.m_characterPortraits[0]': -1,
        'chitin.m_pObjectGame.m_characterPortraits[1]': -1,
        'chitin.m_pObjectGame.m_characterPortraits[2]': -1,
        'chitin.m_pObjectGame.m_characterPortraits[3]': -1,
        'chitin.m_pObjectGame.m_characterPortraits[4]': -1,
        'chitin.m_pObjectGame.m_characterPortraits[5]': 0x1234,
        'GetShare#0.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
