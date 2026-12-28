"""0x6A0940 CUIControlButtonWorldMapWorldMap::OnLButtonUp, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 10 of the 11
basic blocks of the original.
'worldmap-null' plants chitin.m_pEngineWorldMap = 0 (keeping
m_bActive/LBUTTON open) so the pWorldMap != NULL assertion at
0x6A097C (line 4740) fires on both sides.  The last unreached block
is the dead add esp,0x10 tail 0x6A0991 behind the noreturn
UtilAssert 0x780C00, undrivable.
"""
import world

CASE = world.case(0x6A0940, 100, 'CUIControlButtonWorldMapWorldMap', 'CUIControlButtonWorldMapWorldMap::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5, 'set': {'this.m_pPanel.m_pManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 1, 'set': {'this.m_nMouseButtons': 1}},
    'worldmap-null': {'seed': 1, 'set': {'this.m_nMouseButtons': 1, 'this.m_bActive': 1,
                                         'chitin.m_pEngineWorldMap': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
