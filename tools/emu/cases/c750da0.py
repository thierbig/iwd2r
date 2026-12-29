"""0x750DA0 CGameSprite::Enemy, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; net-0/net-1 added to drive the
inlined InControl comparison arm (0x750DEA-0x750DF8) both ways: service
provider non-NULL with m_remotePlayerID != m_idLocalPlayer (both machines
skip the CMessageSpriteUpdate) and == (both build one and AddMessage it).
16 of 17 blocks; the one miss is 0x750E26, the operator-new-failure arm
(`new(0x10c)` returning NULL) -- dead in emulation, ours' new has no
null-return arm to mirror.
"""
import world

CASE = world.case(0x750DA0, 361, 'CGameSprite', 'CGameSprite::Enemy', clean=True)

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_timedEffectList.m_posCurrent': 0,
        'this.m_equipedEffectList.m_posCurrent': 0,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_timedEffectList.m_posCurrent': 0,
        'this.m_equipedEffectList.m_posCurrent': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_timedEffectList.m_posCurrent': 0,
        'this.m_equipedEffectList.m_posCurrent': 0,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_timedEffectList.m_posCurrent': 0,
        'this.m_equipedEffectList.m_posCurrent': 0,
    }},
    # net-0/net-1 drive the inlined InControl comparison arm (0x750DEA-0x750DF8),
    # dead with the clean plant: the exe gate is
    # [0x8cf6d8]+0x96e != 0 && [+0x104c] == [esi+0x62] -- SP is
    # cNetwork.m_nServiceProvider (+0x1C at CChitin+0x952) and +0x104c is
    # cNetwork.m_idLocalPlayer (+0x6FA); ours calls CGameObject::InControl
    # (src/CGameObject.cpp:661) which reads the same members. net-0: remote
    # != local -> both machines skip the CMessageSpriteUpdate; net-1: equal ->
    # both build one and AddMessage it (same path draw-0..3 already run via
    # SP == SERV_PROV_NULL).
    'net-0': {'seed': 11, 'set': {
        'this.m_remotePlayerID': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'chitin.cNetwork.m_idLocalPlayer': 2,
        'this.m_timedEffectList.m_posCurrent': 0,
        'this.m_equipedEffectList.m_posCurrent': 0,
    }},
    'net-1': {'seed': 11, 'set': {
        'this.m_remotePlayerID': 3,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'chitin.cNetwork.m_idLocalPlayer': 3,
        'this.m_timedEffectList.m_posCurrent': 0,
        'this.m_equipedEffectList.m_posCurrent': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
