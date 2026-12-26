"""0x4B6250 CGameEffectSetAIScript::ApplyEffect(this, CGameSprite*).

The first application reads the script and gives it the level in the flags.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B6250, 'CGameEffectSetAIScript')
build = t.builder(CASE)

SETS = {f'{n}-{r.decode()}': {**s, 'res': r} for r in (b'', b'GOBARC') for n, s in t.grid(flags=(0, 5), amounts=(5,), durations=(1,), state=('clear',)).items()}
