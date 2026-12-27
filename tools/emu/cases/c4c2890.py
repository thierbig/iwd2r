"""0x4C2890 CPersistantEffect84C494::ApplyEffect, in a made-up world (tools/emu/world.py).

5 sets: 3 draws found by the search in that module plus two decision
sets.  All reach 8 of the 9 basic blocks of the original; the missed
block 0x4c293a is the failed-new arm (operator new returns NULL never
happens here), structural and undrivable.

'skip-max-eq' pins hitPoints == m_nMaxHitPoints so the exe's
`cmp ax,[ebx+0x924]; jge 0x4c2970` skip arm runs on both sides (a
`<=` in ours would run the body and DIFF the AddEffect trail).

'signed-neg-hp' pins hitPoints = -2 < m_nMaxHitPoints = 1: the exe
compare is signed (jge), so the heal arm runs; an unsigned compare in
ours would skip and DIFF.  Proves ours' signed `<`.
"""
import world

CASE = world.case(0x4C2890, 245, 'CPersistantEffect84C494', 'CPersistantEffect84C494::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 7},
    'skip-max-eq': {'seed': 0, 'set': {
        'arg0.m_baseStats.m_hitPoints': 10,
        'arg0.m_derivedStats.m_nMaxHitPoints': 10,
    }},
    'signed-neg-hp': {'seed': 0, 'set': {
        'arg0.m_baseStats.m_hitPoints': -2,
        'arg0.m_derivedStats.m_nMaxHitPoints': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
