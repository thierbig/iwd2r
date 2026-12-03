"""0x499B10 CGameEffect::~CGameEffect() -- empty body, real machinery.

Evidence + exe disasm: `mov dword ptr [ecx],0x848848; add ecx,0x124;
jmp 0x7a8e20` -- store the CGameEffect vptr, then tail-jump into the
CSound base-member destructor CSound::~CSound (0x7A8E20; the empty
C++ body compiles to the subobject chain).  Ours (src/CGameEffect.cpp,
our disasm @0x557E90) is byte-for-byte the same shape: vptr 0xC4FC84,
the same +0x124 CSound subobject offset, tail-jmp through ILT 0x40E043
into ??1CSound@@UAE@XZ.  The case hooks CSound's dtor on BOTH sides
with the same stub name (exe literal 0x7A8E20, ours via the map), so
the recorded call compares and the real SEH-heavy CSound body stays
out of scope; vptr_norm zeroes both image-range vptr values into
equal (this, 0, 4, 0) writes.  `this` needs no members; one set.
"""

CASE = {
    'name': 'CGameEffect::~CGameEffect',
    'short': 'CGameEffect::~CGameEffect',
    'exe': 0x499B10,
    'ours': 'CGameEffect::~CGameEffect',
    'convention': 'thiscall',
    'this_class': 'CGameEffect',
    'this_size': 0x1A0,         # exe max annotation 0x190 (+4)
    'members': (),
    'field_mapped': False,
    'extra': {'csound_orig': 0x7A8E20,
              'csound_ours': ('map', 'CSound::~CSound')},
    'returns': 'void',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['csound_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 0})
    return m


SETS = {
    'set1-default': dict(),
}
