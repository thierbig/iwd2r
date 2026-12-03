"""0x531DF0 CProjectileSpear::CProjectileSpear(this) -- ammo projectile ctor,
byte-for-byte the Axe 0x531BE0 family shape (see c531be0.py for the stubbing
rationale) with "SPEAR"@0x8acf18 and vtable 0x84e3f4 (evidence
docs/evidence/531DF0.md).  Speed WORD +0x70 = m_speed*2 (`shl $1`,
0x531c6c-0x531c73 equivalent sites); same five flag stores, empty
m_fireSoundRef / m_sVisualEffect, two INVALID_INDEX ([0x851878]) tails,
eax = this.

SETS preseed m_speed with the edge values (0, small, -32768, 0xFFFF) that
exercise the *2 multiply wraparound.
"""

import struct

CASE = {
    'name': 'CProjectileSpear::CProjectileSpear',
    'short': 'CProjectileSpear::ctor',
    'exe': 0x531DF0,
    'ours': 'CProjectileSpear::CProjectileSpear',
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x2A0,
    'members': ('m_speed', 'm_callBackProjectile', 'm_fireSoundRef',
                'm_sVisualEffect', 'm_animation'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x52AD60,
              'base_ours': ('map', '??0CProjectileBAM@@QAE@VCResRef@@@Z'),
              'seqset_orig': 0x7AE290,
              'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
              'cstr_assign_orig': 0x7FCD57,
              'cstr_assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    off = ctx['off'][side]
    m.set_this(off['m_speed'], struct.pack('<H', inp['speed'] & 0xFFFF))
    m.set_this(off['m_animation'],
               struct.pack('<I', ctx['sent']['vidcell']))
    m.add_stub({'name': 'CProjectileBAM::CProjectileBAM', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['cstr_assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    return m


SETS = {
    'set1-speed0': dict(speed=0),
    'set2-speed-pos': dict(speed=3),
    'set3-speed-neg': dict(speed=-32768),          # WORD 0x8000: shl loses bit 15
    'set4-speed-max': dict(speed=0xFFFF),          # -1 as SHORT: 0xFFFE after shl
}
