"""0x4D5000 CUIControlButton::OnRButtonUp, in a made-up world (tools/emu/world.py).

4 sets: the three search draws plus 'inside', which plants m_ptOrigin={0,0},
m_size={100,100}, arg0={5,5}, m_bActive=1, m_nMouseButtons=2 (RBUTTON) so
x=5,y=5 pass every signed bound of the inlined IsOver rect test
(0x4d5037..0x4d505f: jl left / jl top / jg left+cx / jg top+cy) and control
reaches 0x4D5061 -- the vtable slot 0x70 OnRButtonClick call (empty ret on
both sides: exe 0x778900, ours an empty body). 10 of 10 basic blocks.
"""
import world

CASE = world.case(0x4D5000, 111, 'CUIControlButton', 'CUIControlButton::OnRButtonUp')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    # click inside an active button with the right button held: passes all
    # four signed bounds of the inlined IsOver, so the not-taken jg at
    # 0x4d505f falls into the OnRButtonClick vcall at 0x4D5061.
    'inside': {'seed': 13, 'set': {
        'this.m_bActive': 1,
        'this.m_nMouseButtons': 2,
        'arg0.0': 5,
        'arg0.4': 5,
        'this.m_ptOrigin.0': 0,
        'this.m_ptOrigin.4': 0,
        'this.m_size.0': 100,
        'this.m_size.4': 100,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
