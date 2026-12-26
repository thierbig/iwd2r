"""0x6669E0 CUIControlButtonSinglePlayerModifyCharacterDelete::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 56 of the 77
basic blocks of the original.
No set reaches the assertions at 0x666A0F, 0x666A3B, 0x666A69. No set reaches
0x666BA7 (CNetwork::PeekSpecificMessage), 0x666BCD, 0x666BD5
(CBaldurMessage::HandleBlockingMessages), 0x666BE6
(CNetwork::FetchSpecificMessage), 0x666C11 (CBaldurMessage::OnSettingsFullSet),
0x666C2B, 0x666C31 (CNetwork::PeekSpecificMessage), 0x666C5A, 0x666C62,
0x666C66, 0x666C74, 0x666C86
(CMultiplayerSettings::GetCharacterControlledByPlayer), 0x666C8E, 0x666D43.
"""
import world

CASE = world.case(0x6669E0, 1122, 'CUIControlButtonSinglePlayerModifyCharacterDelete', 'CUIControlButtonSinglePlayerModifyCharacterDelete::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'chitin.m_pEngineSinglePlayer.field_458': 2,
        'GetCharacterStatus#0.ret': 1,
    }},
    'draw-1': {'seed': 37},
    'draw-2': {'seed': 37, 'set': {'Delete#0.ret': 0, 'chitin.cNetwork.m_nHostPlayer': 0}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 2, 'set': {
        'chitin.m_pEngineSinglePlayer.field_458': 2,
        'GetCharacterSlot#0.ret': 0,
        'GetCharacterStatus#0.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
