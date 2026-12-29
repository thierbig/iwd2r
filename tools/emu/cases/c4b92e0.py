"""0x4B92E0 CGameEffectTeleport::ApplyEffect(this, CGameSprite*).

Flags 0 to the target point, 1 the source to the creature, 2 back to the saved
point, 3 source and creature change places (told to the others in a network game).

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B92E0, 'CGameEffectTeleport')
build = t.builder(CASE)

SETS = t.control({
    f'{n}-share{r}': {**s, 'ret': {'GetDeny': r}, 'raw': {0x84: (4, 300), 0x88: (4, 400)},
                      'spr': {('base', 0x2E4, 2): 1234, ('base', 0x2E6, 2): 4000, ('base', 0x2E8, 1): 15}}
    for r in (0, 1)
    for n, s in t.grid(flags=(0, 1, 2, 3, 4), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',)).items()
})

# Flags 2 also restores the saved facing: the original zero-extends the
# field_2E8 BYTE into the SHORT argument of SetDirection (movzx at 0x4b93df),
# so 255 means turn right by 255 steps, not one step to the left.
SETS['f2-dir255'] = {**SETS['f2-a5-d1-s1-clear-share0-prov0-player31'],
                     'spr': {**SETS['f2-a5-d1-s1-clear-share0-prov0-player31']['spr'],
                             ('base', 0x2E8, 1): 255}}
