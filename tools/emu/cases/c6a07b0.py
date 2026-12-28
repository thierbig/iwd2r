"""0x6A07B0 CUIControlButtonWorldMapWorldMap::Render, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 17 of the 18
basic blocks of the original.
'worldmap-null' plants chitin.m_pEngineWorldMap = 0 so the
pWorldMap != NULL assertion at 0x6A0875 (line 4701) fires on both
sides.  The last unreached block is the dead add esp,0x10 tail
0x6A088A behind the noreturn UtilAssert 0x780C00, undrivable.
"""
import world

CASE = world.case(0x6A07B0, 395, 'CUIControlButtonWorldMapWorldMap', 'CUIControlButtonWorldMapWorldMap::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 5},
    'worldmap-null': {'seed': 2, 'set': {'chitin.m_pEngineWorldMap': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
