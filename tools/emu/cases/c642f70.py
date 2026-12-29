"""0x642F70 CUIControlButtonMapAreaMap::OnLButtonUp, in a made-up world (tools/emu/world.py).

6 sets; the first four were found by the search in that module, the last two are
written by hand. They reach all 10 basic blocks of the original together.
'draw-4' has the point inside the control, so OnLButtonClick is called
(0x642FBC), the block the seeds miss; the two trailing flags are set before,
so their clearing is seen. 'draw-5' has the point on the far corner
(x = origin.x + size.cx, y = origin.y + size.cy): both edges are inclusive
(the jg 0x642FB1 and 0x642FBA stay). The early return (0x642FD4) is the
seeds'.
"""
import world

CASE = world.case(0x642F70, 104, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 13, 'set': {
        'this.field_71E': 1, 'this.field_71F': 1, 'this.field_720': 1, 'this.m_bActive': 1,
        'this.m_nMouseButtons': 1, 'this.m_ptOrigin.0': 0, 'this.m_ptOrigin.4': 0,
        'this.m_size.0': 100, 'this.m_size.4': 100, 'arg0.0': 50, 'arg0.4': 50}},
    'draw-5': {'seed': 13, 'set': {
        'this.field_71E': 1, 'this.field_71F': 1, 'this.field_720': 1, 'this.m_bActive': 1,
        'this.m_nMouseButtons': 1, 'this.m_ptOrigin.0': 0, 'this.m_ptOrigin.4': 0,
        'this.m_size.0': 100, 'this.m_size.4': 100, 'arg0.0': 100, 'arg0.4': 100}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
