"""0x5BDFE0 CInfGame::sub_5BDFE0, in a made-up world (tools/emu/world.py).

17 sets, found by the search in that module plus two deciding sets for
the damage-width bug (dmg-wide, dmg-wide-4); they reach 135 of the 187
basic blocks of the original. The damage pickers (types 3/4) compare the
FULL 32-bit maxHP - hitPoints difference (movsx ebp/ax, sub at
0x5be4a2/0x5be5b3) against the SHORT-truncated stored best (movsx edx,bx
at 0x5be4a4/0x5be5b5) and store only the truncation (sub eax,ecx into
ebx at 0x5be4ce/0x5be5df, re-read movsx bx next round); ours truncated
the fresh damage to SHORT before the compare, and dmg-wide pins
maxHP=32767/hitPoints=-32768 on the second member (damage 65535, as
SHORT -1) with distinct portrait ids so the pick itself diverged (exe
0xde, ours 0x6f) until the fix. The sets that remain missed are the two
structural families: the dead INVALID_INDEX loads behind the per-use
bounds re-checks (mov ecx,ds:0x851878 - m_nCharacters cannot change
mid-loop and ours' GetCharacterId makes the same check), and join blocks
entered mid-TB by fallthrough from a not-taken jcc, which the TB-start
block hook never counts (proved executed by the disassembly pairs, e.g.
5be02a dead arm / 5be03c join).
"""
import world

CASE = world.case(0x5BDFE0, 2112, 'CInfGame', 'CInfGame::sub_5BDFE0', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), self='chitin.m_pObjectGame', clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 21, 'set': {'GetClassMaskLevel#0.ret': 2336}},
    'draw-1': {'seed': 4, 'set': {
        'arg0': 2,
        'GetShare#1.ret': 0,
        'GetShare#0.out2.m_derivedStats.m_nLevel': 1,
        'GetClassMaskLevel#0.ret': 4294967295,
    }},
    'draw-2': {'seed': 13, 'set': {
        'arg0': 5,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'GetShare#1.ret': 0,
        'GetShare#1.out2.m_typeAI.m_nGender': 1,
        'GetShare#1.out2.m_derivedStats.m_nLevel': 0,
    }},
    'draw-3': {'seed': 3, 'set': {'arg0': 6, 'chitin.m_pObjectGame.m_nCharacters': 3}},
    'draw-4': {'seed': 0, 'set': {'chitin.m_pObjectGame.m_nCharacters': 2}},
    'draw-5': {'seed': 7, 'set': {'arg0': 4}},
    'draw-6': {'seed': 0, 'set': {'arg0': 3, 'chitin.m_pObjectGame.m_nCharacters': 2}},
    'draw-7': {'seed': 13, 'set': {
        'arg0': 5,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'GetShare#1.ret': 0,
        'GetShare#1.out2.m_typeAI.m_nGender': 1,
    }},
    'draw-8': {'seed': 13, 'set': {'arg0': 5, 'chitin.m_pObjectGame.m_nCharacters': 1, 'GetShare#1.ret': 0}},
    'draw-9': {'seed': 3, 'set': {'arg0': 4, 'chitin.m_pObjectGame.m_nCharacters': 3}},
    'draw-10': {'seed': 0, 'set': {
        'arg0': 3,
        'chitin.m_pObjectGame.m_nCharacters': 2,
        'GetShare#0.out2.m_derivedStats.m_generalState': 2048,
    }},
    'draw-11': {'seed': 0, 'set': {'chitin.m_pObjectGame.m_nCharacters': 2, 'GetShare#0.ret': 5}},
    'draw-12': {'seed': 13, 'set': {
        'arg0': 5,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'GetShare#1.ret': 0,
        'GetShare#1.out2.m_derivedStats.m_generalState': 2048,
    }},
    'draw-13': {'seed': 21},
    'draw-14': {'seed': 23},
    # Deciding sets for the damage-width bug: the second member's fresh
    # damage 32767 - (-32768) = 65535 is positive as a full int but -1 as
    # the SHORT truncation ours used to compare; with distinct portrait
    # ids the pick itself diverged (exe 0xde / 0x6f, ours the other one).
    'dmg-wide': {'seed': 0, 'set': {
        'arg0': 3,
        'chitin.m_pObjectGame.m_nCharacters': 2,
        'chitin.m_pObjectGame.m_characterPortraits[0]': 111,
        'chitin.m_pObjectGame.m_characterPortraits[1]': 222,
        'GetShare#0.ret': 0,
        'GetShare#1.ret': 0,
        'GetShare#0.out2.m_derivedStats.m_generalState': 0,
        'GetShare#1.out2.m_derivedStats.m_generalState': 0,
        'GetShare#0.out2.m_derivedStats.m_nMaxHitPoints': 1000,
        'GetShare#0.out2.m_baseStats.m_hitPoints': 0,
        'GetShare#1.out2.m_derivedStats.m_nMaxHitPoints': 32767,
        'GetShare#1.out2.m_baseStats.m_hitPoints': -32768,
    }},
    'dmg-wide-4': {'seed': 0, 'set': {
        'arg0': 4,
        'chitin.m_pObjectGame.m_nCharacters': 2,
        'chitin.m_pObjectGame.m_characterPortraits[0]': 111,
        'chitin.m_pObjectGame.m_characterPortraits[1]': 222,
        'GetShare#0.ret': 0,
        'GetShare#1.ret': 0,
        'GetShare#0.out2.m_derivedStats.m_generalState': 0,
        'GetShare#1.out2.m_derivedStats.m_generalState': 0,
        'GetShare#0.out2.m_derivedStats.m_nMaxHitPoints': 1000,
        'GetShare#0.out2.m_baseStats.m_hitPoints': 0,
        'GetShare#1.out2.m_derivedStats.m_nMaxHitPoints': 32767,
        'GetShare#1.out2.m_baseStats.m_hitPoints': -32768,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
