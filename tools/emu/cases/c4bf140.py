"""0x4BF140 CGameEffectImmunitySpell::Evaluate(this, CGameSprite*), __thiscall
ret 4 -- the condition tests that read only the sprite and its area.

Covered: 0 (FALSE), 63 (TRUE), 72, 73 (always TRUE), 43/44 (the sprite id
against m_sourceID, inline [spr+0x5c] vs [esi+0x10c] at 0x4BF565/0x4BF583),
66/67 (the deafened spell state bit 38 -> BYTE derived+0xf0 mask 0x40,
0x4BF8A3/0x4BF8B3), 68/69 (STATE_SUMMONED_CREATURE 0x10000000 in the general
state dword, 0x4BF8CF/0x4BF8E2), 64/65 (GetRace() == 160 -- the exe has two
byte-identical affirmative handlers, 0x4BF87F/0x4BF891), 70/71 (GetRace()
!=/== 184, 0x4BF901/0x4BF91F -- 71 is a real race test, not the INT fold of
74), 74-77 (intelligence against the amount), 86/87 (inlined IsDay/IsDawn
over [game+0x1b78] with the 108000/27000/31500/94500 table) and 88, 89 (the
area type, WORD +0x40 of the area).  88 needs an area with neither of bits 0
and 1 (0x4BFBCA, 0x4BFBD2), 89 one with both (0x4BFBFA, 0x4BFC02); without an
area both are FALSE.  The helper-thunk conditions (1-40, 53-62, 80-85, 90-93)
run real both-side code and stay read-only (docs/evidence/4BF140.md); 78/79
reach the obsolete-IF_BARD_SKALD asserts (0x4BF9EF/0x4BFA13 -> 0x780C00).
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x4BF140, 'CGameEffectImmunitySpell', ('assert', 'chitin'),
               name='Evaluate', sig='QAEHPAVCGameSprite@@@Z')
SPRITE_AREA = 0x12
RACE_SLOT = 0x10          # exe: call [eax+0x10] = CGameObject::GetAIType
RACE_BYTE = 6             # exe: cmp BYTE [eax+6] = CAIObjectType::GetRace


def build(side, inp, pe, addrs, ctx):
    from machine import STUB_PAGE
    m = fx.build(CASE, side, inp, pe, addrs)
    if 'race' in inp:
        # a planted CAIObjectType whose race byte the GetAIType stub hands out
        ot = m._bump(0x20)
        m.uc.mem_write(ot + RACE_BYTE, struct.pack('<B', inp['race']))
        vt = m._bump(0x200)
        magic = STUB_PAGE + 0x800
        m.uc.mem_write(vt + RACE_SLOT, struct.pack('<I', magic))
        m.add_stub({'name': 'GetAIType', 'kind': 'code', 'addr': magic,
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': ot}})
        m.set_arg('pSprite', 0, struct.pack('<I', vt))
    if 'tick' in inp:
        off = fx.game_offset(pe, side, 0x1B78, 'm_worldTime', 'm_gameTime')
        m.uc.mem_write(m.game + off, struct.pack('<I', inp['tick']))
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
SETS.update({'set-0-false': dict(eff=dict(m_dwFlags=0)),
             'set-63-true': dict(eff=dict(m_dwFlags=63))})
SETS.update({f'set-{f}-{w}': dict(eff=dict(m_dwFlags=f, m_sourceID=0x77 if w == 'eq' else 0x78))
             for f in (43, 44) for w in ('eq', 'ne')})
SETS.update({f'set-{f}-{w}': dict(eff=dict(m_dwFlags=f),
                                 spr={('derived', 0xF0, 1): 0x40 if w == 'deaf' else 0x0B})
             for f in (66, 67) for w in ('deaf', 'bit')})
SETS.update({f'set-{f}-{w}': dict(eff=dict(m_dwFlags=f),
                                 spr={('derived', 0, 4):
                                      0x10000000 if w == 'set' else 0x20000000})
             for f in (68, 69) for w in ('set', 'other')})
SETS.update({f'set-{f}-ot{r:x}': dict(eff=dict(m_dwFlags=f), race=r)
             for f in (64, 65, 70, 71) for r in (0xA0, 0xB8)})
SETS.update({f'set-{f}-tick{t}': dict(eff=dict(m_dwFlags=f), tick=t)
             for f in (86, 87) for t in (10000, 27000, 31500, 40000, 94500)})
