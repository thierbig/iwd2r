"""0x531570 CProjectileBoulder::CProjectileBoulder(this) -- boulder
projectile ctor, the Axe 0x531BE0 family shape (see c531be0.py for the
stubbing rationale) with "BOULDER"@0x8ad0cc and vtable 0x84e1d4, declared
src/CProjectileBAM.h:103 (evidence docs/evidence/531570.md; caller
DecodeProjectile type 375, news 0x2a0).  The family's one deviation: speed
WORD +0x70 = m_speed*3/2 computed as `movswl` sign-extend, `lea (%eax,%eax,2)`,
`cltd; sub %edx,%eax; sar $1,%eax` -- division truncating toward zero
(static_cast<SHORT>(m_speed*3/2)), stored as a WORD.  Negative edges prove
the toward-zero truncation (-32768 -> -49152 -> -49152/2 = -24576 = 0xA000;
asm rounds the other way only for the /2 of a non-sign-matched remainder,
which *3 always avoids: (3*v) is even iff v is even, odd v gives remainder
+1 or -1 never 2).

SETS preseed m_speed with the edge values (0, small, -32768, 0xFFFF) that
exercise the *3/2 truncate-toward-zero wraparound.
"""

import struct

CASE = {
    'name': 'CProjectileBoulder::CProjectileBoulder',
    'short': 'CProjectileBoulder::ctor',
    'exe': 0x531570,
    'ours': 'CProjectileBoulder::CProjectileBoulder',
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
    'set2-speed-pos': dict(speed=3),               # 9/2 = 4 (toward zero)
    'set3-speed-neg': dict(speed=-32768),          # -98304/2 = -49152 -> 0xA000
    'set4-speed-max': dict(speed=0xFFFF),          # -3/2 = -1 (toward zero)
}
