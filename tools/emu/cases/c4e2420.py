"""0x4E2420 CUIControlTextDisplay::UnHighlightItem, in a made-up world (tools/emu/world.py).

5 sets reach all 7 basic blocks of the original. highlight-walk plants
m_posHighlightedItem (this+0xA82) = &n0 and n0/n1 data m_posBoss (+8) =
&n0 so the BossPos match at 0x4e2431/0x4e245a holds and the recolor
loop 0x4e2436 runs across both nodes (0x4e244c advance); n2 mismatches
so the walk exits through the break and both sides clear +
InvalidateRect identically.
"""
import world

CASE = world.case(0x4E2420, 82, 'CUIControlTextDisplay', 'CUIControlTextDisplay::UnHighlightItem')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
    'highlight-walk': {'seed': 0, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
