"""0x69A0A0 CScreenWorldMap::OnKeyDown, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 42 of the 68
basic blocks of the original.
No set reaches the assertions at 0x69A0BA, 0x69A2A2, 0x69A2DD, 0x69A34E,
0x69A373. No set reaches 0x69A0F1, 0x69A24D (CUIManager::ForceToolTip),
0x69A254, 0x69A285, 0x69A28F, 0x69A31B, 0x69A32B, 0x69A335, 0x69A33C
(CUIManager::GetPanel), 0x69A348, 0x69A366 (CUIPanel::GetControl), 0x69A36F,
0x69A38D (CUIManager::SetCapture), 0x69A3B0.
"""
import world

CASE = world.case(0x69A0A0, 792, 'CScreenWorldMap', 'CScreenWorldMap::OnKeyDown')

SETS = {
    'draw-0': {'seed': 3, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 68}},
    'draw-1': {'seed': 25, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_bInControl': 1,
    }},
    'draw-2': {'seed': 25, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'this.m_nEngineState': 0,
    }},
    'draw-3': {'seed': 0, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 38}},
    'draw-4': {'seed': 19, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 44}},
    'draw-5': {'seed': 10, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 40,
        'this.m_bMapDragging': 0,
    }},
    'draw-6': {'seed': 25, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'this.m_nEngineState': 4294967287,
    }},
    'draw-7': {'seed': 1, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 73}},
    'draw-8': {'seed': 25, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_nEngineState': 25,
    }},
    'draw-9': {'seed': 27, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 44}},
    'draw-10': {'seed': 31, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 44}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
