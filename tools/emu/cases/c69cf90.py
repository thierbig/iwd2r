"""0x69CF90 CScreenWorldMap::InvalidateArea, in a made-up world (tools/emu/world.py).

4 sets; they reach all 11 basic blocks of the original.
0x69D0D5 is the CUIPanel::InvalidateRect (0x4D3810) arm: it runs only when the
area rect (shifted by -m_ptMapView, then +m_pMapControl->m_ptOrigin) intersects
the control rect non-emptily; with the seed presets the intersection is the
empty rect (IsRectNull true), so the block only runs as mid-TB fallthrough of a
not-taken jne (never counts).  intersect pins area rect (0,0,100,100) and
control rect (0,0,50,50) so both sides call InvalidateRect with (0,0,50,50).
"""
import world

CASE = world.case(0x69CF90, 352, 'CScreenWorldMap', 'CScreenWorldMap::InvalidateArea')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    # 0x69D0D5: the !rDirty.IsRectNull() arm -> m_pMapControl->m_pPanel->InvalidateRect.
    'intersect': {'seed': 1, 'set': {
        'this.m_aAreaRect.0x8': 1,
        'this.m_aAreaRect.0x4.0x0': 0,
        'this.m_aAreaRect.0x4.0x4': 0,
        'this.m_aAreaRect.0x4.0x8': 100,
        'this.m_aAreaRect.0x4.0xc': 100,
        'this.m_ptMapView.0': 0,
        'this.m_ptMapView.4': 0,
        'this.m_pMapControl.m_ptOrigin.0': 0,
        'this.m_pMapControl.m_ptOrigin.4': 0,
        'this.m_pMapControl.m_size.0': 50,
        'this.m_pMapControl.m_size.4': 50,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
