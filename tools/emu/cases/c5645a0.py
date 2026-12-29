"""0x5645A0 IcewindCGameEffectDominate::ApplyEffect, in a made-up world (tools/emu/world.py).

17 sets: nine baseline seeds plus pins for every steering point of the
function - sub_586CF0 FALSE (release + early return), both portrait arms,
the m_numDice == -1 / m_sourceID share lane across switch cases 0-3 with
each allegiance pick (EA_ENEMY, EA_CHARMED_PC, EA_CONTROLLED, neutral),
and the failed CMessage95 allocation.  They reach 89 of the 90 basic
blocks of the original; 564a18 is the static action guard, which needs a
prior ApplyEffect call in the same process (the harness runs one call per
set, so it is uncountable here).
"""
import world

CASE = world.case(0x5645A0, 1586, 'IcewindCGameEffectDominate', 'IcewindCGameEffectDominate::ApplyEffect', real=('CGameObject::GetPos', 'CGameObject::GetAIType', 'CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 820, 'set': {'GetCharacterPortraitNum#1.ret': 4294967295}},
    'draw-1': {'seed': 12},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 27},
    'draw-4': {'seed': 44},
    'draw-5': {'seed': 13},
    'draw-6': {'seed': 18},
    'draw-7': {'seed': 26},
    'draw-8': {'seed': 37},
    # 0x564813/0x56483c: sub_586CF0 FALSE -> ReleaseShare + m_done + return TRUE
    'draw-9': {'seed': 820, 'set': {'sub_586CF0#0.ret': 0}},
    # 0x564917/0x564930: first portrait passes (default ret -1), second runs and fails
    'draw-10': {'seed': 820, 'set': {'GetCharacterPortraitNum#0.ret': 0}},
    # 0x564936: both portraits found -> bPartyCharm = 1
    'draw-11': {'seed': 820, 'set': {'GetCharacterPortraitNum#0.ret': 0,
                                     'GetCharacterPortraitNum#1.ret': 0}},
    # The switch arms test bl = nEnemyAlly: xor-bl at 0x5646f3, EA_ENEMY at
    # 0x5648b1 when pSource->GetAIType().m_nEnemyAlly (the GetShare out-object)
    # exceeds EA_GOODCUTOFF.  bl carries that pick only on the m_numDice == -1
    # path (cmp at 0x5646f5 -> 0x56478f -> GetShare); with any other m_numDice
    # the enemyTypeAI build at 0x564706 runs instead and bl is sub_761650's
    # return, so the sets pin m_numDice to -1 and a m_sourceID off the skip.
    # the m_numDice == -1 lane only reaches the switch when sub_586CF0 (the
    # 0x586bd0 Instance() helper at 0x56480f) answers nonzero: FALSE releases
    # the share and returns before the switch (jmp 0x564cad).  SUCCESS is the
    # byte at 0x85186c = 0; the pick at 0x5648a9 compares m_nEnemyAlly against
    # EA_GOODCUTOFF (0x847c3b = 30), EA_ENEMY (0x847c40 = 255).
    # 0x564bac through the taken jmp 0x564b45 (case 0, bl == EA_ENEMY)
    'draw-12': {'seed': 0, 'set': {'this.m_effectAmount': 0, 'this.m_numDice': 4294967295, 'this.m_dwFlags': 0,
                                   'this.m_sourceID': 0x1234, 'GetShare#0.ret': 0,
                                   'sub_586CF0#0.ret': 1,
                                   'GetShare#0.out2.m_typeAI.m_nEnemyAlly': 255}},
    # case 1's enemy remap (0x564b5d/0x564b63), same bl
    'draw-13': {'seed': 27, 'set': {'this.m_effectAmount': 0, 'this.m_numDice': 4294967295, 'this.m_dwFlags': 1,
                                    'this.m_sourceID': 0x1234, 'GetShare#0.ret': 0,
                                    'sub_586CF0#0.ret': 1,
                                    'GetShare#0.out2.m_typeAI.m_nEnemyAlly': 255}},
    # case 2 with an allegiance <= EA_GOODCUTOFF: bl stays 0, the EA_CONTROLLED
    # remap at 0x564ba6 runs
    'draw-14': {'seed': 44, 'set': {'this.m_effectAmount': 0, 'this.m_numDice': 4294967295, 'this.m_dwFlags': 2,
                                    'this.m_sourceID': 0x1234, 'GetShare#0.ret': 0,
                                    'sub_586CF0#0.ret': 1,
                                    'GetShare#0.out2.m_typeAI.m_nEnemyAlly': 0}},
    # 0x564bd0 through the taken jne 0x564bc4 (case 3, bl != 0)
    'draw-15': {'seed': 18, 'set': {'this.m_effectAmount': 0, 'this.m_numDice': 4294967295, 'this.m_dwFlags': 3,
                                    'this.m_sourceID': 0x1234, 'GetShare#0.ret': 0,
                                    'sub_586CF0#0.ret': 1,
                                    'GetShare#0.out2.m_typeAI.m_nEnemyAlly': 255}},
    # 0x564889: the operator new at 0x564882 fails (new#0 is the first
    # allocation of the run - the CMessage95 new at 0x564890); both sides
    # fall through AddMessage(NULL) and keep the allegiance pick
    'draw-16': {'seed': 0, 'set': {'this.m_effectAmount': 0, 'this.m_numDice': 4294967295, 'this.m_dwFlags': 0,
                                   'this.m_sourceID': 0x1234, 'GetShare#0.ret': 0,
                                   'sub_586CF0#0.ret': 1, 'new#0.ret': 0,
                                   'GetShare#0.out2.m_typeAI.m_nEnemyAlly': 255}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
