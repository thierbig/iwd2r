"""0x4B4080 CGameEffectHideInShadows::ApplyEffect(this, CGameSprite*).

Flags 0 adds, 1 sets, 2 takes a percentage of the skill (Hide); duration type 9 goes to the bonus of its own.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B4080, 'CGameEffectHideInShadows')
build = t.builder(CASE)

SETS = t.control(t.skill(6, durations=(1, 9, 0x1000)))
