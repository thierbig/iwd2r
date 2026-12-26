"""0x4A74B0 CGameEffectCON::ApplyEffect(this, CGameSprite*).

Flags 0 adds, 1 sets, 2 takes a percentage, any other asserts.  A permanent
effect (duration type 1) changes the creature header, clamped to 1..40, and
ends; a timed one goes through the best-bonus rule (flags 0) or stores the
derived score.  m_done is 0 on entry, as for every effect still in a list.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A74B0, 'CGameEffectCON')
build = t.builder(CASE)

SETS = t.scores(base=0x262, best=0x130, eff=dict(m_done=0))
