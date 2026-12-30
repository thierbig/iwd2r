"""0x566080 IcewindCGameEffectTurnUndead::ApplyEffect, in a made-up world (tools/emu/world.py).

9 sets: seven search draws plus two hand-steered sets through the
m_dwFlags == 4 refresh branch (0x5660f9: the non-immune arm 0x566142 in
both its IsEvil halves), which the search draws never reach; they reach
48 of the 52 basic blocks of the original. The immune arm 0x566113 has no
set: the original keeps its share on the turner there and ours gives it
back (a DEVIATION). The other misses 0x56625b/0x56631f/0x566362 are the
operator-new failure arms — the allocator stub never returns NULL.
"""
import world

CASE = world.case(0x566080, 864, 'IcewindCGameEffectTurnUndead', 'IcewindCGameEffectTurnUndead::ApplyEffect', real=('CalculateTurnUndeadFinalSourceRoll', 'CGameObject::GetObjectType'), clean=True)

SETS = {
    'draw-0': {'seed': 24},
    'draw-1': {'seed': 24, 'set': {'this.m_dwFlags': 2}},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 15, 'set': {'this.m_dwFlags': 3, 'this.m_secondaryType': 2}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 18},
    # The m_dwFlags == 4 refresh branch: nLevel = GetLevel(pTurner) is
    # compared (0x56610f cmp esi,eax / 0x566111 jle) against the real-run
    # CalculateTurnUndeadFinalSourceRoll; a level of -1000 forces the jle
    # into the non-immune arm whatever the roll is, and IsEvil#0 picks
    # which of the two m_dwFlags rewrites (0x566153 evil / 0x566167 other)
    # feeds the switch.
    'refresh-evil': {'seed': 24, 'set': {'this.m_dwFlags': 4,
                                         'GetLevel#0.ret': -1000}},
    'refresh-notevil': {'seed': 24, 'set': {'this.m_dwFlags': 4,
                                            'GetLevel#0.ret': -1000,
                                            'IsEvil#0.ret': 0}},
}

# The turner is a creature. Ours asks its type and turns to the effect's source
# when it is not (a DEVIATION; Undead Ward leaves 0 in m_numDice), the
# original never looks.
for inp in SETS.values():
    inp.setdefault('set', {})['GetShare#0.out2.m_objectType'] = 49


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
