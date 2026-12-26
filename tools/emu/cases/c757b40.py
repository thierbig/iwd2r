"""0x757B40 CGameSprite::Hide, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 126 of the 128
basic blocks of the original. Left out: 0x75803c needs the witness enemy
both deafened and blinded (its object fields are not reachable by a pin
from this call), and 0x75830b is the operator-new-returns-NULL tail of
the ITEM_EFFECT allocation (ours assumes new throws).
"""
import world

CASE = world.case(0x757B40, 2300, 'CGameSprite', 'CGameSprite::Hide', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), skip=('CAIObjectType::GetEnemyOf',), clean=True)

SETS = {
    'witness-0': {'seed': 869, 'set': {'GetNearest#0.ret': 2, 'this.m_derivedStats.m_disabledButtons[0]': 0}},
    'witness-1': {'seed': 8, 'set': {'GetNearest#0.ret': 2}},
    'witness-2': {'seed': 761, 'set': {'GetNearest#0.ret': 2}},
    'witness-3': {'seed': 9, 'set': {'GetNearest#0.ret': 2}},
    'witness-4': {'seed': 15, 'set': {'GetNearest#0.ret': 2}},
    'witness-5': {'seed': 18, 'set': {'GetNearest#0.ret': 2}},
    'chain-0': {'seed': 0, 'set': {
        'this.m_derivedStats.m_disabledButtons[0]': 0,
        'GetSelectedCharacter#0.ret': 3,
        'GetCharacterPortraitNum#0.ret': 3,
        'game.m_cButtonArray.m_nState': 0,
        'CWarp->GetSelectedCharacter#0.ret': 3,
    }},
    'chain-1': {'seed': 0, 'set': {
        'this.m_derivedStats.m_disabledButtons[0]': 1,
        'GetSelectedCharacter#0.ret': 3,
        'GetCharacterPortraitNum#0.ret': 3,
        'game.m_cButtonArray.m_nState': 0,
        'CWarp->GetSelectedCharacter#0.ret': 3,
    }},
    'chain-2': {'seed': 335, 'set': {
        'this.m_derivedStats.m_disabledButtons[0]': 0,
        'GetSelectedCharacter#0.ret': 3,
        'GetCharacterPortraitNum#0.ret': 3,
        'game.m_cButtonArray.m_nState': 0,
    }},
    'chain-3': {'seed': 996, 'set': {
        'this.m_derivedStats.m_disabledButtons[0]': 0,
        'GetSelectedCharacter#0.ret': 3,
        'GetCharacterPortraitNum#0.ret': 3,
        'game.m_cButtonArray.m_nState': 0,
    }},
    'chain-4': {'seed': 4, 'set': {
        'this.m_derivedStats.m_disabledButtons[0]': 0,
        'GetSelectedCharacter#0.ret': 3,
        'GetCharacterPortraitNum#0.ret': 3,
        'game.m_cButtonArray.m_nState': 0,
        'CWarp->GetSelectedCharacter#0.ret': 3,
    }},
    'chain-5': {'seed': 0, 'set': {
        'this.m_derivedStats.m_disabledButtons[0]': 0,
        'GetSelectedCharacter#0.ret': 3,
        'GetCharacterPortraitNum#0.ret': 3,
        'game.m_cButtonArray.m_nState': 0,
        'this.m_derivedStats.m_nSkills[9]': 0,
    }},
    'chain-6': {'seed': 0, 'set': {
        'this.m_derivedStats.m_disabledButtons[0]': 0,
        'GetSelectedCharacter#0.ret': 3,
        'GetCharacterPortraitNum#0.ret': 3,
        'game.m_cButtonArray.m_nState': 0,
        'FeedBack#0.ret': 0,
        'CWarp->GetSelectedCharacter#0.ret': 3,
        'rand#0.ret': 3,
        'ResetState#0.ret': 1,
    }},
    'chain-7': {'seed': 0, 'set': {
        'this.m_derivedStats.m_disabledButtons[0]': 0,
        'GetSelectedCharacter#0.ret': 3,
        'GetCharacterPortraitNum#0.ret': 3,
        'game.m_cButtonArray.m_nState': 0,
        'FeedBack#0.ret': 0,
        'CWarp->GetSelectedCharacter#0.ret': 3,
        'rand#0.ret': 3,
        'ResetState#0.ret': 1,
        'this.m_typeAI.m_nRace': 1,
    }},
    # no witness (GetNearest INVALID_INDEX): the light-adjusted stealth,
    # floored at 50 by the +10 term, must lose to the emu's fixed roll of
    # 45, so the skills go negative to take the 0x9984 loss arm at 0x7581c0
    'no-witness-loss': {'seed': 0, 'set': {
        'this.m_derivedStats.m_disabledButtons[0]': 0,
        'GetSelectedCharacter#0.ret': 3,
        'GetCharacterPortraitNum#0.ret': 3,
        'game.m_cButtonArray.m_nState': 0,
        'GetNearest#0.ret': -1,
        'this.m_derivedStats.m_nSkills[6]': -100,
        'this.m_derivedStats.m_nSkills[9]': -100,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
