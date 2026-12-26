"""0x4C42A0 CGameEffect::AddPortraitIcon(this, CGameSprite*).

The icon, unless it is there, and a new portrait.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C42A0, 'CGameEffect', name='AddPortraitIcon',
              sig='QAEXPAVCGameSprite@@H@Z', returns='void', args=1)


def tune(m, inp, addrs):
    """ours walks the list itself, so the icon is on it."""
    import effect_fixture as fx
    fx.plant_list(m, 'pSprite', fx.SPRITE_ICONS, [(m.lib.big_block(12), inp['icon'])])


build = t.builder(CASE, tune)

SETS = {
    f'icon{i}-there{f}': {'eff': {}, 'spr': {}, 'args': [('icon', i)], 'ret': {'IconFind': f}, 'icon': i if f else 77}
    for i in (0, 5, 200) for f in (0, 1)
}
