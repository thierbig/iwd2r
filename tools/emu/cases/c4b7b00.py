"""0x4B7B00 CGameEffectXP::ApplyEffect(this, CGameSprite*).

Flags 0 adds, 1 sets, 2 takes a percentage; permanent in the header, timed in the derived stats.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B7B00, 'CGameEffectXP')
build = t.builder(CASE)

SETS = {
    f'{n}-xp{v}': {**s, 'spr': {**s['spr'], ('base', 0x10, 4): v}}
    for v in (0, 65000, 30000000, -7)
    for n, s in t.grid(flags=(0, 1, 2, 3), amounts=(5, -20, 150, 70000), secondary=(1,), state=('clear',)).items()
}
