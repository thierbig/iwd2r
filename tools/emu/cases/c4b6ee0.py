"""0x4B6EE0 CGameEffectSkillTraps::ApplyEffect(this, CGameSprite*).

Flags 0 adds, 1 sets, 2 takes a percentage of the skill.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B6EE0, 'CGameEffectSkillTraps')
build = t.builder(CASE)

SETS = t.control(t.skill(12))
