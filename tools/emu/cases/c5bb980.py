"""0x5BB980 CInfGame::UseMagicOnGround, in a made-up world (tools/emu/world.py).

9 sets: 7 found by the search in that module, plus two hand sets. They
reach all 73 basic blocks of the original.
"""
import world

CASE = world.case(0x5BB980, 2182, 'CInfGame', 'CInfGame::UseMagicOnGround', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 532},
    'draw-1': {'seed': 28, 'set': {'GetDeny#1.out2.m_currentUseButton.m_abilityId.m_itemType': 2}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 286},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 28},
    'draw-6': {'seed': 8},
    # DIFF while ours widened field_1E with its sign
    'class-word-negative': {'seed': 4, 'set': {'GetDeny#0.out2.m_currentUseButton.m_abilityId.field_1E': 65535, 'GetDeny#1.out2.m_currentUseButton.m_abilityId.field_1E': 65535, 'GetDeny#2.out2.m_currentUseButton.m_abilityId.field_1E': 65535}},
    # the itemType-5 arm 5bbff8..5bc00c: FireSpellPoint then jmp 5bc1c1 STRAIGHT
    # to the epilogue -- no AddAction, no m_interrupt ( addAction stays FALSE).
    # The random draws never produce m_itemType == 5.
    'fire-spell-point': {'seed': 28, 'set': {'GetDeny#0.out2.m_currentUseButton.m_abilityId.m_itemType': 5, 'GetDeny#1.out2.m_currentUseButton.m_abilityId.m_itemType': 5, 'GetDeny#2.out2.m_currentUseButton.m_abilityId.m_itemType': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
