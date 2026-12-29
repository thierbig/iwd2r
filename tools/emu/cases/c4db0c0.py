"""0x4DB0C0 CUIControlEditMultiLine::OnRButtonDown, in a made-up world (tools/emu/world.py).

6 sets: the five search draws (all click OUTSIDE the text rect) plus
'inside', which plants m_ptOrigin={0,0}, m_ptText={0,0}, m_size={100,100},
arg0={5,5}, m_bFocused=0 so x=5 and y=5 pass every signed bound of the
rect test (0x4db0f7..0x4db104) and control reaches 0x4DB106 -- the
cmp eax,edi / jl 0x4db108 that returns TRUE with no work for a click
inside the control. 14 of 14 basic blocks.
"""
import world

CASE = world.case(0x4DB0C0, 152, 'CUIControlEditMultiLine', 'CUIControlEditMultiLine::OnRButtonDown')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 34},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 9},
    'inside': {'seed': 5, 'set': {
        'this.m_bActive': 1,
        'arg0.0': 5,
        'arg0.4': 5,
        'this.m_ptOrigin.0': 0,
        'this.m_ptOrigin.4': 0,
        'this.m_ptText.0': 0,
        'this.m_ptText.4': 0,
        'this.m_size.0': 100,
        'this.m_size.4': 100,
        'this.m_bFocused': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
