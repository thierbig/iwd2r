"""0x5F8610 CUIControlButtonCharacterSkillsPlusMinus::AdjustValue, in a made-up world (tools/emu/world.py).

19 sets: the six the search found (34/47 blocks) plus steered ones for the
tails the search missed. GetSkillId's unpinned stub default (-13) indexes
m_storedSkills out of bounds into seed-dependent bytes, so every set that
runs past the dec guard pins GetSkillId#0.ret and the cells it reads.

- dec-pinned / deny-retry: the m_nExtraSkillPoints += tail and the
  GetDeny SHARED retry head (GetDeny#0 SHARED, GetDeny#1 SUCCESS).
- inc-pinned: the SetSkillValue / m_nExtraSkillPoints -= tail.
- popup-null: empty m_lPopupStack; both sides then take the exe's
  NULL-tail block at 0x5f880d and read the panel id from address 0x20
  (the exe falls through its own NULL test into the load, ours derefs
  GetTopPopup() the same way).
- off-2..off-8: one set per switch arm still missed (m_nID 18..31);
  GetSkillValue#0.ret 0 short-circuits the dec guard.
- assert-id: m_nID 35 asserts in both switches (exe lines 18527/18548).

The two assert arms (0x5f863e/0x5f8654, 0x5f86ad/0x5f86c3) and the retry
head are otherwise unreachable.
"""
import world

CASE = world.case(0x5F8610, 572, 'CUIControlButtonCharacterSkillsPlusMinus', 'CUIControlButtonCharacterSkillsPlusMinus::AdjustValue')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 17, 'GetSkillValue#0.ret': 65535}},
    'draw-1': {'seed': 13, 'set': {'GetSkillCost#0.ret': 3}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 0, 'set': {
        'this.m_nID': 17,
        'GetSkillValue#0.ret': 65535,
        'chitin.m_pEngineCharacter.m_nTopSkill': 19,
    }},
    'draw-5': {'seed': 0, 'set': {
        'this.m_nID': 17,
        'GetSkillValue#0.ret': 65535,
        'ReleaseDeny#0.ret': 1,
        'GetSkillId#0.ret': 0,
        'chitin.m_pEngineCharacter.m_storedSkills[11]': 3,
    }},
    'dec-pinned': {'seed': 530, 'set': {
        'this.m_nID': 17,
        'GetSkillId#0.ret': 3,
        'GetSkillValue#0.ret': 65535,
        'GetSkillValue#1.ret': 5,
        'chitin.m_pEngineCharacter.m_storedSkills[3]': 1,
    }},
    'deny-retry': {'seed': 530, 'set': {
        'this.m_nID': 17,
        'GetDeny#0.ret': 4,
        'GetDeny#1.ret': 0,
        'GetSkillId#0.ret': 3,
        'GetSkillValue#0.ret': 65535,
        'GetSkillValue#1.ret': 5,
        'chitin.m_pEngineCharacter.m_storedSkills[3]': 1,
    }},
    'inc-pinned': {'seed': 530, 'set': {
        'this.m_nID': 16,
        'GetSkillId#0.ret': 3,
        'GetSkillValue#0.ret': 4,
        'GetSkillCost#0.ret': 2,
        'chitin.m_pEngineCharacter.m_nExtraSkillPoints': 10,
    }},
    'popup-null': {'seed': 530, 'set': {
        'this.m_nID': 14,
        'GetSkillValue#0.ret': 0,
        'chitin.m_pEngineCharacter.m_lPopupStack.m_pNodeTail': 0,
        'chitin.m_pEngineCharacter.m_lPopupStack.m_pNodeHead': 0,
    }},
    'off-2': {'seed': 530, 'set': {'this.m_nID': 18, 'GetSkillValue#0.ret': 0}},
    'off-3': {'seed': 530, 'set': {'this.m_nID': 20, 'GetSkillValue#0.ret': 0}},
    'off-4': {'seed': 530, 'set': {'this.m_nID': 22, 'GetSkillValue#0.ret': 0}},
    'off-5': {'seed': 530, 'set': {'this.m_nID': 24, 'GetSkillValue#0.ret': 0}},
    'off-6': {'seed': 530, 'set': {'this.m_nID': 26, 'GetSkillValue#0.ret': 0}},
    'off-7': {'seed': 530, 'set': {'this.m_nID': 28, 'GetSkillValue#0.ret': 0}},
    'off-8': {'seed': 530, 'set': {'this.m_nID': 30, 'GetSkillValue#0.ret': 0}},
    'off-8-dec': {'seed': 530, 'set': {'this.m_nID': 31, 'GetSkillValue#0.ret': 0}},
    'assert-id': {'seed': 530, 'set': {'this.m_nID': 35}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
