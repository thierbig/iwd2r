"""0x4E5270 CUIControlScrollBar::NeedRender, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach all 9
basic blocks of the original.
draw-4 drives the chain the earlier sets missed (m_bActive=1, both buttons'
NeedRender answered 0, m_nRenderCount=0): it runs past both not-taken jne
(4e528e, 4e529d) into 0x4E5290/0x4E529B, then the `cmp WORD PTR [esi+0x52],ax`
falls through 4e529f to `xor eax,eax` and returns 0x0 -- both virtual calls
record and the records are identical on both sides.
"""
import world

CASE = world.case(0x4E5270, 64, 'CUIControlScrollBar', 'CUIControlScrollBar::NeedRender')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 0, 'set': {
        'this.m_bActive': 1,
        'CUIControlButtonScrollBar->NeedRender#0.ret': 0,
        'CUIControlButtonScrollBar->NeedRender#1.ret': 0,
        'this.m_nRenderCount': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
