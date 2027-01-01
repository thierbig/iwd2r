"""0x55FF40 IcewindCGameEffectSummon::SetSummonAllegiance, in a made-up world
(tools/emu/world.py).

5 sets, found by the search in that module; they reach 26 of the 26 basic
blocks of the original. The effect field_190 picks the side: 1 uses the
summoner's IcewindMisc::sub_585310 result as the ally flag (== 1), 2 is its
negation (!= 1), 0 returns before touching the sprite; the two copied
CAIObjectType values (GetAIType and the live type at sprite+0x3DFA) carry the
side into the start type and live type, and the bAlly arm also calls
CInfGame::AddCharacterToAllies before the SetAIType vtable call.
"""
import world

CASE = world.case(0x55FF40, 498, 'IcewindCGameEffectSummon', 'IcewindCGameEffectSummon::SetSummonAllegiance')

SETS = {
    'draw-0': {'seed': 2, 'fix': {}},
    'draw-1': {'seed': 0, 'set': {'this.field_190': 2}, 'fix': {}},
    'draw-2': {'seed': 0, 'fix': {}},
    'draw-3': {'seed': 2, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-4': {'seed': 0, 'set': {'this.field_190': 1}, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
