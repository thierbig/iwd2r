"""0x642FE0 CUIControlButtonMapAreaMap::OnLButtonClick, in a made-up world (tools/emu/world.py).

8 sets: 5 found by the search in that module and 3 written by hand; they reach
28 of the 28 basic blocks of the original.

'click-below-map' and 'narrow-map' (the click is arg0.0/arg0.4, a CPoint by
value) turn the two clamp arms of ConvertScreenToWorldCoords, which the
original inlines (0x643044: a map wider than the control; 0x643095: a click
below the map).

'odd-negative-view' decides what an older note left out as "halves of negative
numbers": the original halves the view with a shift (sar at 0x643130 and
0x643144: -3 becomes -2), ours divided (-3 became -1), so this set was a DIFF
in both coordinates before that was made a shift too.
"""
import world

CASE = world.case(0x642FE0, 414, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 13},
    'click-below-map': {'seed': 6, 'set': {'arg0.4': 5000}},
    'narrow-map': {'seed': 6, 'set': {'this.m_size.0': -4, 'arg0.0': -5000}},
    'odd-negative-view': {'seed': 4, 'set': {
        'this.m_pArea.m_cInfinity.rViewPort.0': 10,
        'this.m_pArea.m_cInfinity.rViewPort.4': 0,
        'this.m_pArea.m_cInfinity.rViewPort.8': 7,
        'this.m_pArea.m_cInfinity.rViewPort.12': -1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
