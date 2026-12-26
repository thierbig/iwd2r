"""0x5FC080 CScreenConnection::ResetPopupPanel, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 38 of the 72
basic blocks of the original.
No set reaches the assertions at 0x5FC09B, 0x5FC112, 0x5FC139, 0x5FC194,
0x5FC1DA, 0x5FC22C, 0x5FC253, 0x5FC2DE. No set reaches 0x5FC185
(CUIManager::GetPanel), 0x5FC18E, 0x5FC1AC, 0x5FC1BA, 0x5FC1C2, 0x5FC1C5
(CUIPanel::GetControl), 0x5FC1D4, 0x5FC1F2, 0x5FC1FC
(CUIControlTextDisplay::SetTopString), 0x5FC204
(CScreenConnection::UpdateHelp), 0x5FC216, 0x5FC282 (CUIManager::GetPanel),
0x5FC28D (CUIPanel::GetControl), 0x5FC294 (CScreenConnection::UpdateHelp) and 3
further blocks.
"""
import world

CASE = world.case(0x5FC080, 708, 'CScreenConnection', 'CScreenConnection::ResetPopupPanel')

SETS = {
    'draw-0': {'seed': 12, 'set': {'arg0': 7}},
    'draw-1': {'seed': 20, 'set': {'arg0': 12}},
    'draw-2': {'seed': 11, 'set': {'arg0': 24}},
    'draw-3': {'seed': 1, 'set': {'arg0': 25}},
    'draw-4': {'seed': 2, 'set': {'arg0': 19}},
    'draw-5': {'seed': 8, 'set': {'arg0': 1}},
    'draw-6': {'seed': 15, 'set': {'arg0': 8}},
    'draw-7': {'seed': 16, 'set': {'arg0': 3}},
    'draw-8': {'seed': 24, 'set': {'arg0': 6}},
    'draw-9': {'seed': 11, 'set': {'arg0': 5}},
    'draw-10': {'seed': 11, 'set': {'arg0': 4}},
    'draw-11': {'seed': 3, 'set': {'arg0': 0}},
    'draw-12': {'seed': 4, 'set': {'arg0': 16}},
    'draw-13': {'seed': 1, 'set': {'arg0': 7, 'ResetImportPanel#0.ret': 2}},
    'draw-14': {'seed': 21, 'set': {'arg0': 24}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
