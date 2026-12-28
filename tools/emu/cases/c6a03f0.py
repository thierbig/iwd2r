"""0x6A03F0 CUIControlButtonWorldMapScroll::AdjustValue, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original.
'worldmap-null' plants m_pEngineWorldMap = 0 and fires the
line-4543 assertion body 0x6a0406.  The two misses are dead tails
behind the noreturn UtilAssert 0x780c00: 0x6a041b (add esp,0x10
after the null assert) and 0x6a043d (after the default-arm assert
0x6a0438, line 4556).
"""
import world

CASE = world.case(0x6A03F0, 188, 'CUIControlButtonWorldMapScroll', 'CUIControlButtonWorldMapScroll::AdjustValue')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 775},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 6, 'set': {'chitin.m_pEngineWorldMap.m_bMapDragging': 0, 'this.m_nID': 2}},
    'draw-4': {'seed': 12, 'set': {'chitin.m_pEngineWorldMap.m_bMapDragging': 0}},
    'worldmap-null': {'seed': 0, 'set': {'chitin.m_pEngineWorldMap': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
