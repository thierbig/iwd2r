"""0x4D6120 CUIControlSlider::OnLButtonDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 30 of the 30
basic blocks of the original.
draw-6 pins the slider geometry and the click so the track click lands on
the knob's current value: x=50 in m_rTrack (0,0,100,8), m_nKnobJumpWidth
10, m_nValue 5, so (x + 10/2 - 0) / 10 == 5 and the update arm at 4d62f8
is skipped -- 4d62f1 (mov eax,1; jmp end) is the no-op arm for a track
click that does not move the value, the one block the seed draws never
picked.  m_nKnobOffsetY 1000 keeps the knob rect (top = 1000 - 5, expand
THUMB_SIZE_EXPAND(5,5)) clear of y=4 whatever the stubbed GetFrameSize
returns, so the knob-hit arm at 4d6213 stays out of the way too.
"""
import world

CASE = world.case(0x4D6120, 603, 'CUIControlSlider', 'CUIControlSlider::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 701, 'set': {'this.m_nRenderCount': 1}},
    'draw-1': {'seed': 34, 'set': {'this.m_nRenderCount': 2}},
    'draw-2': {'seed': 0, 'set': {'this.m_nRenderCount': 1}},
    'draw-3': {'seed': 3, 'set': {'this.m_nRenderCount': 2}},
    'draw-4': {'seed': 38, 'set': {'this.m_nRenderCount': 2}},
    'draw-5': {'seed': 1, 'set': {'this.m_nRenderCount': 1}},
    'draw-6': {'seed': 0, 'set': {
        'this.m_bActive': 1, 'this.m_bKnobEnabled': 1,
        'this.m_ptOrigin.0': 0, 'this.m_ptOrigin.4': 0,
        'this.m_nKnobOffsetX': 0, 'this.m_nKnobOffsetY': 1000,
        'this.m_nKnobJumpWidth': 10, 'this.m_nValue': 5,
        'this.m_rTrack.0': 0, 'this.m_rTrack.4': 0,
        'this.m_rTrack.8': 100, 'this.m_rTrack.12': 8,
        'arg0.0': 50, 'arg0.4': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
