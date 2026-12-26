"""0x5E0880 CScreenCharacter::ResetPopupPanel, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 20 of the 50
basic blocks of the original.
No set reaches the assertions at 0x5E0897, 0x5E0927. No set reaches 0x5E090A
(CGameSprite::GetNextHatedRacesSlot), 0x5E0915
(CGameSprite::GetNextHatedRacesSlot), 0x5E0922, 0x5E0940
(CScreenCharacter::UpdateHelp), 0x5E096C, 0x5E097E
(CScreenCharacter::ResetScriptPanel), 0x5E0986, 0x5E098B
(CScreenCharacter::ResetBiographyPanel), 0x5E0997, 0x5E09BE
(CScreenCharacter::ResetExportPanel), 0x5E09CA, 0x5E09CF
(CScreenCharacter::ResetAppearancePanel), 0x5E09DC, 0x5E09E1
(CScreenCharacter::ResetCustomPortraitsPanel) and 11 further blocks.
"""
import world

CASE = world.case(0x5E0880, 521, 'CScreenCharacter', 'CScreenCharacter::ResetPopupPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 14},
    'draw-5': {'seed': 15},
    'draw-6': {'seed': 1, 'set': {'this+0x30.GetPanel(0x34).m_nID': 54}},
    'draw-7': {'seed': 2},
    'draw-8': {'seed': 26},
    'draw-9': {'seed': 38},
    'draw-10': {'seed': 14, 'set': {'ResetSpellsPanel#0.ret': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
