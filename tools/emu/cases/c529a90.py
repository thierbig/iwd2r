"""0x529A90 CProjectile84DA4C::CProjectile84DA4C(this, CResRef) -- pure
forwarding ctor.

Vanilla: `mov eax,[esp+8]; push esi; mov esi,ecx; mov ecx,[esp+8];
push eax; push ecx; mov ecx,esi; call 0x52AD60
(CProjectileBAM::CProjectileBAM); mov [esi],0x84DA4C; mov eax,esi;
pop esi; ret 8` -- the by-value 8-byte CResRef is re-pushed as the base
ctor's two stack dwords, then the vtable lands and EAX returns this.
Ours (src/CProjectileBAM.h:233): CProjectile84DA4C(CResRef resRef) :
CProjectileBAM(resRef) {} -- the leaf adds no members, so the only own
write is the vtable store on both sides, normalized by vptr_norm (the
vtables differ: exe 0x84DA4C vs our own image).

The base ctor is stubbed on both sides (exe 0x52AD60; ours the exact
mangled single-arg ctor -- a plain 'CProjectileBAM::CProjectileBAM'
lookup would prefix-match a copy ctor too) with the two CResRef dwords
compared as call args; ret 'ecx' so its return normalizes to 'this'
both sides.  thiscall, callee pops 8 on both; returns 'ptr'.
"""

import struct

CASE = {
    'name': 'CProjectile84DA4C::CProjectile84DA4C',
    'short': 'CProjectile84DA4C::ctor',
    'exe': 0x529A90,
    'ours': 'CProjectile84DA4C::CProjectile84DA4C',
    'convention': 'thiscall',
    'this_class': 'CProjectile84DA4C',
    'this_size': 0x2B0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'base_orig': 0x52AD60,
              'base_ours': ('map', '??0CProjectileBAM@@QAE@VCResRef@@@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    d0 = blk_alloc(4)
    d1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('ref_d0', d0, 4, 'val'), ('ref_d1', d1, 4, 'val')])
    m.set_arg('ref_d0', 0, struct.pack('<I', inp['ref_d0']))
    m.set_arg('ref_d1', 0, struct.pack('<I', inp['ref_d1']))
    m.add_stub({'name': 'CProjectileBAM::CProjectileBAM', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    return m


SETS = {
    'set1-resref': dict(ref_d0=0x11223344, ref_d1=0x005566AA),
    'set2-zeroes': dict(ref_d0=0, ref_d1=0),
    'set3-ones': dict(ref_d0=0xFFFFFFFF, ref_d1=0x80000001),
}
