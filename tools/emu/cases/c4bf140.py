"""0x4BF140 CGameEffectImmunitySpell::Evaluate(this, CGameSprite*), __thiscall
ret 4 -- the condition tests that read only the sprite and its area.

Covered: 72, 73 (always TRUE), 74-77 (intelligence against the amount) and
88, 89 (the area type, WORD +0x40 of the area).  88 needs an area with neither
of bits 0 and 1 (0x4BFBCA, 0x4BFBD2), 89 one with both (0x4BFBFA, 0x4BFC02);
without an area both are FALSE.  The other conditions are read-only
(docs/evidence/4BF140.md).
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x4BF140, 'CGameEffectImmunitySpell', ('assert',), name='Evaluate',
               sig='QAEHPAVCGameSprite@@@Z')
SPRITE_AREA = 0x12


def build(side, inp, pe, addrs, ctx):
    m = fx.build(CASE, side, inp, pe, addrs)
    if 'area' in inp:
        kind = 0x40
        if side == 'ours':
            import layout
            from pathlib import Path
            kind = layout.nested_offset(Path(pe.path).with_suffix('.pdb'), 'CGameArea',
                                        ('m_header', 'm_areaType'))
        area = m._bump(0x200)
        m.uc.mem_write(area + kind, struct.pack('<H', inp['area']))
        m.set_arg('pSprite', SPRITE_AREA, struct.pack('<I', area))
    return m


SETS = {f'set-{f}-none': dict(eff=dict(m_dwFlags=f)) for f in (72, 73, 88, 89)}
SETS.update({f'set-{f}-area{a:x}': dict(eff=dict(m_dwFlags=f), area=a)
             for f in (88, 89) for a in (0, 1, 2, 3, 4, 0x43, 0xFFFC)})
SETS.update({f'set-{f}-int{i}': dict(eff=dict(m_dwFlags=f, m_effectAmount=10),
                                    spr={('derived', 0x56, 2): i})
             for f in (74, 75, 76, 77) for i in (9, 10, 11, -1)})
