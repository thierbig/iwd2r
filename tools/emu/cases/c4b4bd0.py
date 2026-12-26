"""0x4B4BD0 CGameEffectSkillUnsummon::ApplyEffect(this, CGameSprite*).

A creature outside the party is unsummoned: visual, message, out of the area.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B4BD0, 'CGameEffectSkillUnsummon')
build = t.builder(CASE)

SETS = {f'{n}-portrait{p}': {**s, 'ret': {'GetCharacterPortraitNum': p}} for p in (0, 5, 0xFFFF) for n, s in t.grid(flags=(0,), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',)).items()}
