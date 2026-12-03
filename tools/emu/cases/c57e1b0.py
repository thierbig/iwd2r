"""0x57E1B0 CProjectile85112C::CProjectile85112C().

The type-261 projectile's memberless leaf ctor (docs/evidence/57E1B0.md):
six instructions, no SEH frame, no arguments, a plain `ret` --
    push esi; mov esi,ecx; call 0x530790 (base CProjectile84D8B8 ctor);
    mov [esi],0x85112c; mov eax,esi; pop esi; ret      (0x57E1B0-0x57E1C1)
our port (src/CProjectile.cpp, the // 0x57E1B0 marker) is the empty-braces
`: CProjectile84D8B8() {}` delegate.

Base ctor stubbed on both sides (exe 0x530790, ours the map's
CProjectile84D8B8::CProjectile84D8B8), NOT inline_ok: the recorded call
(this) is the observable; vptr_norm zaps the per-image vtable store;
'ptr' compares the returned `this`. No stack args, this_size 0x192 (the
decoder's `push 0x192; call operator new` at 0x525D53). Each set prefills
the whole this block with a distinct garbage pattern via set_this: the
ctor must not READ any of it (a read would still be invisible, but an
asymmetric WRITE of any prefilled dword shows up as a write-list DIFF).
"""

import struct

CASE = {
    'name': 'CProjectile85112C::CProjectile85112C',
    'short': 'CProjectile85112C::ctor',
    'exe': 0x57E1B0,
    'ours': 'CProjectile85112C::CProjectile85112C',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x192,
    'members': (),
    'field_mapped': False,
    'extra': {'base_orig': 0x530790,
              'base_ours': ('map', 'CProjectile84D8B8::CProjectile84D8B8')},
    'vptr_norm': True,
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    # garbage-prefill the whole object before entry (set_this is host-side:
    # it does not fire the guest write hook, so it stays out of the compare)
    pattern = struct.pack('<I', inp['fill'])
    m.set_this(0, (pattern * (CASE['this_size'] // 4 + 1))[:CASE['this_size']])
    m.add_stub({'name': 'CProjectile84D8B8::CProjectile84D8B8',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': 0})
    return m


SETS = {
    # alternating-bit garbage: any byte copied to another offset shows up
    'set1-garbage-a': dict(fill=0xA1B2C3D4),
    # different phase: same guarantee, different pattern
    'set2-garbage-b': dict(fill=0x5E6F7081),
    # all-ones: the base ctor's field-clearing must still happen identically
    'set3-ones': dict(fill=0xFFFFFFFF),
    # zero-filled object (the Machine's own default): the plain baseline
    'set4-zero': dict(fill=0x00000000),
}
