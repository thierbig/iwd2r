"""0x75E940 CGameSprite::GetCasterLevel(CSpell*, BYTE class, DWORD
specialization) -> SHORT (exe end 0x75EC1B, ret 0xC).

A fighter-like class (1, 5, 6, 9) answers its own level.  Otherwise the caster
class given, or all seven when it is 0, goes through GetSpellcasterClass with
the loop's own counter (0x75EB1C lea edx,[esp+0x18], incremented at 0x75EB9A):
a cleric's specialization adds 1, paladin and ranger count half from level 4 on,
and the highest level wins; 0 falls back to the main class, and the least answer
is 1.  Ours asked for the bard on every turn until 2026-12-25: the 'any-*' sets
DIFF on that build.

GetSpellcasterIndex and GetSpellcasterClass run for real; GetClassLevel answers
from the set by the class it is asked for.  The seven innate resrefs of caster
type 4 are not driven (CSpell's layout differs per side).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameSprite::GetCasterLevel',
    'short': 'GetCasterLevel',
    'exe': 0x75E940,
    'ours': 'CGameSprite::GetCasterLevel',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x1000,
    'members': ('m_derivedStats',),
    'field_mapped': True,
    'strings': [],
    'extra': {
        'kind_orig': 0x54AD90,
        'kind_ours': ('map', '?GetCasterType@CSpell@@QBEFXZ'),
        'level_orig': 0x447990,
        'level_ours': ('map', '?GetClassLevel@CDerivedStats@@QAEIH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    spell, cls, spec = blk_alloc(0x40), blk_alloc(4), blk_alloc(4)
    vt, typ = blk_alloc(0x100), blk_alloc(0x40)
    game, chitin = BLK_LO + 0x9000, BLK_LO + 0xE000    # past the sentinels
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('spell', spell, 0x40, 'val' if inp.get('null') else 'ref'),
                 ('class', cls, 4, 'val'), ('spec', spec, 4, 'val')])
    off = ctx['off'][side]
    game_off, class_off = 0x1C54, 8
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_off = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        class_off = layout.our_offsets(pdb, 'CAIObjectType')['m_nClass'][0]
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_off, struct.pack('<I', game))
    get_type = STUB_PAGE + 0xE00
    m.uc.mem_write(vt + 0x10, struct.pack('<I', get_type))
    m.set_this(0, struct.pack('<I', vt))
    m.uc.mem_write(typ + class_off, bytes([inp.get('main', 5)]))
    m.set_arg('class', 0, struct.pack('<I', inp.get('cls', 0)))
    m.set_arg('spec', 0, struct.pack('<I', inp.get('spec', 0)))

    def level(_m, raw):
        assert raw[0] == this + off['m_derivedStats']
        return inp['levels'].get(raw[1], 0), [raw[1]]

    m.add_stub({'name': 'GetAIType', 'kind': 'code', 'addr': get_type,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': typ}})
    m.add_stub({'name': 'GetCasterType', 'kind': 'code',
                'addr': addrs['kind_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp.get('kind', 1)}})
    m.add_stub({'name': 'GetClassLevel', 'kind': 'code',
                'addr': addrs['level_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': level})
    return m


BARBARIAN, BARD, CLERIC, DRUID, FIGHTER, MONK = 1, 2, 3, 4, 5, 6
PALADIN, RANGER, ROGUE, SORCERER, WIZARD = 7, 8, 9, 10, 11
SETS = {
    'no-spell': dict(null=1, levels={}),
    'fighter': dict(cls=FIGHTER, main=FIGHTER, levels={FIGHTER: 9}),
    'monk-is-a-rogue': dict(cls=MONK, main=ROGUE, levels={ROGUE: 4, MONK: 2}),
    'bard': dict(cls=BARD, levels={BARD: 6, WIZARD: 9}),
    'wizard': dict(cls=WIZARD, levels={WIZARD: 9}),
    'cleric-plain': dict(cls=CLERIC, levels={CLERIC: 5}),
    'cleric-domain': dict(cls=CLERIC, spec=0x8000, levels={CLERIC: 5}),
    'paladin-3': dict(cls=PALADIN, main=PALADIN, levels={PALADIN: 3}),
    'paladin-9': dict(cls=PALADIN, main=PALADIN, levels={PALADIN: 9}),
    'any-fighter-wizard': dict(main=FIGHTER, levels={FIGHTER: 10, WIZARD: 3}),
    'any-paladin': dict(main=PALADIN, levels={PALADIN: 8}),
    'any-bard-wizard': dict(main=WIZARD, levels={BARD: 1, WIZARD: 12}),
    'any-best-is-druid': dict(main=CLERIC, levels={CLERIC: 5, DRUID: 7, RANGER: 12}),
    'any-domain': dict(main=CLERIC, spec=0x8000, levels={CLERIC: 5, DRUID: 5}),
    'any-no-caster': dict(main=ROGUE, levels={ROGUE: 6}),
    'any-nothing': dict(main=ROGUE, levels={}),
}
