"""0x4B7610 CGameEffectSkillTracking::ApplyEffect(this, CGameSprite*).

Flags 0 adds, 1 sets, 2 takes a percentage of the skill.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B7610, 'CGameEffectSkillTracking')
build = t.builder(CASE)

SETS = t.control(t.skill(15))
