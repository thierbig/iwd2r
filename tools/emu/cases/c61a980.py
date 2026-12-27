"""0x61A980 CUIControlButtonCharGenSkillsPlusMinus::AdjustValue, in a made-up world (tools/emu/world.py).

20 sets: the search's five draws plus steered ones that sweep the
control-ID switch (paired byte table 0x61ac9c; one set per
still-missing skill-index arm), enter the GetDeny retry loop (SHARED
then SUCCESS), take the plus arm at 0x61ab7c and fire the line-11731
assert with m_nID 36.  They reach 46 of the 50 basic blocks.
0x61a9db/0x61aa55 are dead tails after the noreturn asserts;
0x61aa3f is the assert's push/call block the block hook never counts
(the assert itself fires: two EQUAL(assert) verdicts); 0x61abbc needs
a nonzero pointer at [engine+0x53e] on the object behind
[chitin+0x1c64], which no set key names.
"""
import world

CASE = world.case(0x61A980, 664, 'CUIControlButtonCharGenSkillsPlusMinus', 'CUIControlButtonCharGenSkillsPlusMinus::AdjustValue')

SETS = {
    'draw-0': {'seed': 744, 'set': {'this.m_nID': 22}},
    'draw-1': {'seed': 268},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 744, 'set': {
        'this.m_nID': 22,
        'GetDeny#0.out2.m_startTypeAI.m_nEnemyAlly': 15927,
        'GetDeny#0.out2.m_startTypeAI.m_nClassMask': 65535,
        'GetDeny#0.out2.m_startTypeAI.m_nSpecific': 1,
    }},
    'draw-4': {'seed': 744, 'set': {'this.m_nID': 22, 'GetDeny#0.out2.m_startTypeAI.m_nAvClass': 0}},
    # m_nID sweep over the second switch (0x61aa3f byte table 0x61ac9c): the
    # plus/minus control IDs map to skill indices 0..10 through a non-identity
    # table, so a spread of IDs covers the distinct arms 0x61a9f8..0x61aa38.
    'id-14': {'seed': 91, 'set': {'this.m_nID': 14, 'GetSkillValue#1.ret': 200}},
    'id-15': {'seed': 91, 'set': {'this.m_nID': 15, 'GetSkillValue#1.ret': 200}},
    'id-17': {'seed': 93, 'set': {'this.m_nID': 17}},
    # table is paired (14,15->idx0, 16,17->idx1, ...): one ID per still-missing
    # pair picks up the arms the first sweep missed (18->2, 24->5, 30->8).
    'id-18': {'seed': 91, 'set': {'this.m_nID': 18}},
    'id-24': {'seed': 91, 'set': {'this.m_nID': 24}},
    'id-30': {'seed': 91, 'set': {'this.m_nID': 30}},
    'id-20': {'seed': 91, 'set': {'this.m_nID': 20}},
    'id-23': {'seed': 95, 'set': {'this.m_nID': 23}},
    'id-26': {'seed': 96, 'set': {'this.m_nID': 26}},
    'id-29': {'seed': 97, 'set': {'this.m_nID': 29}},
    'id-32': {'seed': 98, 'set': {'this.m_nID': 32}},
    'id-35': {'seed': 99, 'set': {'this.m_nID': 35}},
    # IDs 36..39 fall out of the second switch table -> the line-0x2dd3 assert
    # at 0x61aa3f (the first switch's table still accepts 36-39, so this is
    # the assert that fires).
    'id-36-assert': {'seed': 100, 'set': {'this.m_nID': 36}},
    # GetDeny retry loop head 0x61aa71: first call comes back SHARED (4), the
    # retry then gets SUCCESS (0) and the function continues.
    'deny-retry': {'seed': 101, 'set': {'this.m_nID': 22, 'GetDeny#0.ret': 4, 'GetDeny#1.ret': 0}},
    # Plus arm 0x61ab7c: switch bool 0 (this.m_nID's arm), spare-points local
    # > 0, and the sprite's current skill value below the engine's spent score.
    'plus-arm': {'seed': 744, 'set': {'this.m_nID': 22, 'GetSkillValue#1.ret': 200}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
