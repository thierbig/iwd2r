"""0x575CD0 CProjectileArea8505F4::CProjectileArea8505F4(this, WORD nRadius)
-- forwarding ctor with a radius argument (Mold Touch, SPLSTATE_MOLD_TOUCH).

Vanilla: `mov eax,[esp+4]; push esi; mov esi,ecx; push eax; call 0x56edd0
(CProjectileArea::CProjectileArea); mov [esi],0x8505f4; mov eax,esi;
pop esi; ret 4` -- the radius is re-pushed to the base ctor, then the
vtable lands and EAX = this.  Ours (src/CProjectileArea.h:537) is the
empty forwarding body `CProjectileArea8505F4(WORD nRadius) :
CProjectileArea(nRadius) {}`.

The base ctor is stubbed on both sides (exe 0x56EDD0; ours the exact
mangled WORD ctor ??0CProjectileArea@@QAE@G@Z), NOT inline_ok so the
radius argument is compared on every call; ret 'ecx' so its return
normalizes to 'this'.  field_mapped through CProjectileArea (the leaf
adds no members).  thiscall, callee pops 4 on both; returns 'ptr'.
Radius edges: 0, the real 265, and 0xffff.
"""

import struct

CASE = {
    'name': 'CProjectileArea8505F4::CProjectileArea8505F4',
    'short': 'CProjectileArea8505F4::ctor',
    'exe': 0x575CD0,
    'ours': 'CProjectileArea8505F4::CProjectileArea8505F4',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': ('m_nRadius',),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x56EDD0,
              'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    nrad = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nRadius', nrad, 4, 'val')])
    m.set_arg('nRadius', 0, struct.pack('<I', inp['nRadius']))
    m.add_stub({'name': 'CProjectileArea::CProjectileArea', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    return m


SETS = {
    'set1-real-265': dict(nRadius=265),
    'set2-zero': dict(nRadius=0),
    'set3-max': dict(nRadius=0xFFFF),
}
