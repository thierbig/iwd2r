"""0x69A430 CScreenWorldMap::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

4 sets; they reach all 10 basic blocks of the original.
0x69A45C is the je 0x69a43b target behind the m_pChatDisplay
(CUIControlTextDisplay* at this+0x1046) null-check; with it non-null the
block only runs as mid-TB fallthrough (never counts). chat-null pins it
NULL so the je is taken: both sides then skip the UpdateTextDisplay call
and agree call-for-call.
"""
import world

CASE = world.case(0x69A430, 122, 'CScreenWorldMap', 'CScreenWorldMap::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 4},
    'chat-null': {'seed': 0, 'set': {'this.m_pChatDisplay': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
