"""0x63B6D0 CScreenLoad::OnKeyDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 32 of the 66
basic blocks of the original.
No set reaches 0x63B7BF, 0x63B7CE, 0x63B7D9, 0x63B7DE, 0x63B7E8, 0x63B7ED,
0x63B7F7, 0x63B802 (CUIManager::GetPanel), 0x63B80D (CUIPanel::GetControl),
0x63B814, 0x63B81D, 0x63B822, 0x63B82C, 0x63B837 (CUIManager::GetPanel) and 20
further blocks.
"""
import world

CASE = world.case(0x63B6D0, 586, 'CScreenLoad', 'CScreenLoad::OnKeyDown')

SETS = {
    'draw-0': {'seed': 503, 'set': {'this.m_pVirtualKeysFlags[2]': 27, 'arg0': 8}},
    'draw-1': {'seed': 18, 'set': {
        'arg0': 3,
        'this.m_pVirtualKeysFlags[0]': 97,
        'this.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-2': {'seed': 0, 'set': {'arg0': 3}},
    'draw-3': {'seed': 2, 'set': {'arg0': 3, 'this.m_pVirtualKeysFlags[1]': 27}},
    'draw-4': {'seed': 2, 'set': {'arg0': 3, 'this.m_pVirtualKeysFlags[2]': 97}},
    'draw-5': {'seed': 13, 'set': {'arg0': 8}},
    'draw-6': {'seed': 3, 'set': {'arg0': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
