"""0x4B89E0 CGameEffectMirrorImageRun::ApplyEffect(this, CGameSprite*).

The images state; a change of their number is announced by message; 0 images or a dead creature ends it.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B89E0, 'CGameEffectMirrorImageRun')
IMAGES = 0x140          # m_nMirrorImages in the derived stats
build = t.builder(CASE)

SETS = {
    f'{n}-now{v}-dead{d:x}-force{f}': {**s, 'spr': {**s['spr'], ('derived', IMAGES, 4): v, ('base', 0x18, 4): d}, 'sraw': {0x7292: (4, f)}}
    for v in (0, 3) for d in (0, 0x800, 0xF7FF) for f in (0, 1)
    for n, s in t.grid(flags=(0,), amounts=(0, 3, 259), durations=(1,), secondary=(1,), state=('clear',)).items()
}
