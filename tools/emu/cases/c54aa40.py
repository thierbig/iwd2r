"""CSpell::CheckUsableBy (exe 0x54AA40) - thiscall(CGameSprite*), ret 4, BOOL.

May this character pick, learn or scribe the spell?  Reads the header's
"unusable by" bits (+0x1E, at 0x54AAAC) and the caster's class mask
(GetAIType, vtable +0x10; mask at +0x18).  In this order:

- 0x54AAD1 cleric 0x4:   usable unless bit 0x40000000
- 0x54AAEC druid 0x8:    usable unless bit 0x80000000
- 0x54AB07 sorcerer 0x200: usable unless bit 0x20000000
- 0x54AB23 not a wizard (0x400): usable
- wizard: the school byte (+0x25) must not be one the specialist gave up,
  then the specialist's own bit must be clear:
    0x40 abjurer 5 8 | 0x80 conjurer 6 | 0x100 diviner 2 | 0x200 enchanter 6 |
    0x400 illusionist 7 1 | 0x800 evoker 3 2 | 0x1000 necromancer 5 4 |
    0x2000 transmuter 7 1 | anything else: bit 0x4000 (0x54ACB7), no school
- 0x54ACBC-0x54ACCB returns TRUE when the chosen bit is clear.

The bits wanted by the priests and sorcerers are masked with 0xE0000000, those
of the wizards with 0x7FC0 (0x54ABD0), so a stray bit cannot leak across.

Not driven: a spell without a resource.  The exe then tests the sprite pointer
as if it were the bits (0x54AAB6); all callers check pRes first.
"""
import struct

CASE = {
    'name': 'CSpell::CheckUsableBy', 'short': 'CSpell::CheckUsableBy',
    'exe': 0x54AA40, 'ours': ('map', '?CheckUsableBy@CSpell@@QBEHPAVCGameSprite@@@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0x10, 'members': (),
    'field_mapped': False, 'returns': 'u32',
    'extra': {
        'demand_orig': 0x401A30, 'demand_ours': ('map', '?Demand@CResSpell@@QAEPAXXZ'),
        'release_orig': 0x401BA0, 'release_ours': ('map', '?Release@CResSpell@@QAEHXZ'),
        'assert_orig': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import spell_model
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    spec, mask = 0x80C, 0x18                 # exe 0x728570, 0x54AACE
    if side == 'ours':
        import layout
        spell_model.ours_offsets(ctx['pdb'])
        spec = layout.nested_offset(ctx['pdb'], 'CGameSprite', ('m_baseStats', 'm_specialization'))
        mask = layout.nested_offset(ctx['pdb'], 'CAIObjectType', ('m_nClassMask',))
    this, res, arg, vt, ai = (blk_alloc(n) for n in (0x10, 0x60, 4, 0x20, 0x40))
    sprite = blk_alloc(0x900)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [('pSprite', arg, 4, 'val')])
    m.uc.mem_write(arg, struct.pack('<I', 0 if inp.get('no_sprite') else sprite))
    m.set_this(0, struct.pack('<II8s', 0, res, spell_model.RESREF))
    spell_model.plant(m, side, ctx, res, data=spell_model.spl(
        unusable=inp.get('bits', 0), school=inp.get('school', 0)))
    m.uc.mem_write(sprite, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x10, struct.pack('<I', STUB_PAGE + 0xE00))
    m.uc.mem_write(sprite + spec, struct.pack('<I', inp.get('spec', 0)))
    m.uc.mem_write(ai + mask, struct.pack('<I', inp.get('cls', 0)))
    for name, addr, ret in (('GetAIType', STUB_PAGE + 0xE00, ai),
                            ('CResSpell::Demand', addrs['demand_' + side], 1),
                            ('CResSpell::Release', addrs['release_' + side], 0)):
        # action-less stubs take their return through default={'ret': ...}
        # (a top-level 'ret' key is dead: machine.py reads spec['default'])
        m.add_stub({'name': name, 'kind': 'code', 'addr': addr, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': ret}})
    m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, None], 'arg_cstr': [False, False, True, False]})
    return m


CLERIC, DRUID, SORCERER, WIZARD = 0x4, 0x8, 0x200, 0x400
SPECS = {'abjurer': 0x40, 'conjurer': 0x80, 'diviner': 0x100, 'enchanter': 0x200,
         'illusionist': 0x400, 'evoker': 0x800, 'necromancer': 0x1000, 'transmuter': 0x2000,
         'generalist': 0x4000, 'none': 0}
SETS = {'no-sprite': dict(no_sprite=1), 'fighter': dict(cls=0x10, bits=0xFFFFFFFF),
        'no-class': dict(cls=0), 'bard': dict(cls=2, bits=0xFFFFFFFF)}
for _n, _c, _b in (('cleric', CLERIC, 0x40000000), ('druid', DRUID, 0x80000000),
                   ('sorcerer', SORCERER, 0x20000000)):
    SETS[_n] = dict(cls=_c)
    SETS[_n + '-own-bit'] = dict(cls=_c, bits=_b)
    SETS[_n + '-other-bits'] = dict(cls=_c, bits=~_b & 0xFFFFFFFF)
    # refused as a priest, still a wizard
    SETS[_n + '-wizard'] = dict(cls=_c | WIZARD, bits=_b | 0x4000, spec=0x4000)
SETS['cleric-druid'] = dict(cls=CLERIC | DRUID, bits=0x40000000)
SETS['druid-sorcerer'] = dict(cls=DRUID | SORCERER, bits=0x80000000)
for _n, _s in SPECS.items():
    for _sch in range(0, 10):
        SETS[f'{_n}-school-{_sch}'] = dict(cls=WIZARD, spec=_s, school=_sch)
    SETS[_n + '-own-bit'] = dict(cls=WIZARD, spec=_s, bits=_s or 0x4000)
    SETS[_n + '-other-bits'] = dict(cls=WIZARD, spec=_s, bits=~(_s or 0x4000) & 0xFFFFFFFF)
# two specialisations at once match none of them
SETS['two-specs'] = dict(cls=WIZARD, spec=0xC0, school=5)
SETS['two-specs-bit'] = dict(cls=WIZARD, spec=0xC0, bits=0x4000)
SETS['high-spec'] = dict(cls=WIZARD, spec=0x10040, school=5)
