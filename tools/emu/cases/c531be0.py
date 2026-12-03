"""0x531BE0 CProjectileAxe::CProjectileAxe(this) -- ammo projectile ctor,
family shape shared with Spear 0x531DF0 / Bolt 0x531360 / Dart 0x531790 /
Boulder 0x531570 (evidence docs/evidence/531BE0.md).

Vanilla: builds a temp CResRef("AXE") through 0x78A9D0 (stack temp, real on
both sides), forwards it BY VALUE to the CProjectileBAM base ctor 0x52AD60
(stubbed both sides: 2 dword args, pop 8, ret ecx), stamps vtable 0x84E36C,
calls m_animation->SequenceSet(0) 0x7AE290, sets +0x1BE=1 +0x1C2=0 +0x1C6=0
+0x1D4=0 WORD +0x1D8=16, m_fireSoundRef(+0x152)="" via CResRef::operator=
0x78AD40 (real on both sides: writes the 8-byte zero buffer), speed WORD
+0x70 = m_speed*2 (`shl`), +0x7A = [0x851878] (INVALID_INDEX, verified
0xffffffff in the image; ours lowers the static const immediate -- same
value), m_sVisualEffect(+0x17E)="" via VC6 CString::operator= 0x7FCD57,
+0x182 = [0x851878], eax = this.

Stubbing:
- base ctor: NOT inline_ok -- the by-value CResRef dwords must agree, which
  also pins that both temp ctors zero-pad the 8-byte buffer.
- SequenceSet: NOT inline_ok -- preseeding m_animation = sentinel vidcell on
  both sides pins the member offset through the recorded `this` argument.
- CString operator=: 'assign_ecx' + deref=False + inline_ok on BOTH sides
  -- the exe's real 0x7FCD57 reads the refcount header at m_pchData-4 and
  the zeroed member would fault (machine.py documents this exact use);
  ours stores EmptyData().  This is the operator=(const char*) shape: the
  char* argument IS the stored value (deref=False stores it directly,
  deref'ing would read the 3 literal-pool bytes after the NUL, which the
  exe pools as 0 and ours does not -- a fixture artifact, not a code
  difference).  Both real implementations store an own-image string
  pointer (exe literal / ours Empty() singleton), which vptr_norm zaps,
  so the compared content is the store-at-offset itself.
- CResRef ctor/operator=: real, un-stubbed -- stack temps and zero-filled
  8-byte member buffers compare through state alone.

field_mapped through CProjectileBAM (the named members both the exe body
touches and ours writes: m_speed, m_animation preseeds; m_fireSoundRef,
m_sVisualEffect, m_callBackProjectile write lanes); the unnamed
+0x1BE/+0x1C2/+0x1C6/+0x1D4/+0x1D8 stores compare at raw offsets.
SETS preseed m_speed with the edge values (0, small, -32768, 0xFFFF) that
exercise the *2 multiply wraparound.
"""

import struct

CASE = {
    'name': 'CProjectileAxe::CProjectileAxe',
    'short': 'CProjectileAxe::ctor',
    'exe': 0x531BE0,
    'ours': 'CProjectileAxe::CProjectileAxe',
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
    # the zeroed CString member would fault the real operator= on both
    # sides (exe reads the m_pchData-4 header; see machine.py docstring):
    # primitive store; deref=False = operator=(const char*) shape (the
    # char* arg is the stored value), own-image pointers normalized by
    # vptr_norm/inline_ok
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
