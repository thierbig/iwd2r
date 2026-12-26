"""0x4B5BF0 CGameEffectDisease::sub_4B5BF0(this, CGameSprite*).

Blinding sickness: STR and DEX -3, blind, icon 8, and -4 to armor class and
attack; on the first pass one damage effect for the creature with flag bit 2
set (0x4B5D4B), or the effect ends when its source is gone.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4B5BF0, 'CGameEffectDisease', ('assert', 'icon', 'share', 'message', 'damage'), name='sub_4B5BF0',
               sig='QAEXPAVCGameSprite@@@Z', returns='void', vptr_norm=True)


def build(side, inp, pe, addrs, ctx):
    m = fx.build(CASE, side, inp, pe, addrs)
    fx.source(m, addrs, side, inp.get('share', 0))
    return m


SETS = {
    'set1-later': dict(eff=dict(m_secondaryType=0)),
    'set2-first': dict(eff=dict(m_secondaryType=1, m_spellLevel=5, m_sourceID=0x31)),
    'set3-no-source': dict(eff=dict(m_secondaryType=1, m_sourceID=0x32), share=2),
}
