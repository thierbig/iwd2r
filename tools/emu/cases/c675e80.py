"""0x675E80 CScreenStore::UpdateRentRoomPanel, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 65 of the 80
basic blocks of the original.
No set reaches the assertions at 0x676093, 0x6760F0, 0x67623C, 0x676268. No set
reaches 0x6761F6 (CUIControlTextDisplay::RemoveAll), 0x6761FD
(CBaldurEngine::FetchString), 0x67620C (CBaldurEngine::UpdateText), 0x676226,
0x67623A.

Left out: the original hands the room's flag bit (1, 2, 4, 8) to SetEnabled,
ours TRUE.
"""
import world

CASE = world.case(0x675E80, 1064, 'CScreenStore', 'CScreenStore::UpdateRentRoomPanel')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 2, 'set': {'this.m_dwRoomType': 3}},
    'draw-3': {'seed': 0, 'set': {'this.m_pMainPanel.GetControl(0x1).m_nID': 10}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 23},
    'draw-7': {'seed': 24},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
