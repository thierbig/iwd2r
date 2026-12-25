"""0x54AA40 CSpell::CheckUsableBy(CGameSprite*).

Which casters may pick or scribe a spell. The sprite's class mask gives the
arm: cleric (4) against the spell's 0x40000000 bit, druid (8) against
0x80000000, sorcerer (0x200) against 0x20000000; a wizard (0x400) goes by the
specialization at sprite+0x80C, the spell's school (two banned schools per
specialist) and the spell's bit for that specialization, the universal wizard
(0x4000) included; anybody else may always use it.

The CSpell and CResSpell blobs are those of c54a9e0 (offsets equal on both
sides, asserted live there). CResSpell::Demand and Release are stubbed plain.
The sprite is a bare block with a vtable whose slot +0x10 (GetAIType) returns a
planted CAIObjectType. The NULL sprite assert is not driven.
"""

import struct

CASE = {
    'name': 'CSpell::CheckUsableBy',
    'short': 'CSpell::CheckUsableBy',
    'exe': 0x54AA40,
    'ours': 'CSpell::CheckUsableBy',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {'demand_orig': 0x401A30,
              'demand_ours': ('map', '?Demand@CResSpell@@QAEPAXXZ'),
              'release_orig': 0x401BA0,
              'release_ours': ('map', '?Release@CResSpell@@QAEHXZ')},
}

OFF_AITYPE = 0x110


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    res = blk_alloc(0x60)
    hdr = blk_alloc(0x74)
    sprite = blk_alloc(0x900)
    vt = blk_alloc(0x40)
    ai = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pSprite', sprite, 0x900, 'ref')])

    m.set_this(0, struct.pack('<II8s', 0, res, b'SPWI101\0'))
    m.set_this(res - this + 0x58, struct.pack('<II', hdr, 1))
    m.set_this(hdr - this + 0x1E, struct.pack('<I', inp['flags']))
    m.set_this(hdr - this + 0x25, bytes([inp['school']]))
    m.uc.mem_write(vt + 0x10, struct.pack('<I', STUB_PAGE + OFF_AITYPE))
    m.uc.mem_write(sprite, struct.pack('<I', vt))
    m.uc.mem_write(sprite + 0x80C, struct.pack('<I', inp['spec']))
    m.uc.mem_write(ai + 0x18, struct.pack('<I', inp['mask']))

    for nm, key in (('CResSpell::Demand', 'demand'),
                    ('CResSpell::Release', 'release')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::GetAIType', 'kind': 'code',
                'addr': STUB_PAGE + OFF_AITYPE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': ai}})
    return m


def _set(mask, spec=0, school=0, flags=0):
    return dict(mask=mask, spec=spec, school=school, flags=flags)


SETS = {
    'universal-free': _set(0x400, 0x4000, 5),
    'universal-barred': _set(0x400, 0x4000, 5, 0x4000),
    'universal-other-bits': _set(0x400, 0x4000, 5, 0xE0003FC0),
    'cleric-free': _set(0x4),
    'cleric-barred': _set(0x4, 0, 0, 0x40000000),
    'druid-barred': _set(0x8, 0, 0, 0x80000000),
    'sorcerer-barred': _set(0x200, 0, 0, 0x20000000),
    'fighter': _set(0x10, 0, 0, 0xFFFFFFFF),
    'cleric-wizard-barred-cleric': _set(0x404, 0x4000, 1, 0x40004000),
    'druid-wizard-free-druid': _set(0x408, 0x4000, 1, 0x40004000),
    'sorcerer-wizard-druid-bit': _set(0x600, 0x4000, 1, 0x80004000),
    'sorcerer-wizard-own-bit': _set(0x600, 0x4000, 1, 0x20004000),
}
# Every specialist: every school with the bit clear, one with it set.
for _spec in (0x40, 0x80, 0x100, 0x200, 0x400, 0x800, 0x1000, 0x2000):
    for _school in range(10):
        SETS['spec%04x-school%d' % (_spec, _school)] = _set(
            0x400, _spec, _school)
    SETS['spec%04x-barred' % _spec] = _set(0x400, _spec, 0, _spec)
