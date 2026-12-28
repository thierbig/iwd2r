"""0x694620 CScreenWorld::LeaveAreaLuaPanic, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 53 of the 57
basic blocks of the original.
pgame-null drives the assertion arm 0x69465F (m_pObjectGame NULL: the
machine stops in CUtil::UtilAssert 0x780C00, verdict EQUAL(assert); the
add-esp tail 0x694674 behind the never-returning assert runs in neither
side).  0x6946C1 is the join of the character-id select: it is provably
executed every loop iteration -- the block at the jl target 0x6946B7 runs
movsx/mov and falls through 0x6946C1..0x6946DF with no branch until the
call at 0x6946DF -- the census just does not fire its hook mid-block.
0x6946AF (the nIndex >= MAX_PLAYERS arm, characterId = INVALID_INDEX from
ds:0x851878) is dead: the loop bound ds:0x84D59D is
CMultiplayerSettings::MAX_CHARACTERS = 6 and MAX_PLAYERS is folded to the
immediate 6 in cmp di,0x6, so di < 6 always; driving it would need pinning
cross-TU statics on both sides, which the fixture has no mechanism for.

Left out: a local player number of -1, which the original hands on as 255.
"""
import world

CASE = world.case(0x694620, 1207, 'CScreenWorld', 'CScreenWorld::LeaveAreaLuaPanic')

SETS = {
    'draw-0': {'seed': 1, 'set': {'GetShare#4.ret': 5}},
    'draw-1': {'seed': 19},
    'draw-2': {'seed': 22},
    'pgame-null': {'seed': 1, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
