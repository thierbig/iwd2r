"""0x4B8850 CGameEffectMirrorImage::ApplyEffect(this, CGameSprite*).

Flags 0: 1d4 images more on the first application; 1: one reflected image.  At most 8.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B8850, 'CGameEffectMirrorImage')
IMAGES = 0x140          # m_nMirrorImages in the derived stats
build = t.builder(CASE)

SETS = {
    f'{n}-now{v}': {**s, 'spr': {**s['spr'], ('derived', IMAGES, 4): v}}
    for v in (0, 3, 7, 8, 9) for n, s in t.grid(flags=(0, 1, 2), amounts=(0, 2, 7, 12, -3), durations=(1,)).items()
}
