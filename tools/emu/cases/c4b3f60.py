"""0x4B3F60 CGameEffectSkillStealth::ApplyEffect(this, CGameSprite*).

Flags 0 adds, 1 sets, 2 takes a percentage of the skill (Move Silently); duration
type 9 goes to the bonus of its own.  Flags 1 with a permanent effect changes
nothing (0x4B3FFE).

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B3F60, 'CGameEffectSkillStealth')
build = t.builder(CASE)

SETS = t.control(t.skill(9, durations=(1, 9, 0x1000)))
