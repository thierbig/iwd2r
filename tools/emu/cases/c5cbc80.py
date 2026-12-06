"""0x5CBC80 CResInfTile::CResInfTile(BOOLEAN a1, BOOLEAN a2).

exe body (0x5cbc80..0x5cbd2f, listing-verified against docs/evidence/
5CBC80.md -- the doc's Ghidra snippet shows `in_ECX+0x1c`, which is the
a2 STACK SLOT; the real read/write is [esi+0x70] m_nVRamFlags, matching
the src/CInfinity.h comment):
    call 0x780650  CResTile::CResTile (base, ecx=this)
    cl = a2 ([esp+0x1c]); al = [esi+0x70]
    setne/xor/and/xor dance -> cl = al with bit0 = (a2 != 0)
    mov [esi], 0x85198c                  derived vtable
    mov [esi+0x64], -1                   m_nVRamTile
    and cl, 0xfd; mov [esi+0x70], cl     m_nVRamFlags (bit1 cleared)
    mov eax, [0x84eddc]; mov [esi+0x68], eax   m_renderCode = .rdata
                                               zero TILE_CODE, ours
                                               CVisibilityMap::
                                               EXPLORED_FULL {0,0,0,0}
    al = a1 ([esp+0x18]); if a1: operator new(0x64) 0x7fc95b -> base
         ctor 0x780650 on it -> m_pDualTileRes; new NULL -> m_pDualTileRes
         = 0; else m_pDualTileRes = 0
    dwFlags: [esi+4] = ([esi+4] & ~2) | 1
    ret 8, eax = this

ours (src/CInfinity.cpp:783, 0x65e980 in this build): same shape -- base
ctor called through the 0x412a12 thunk (real call), m_nVRamFlags via
`al & 0xfc | setne(a2)` (same value, register-only difference), reads
its own zeroed EXPLORED_FULL const at 0xc7b97c, news through the 0x408733
thunk.  The preserved m_nVRamFlags bits 2-7 are UNINITIALISED in the
original (CResTile::CResTile never writes +0x70) -- kept defect; the case
seeds the byte explicitly so preservation is observable, which is the
behaviour under test, not a step-around.

Stub plan -- identical stub NAME per side so the call streams compare
(c495ad0 template):
  CResTile::CResTile (base ctor): thiscall nargs 0 'plain' -- stubbed
    BOTH sides; nothing of the base body is needed (the derived code
    re-writes the vtable and every field the function reads).
  operator new: cdecl nargs 1 'bump_new' inline_ok (exe pushes 0x64,
    ours sizeof(CResTile); sizes are NOT compared, the returned bump
    block is).

vptr_norm zaps the per-image derived-vtable store (exe 0x85198c, ours
0xc5eae8).  Stack/TIB writes (EH bookkeeping, cookie, fs:[0]) drop in
non-strict runs.

Sets drive: both a1 arms x both a2 polarities, the operator-new NULL
arm, m_nVRamFlags bit-preservation edges (0x84 -> 0x85, 0xFF -> 0xFE,
0x7F -> 0x7F, 0xAB -> 0xA8, 0x55 -> 0x54), dwFlags clear-bit1/set-bit0
edges (0x2 -> 0x1, 0xFFFFFFFF -> 0xFFFFFFFD), and an overwrite guard
(m_nVRamTile/m_renderCode/m_pDualTileRes pre-seeded -- all rewritten).
"""

import struct

CASE = {
    'name': 'CResInfTile::CResInfTile',
    'short': 'CResInfTile::ctor',
    'exe': 0x5CBC80,
    'ours': ('map', '??0CResInfTile@@QAE@EE@Z'),
    'convention': 'thiscall',
    'this_class': 'CResInfTile',
    'this_size': 0x74,
    'members': ('dwFlags', 'm_nVRamTile', 'm_renderCode',
                'm_pDualTileRes', 'm_nVRamFlags'),
    'field_mapped': False,
    'extra': {'base_orig': 0x780650,
              'base_ours': ('map', '??0CResTile@@QAE@XZ'),
              'new_orig': 0x7FC95B,
              'new_ours': ('map', '??2@YAPAXI@Z')},
    'vptr_norm': True,
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(0x74, ctx['our_end'])
    this = blk_alloc(size)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('a1', a1, 4, 'val'), ('a2', a2, 4, 'val')])
    m.set_arg('a1', 0, struct.pack('<I', inp['a1']))
    m.set_arg('a2', 0, struct.pack('<I', inp['a2']))

    # pre-seed: the ctor reads m_nVRamFlags (uninit in the original) and
    # dwFlags; the other two prove overwrite
    m.set_this(off['m_nVRamFlags'], struct.pack('<B', inp['vflags']))
    m.set_this(off['dwFlags'], struct.pack('<I', inp['dwflags']))
    m.set_this(off['m_nVRamTile'], struct.pack('<i', inp['vtile']))
    m.set_this(off['m_renderCode'], struct.pack('<I', inp['render']))
    m.set_this(off['m_pDualTileRes'], struct.pack('<I', inp['dual']))

    m.add_stub({'name': 'CResTile::CResTile',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': 0})
    if inp.get('new_null'):
        m.add_stub({'name': 'operator new',
                    'kind': 'code', 'addr': addrs['new_' + side],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'plain', 'ret': 0})
    else:
        m.add_stub({'name': 'operator new',
                    'kind': 'code', 'addr': addrs['new_' + side],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'ret': 0,
                    'inline_ok': True, 'action': 'bump_new'})
    return m


W = dict(a1=1, a2=1, vflags=0x84, dwflags=0x2, vtile=0x1234,
         render=0x56789ABC, dual=0xDEADBEEF, new_null=False)

SETS = {
    # a1 hot, a2 hot: dual tile allocated, VRamFlags 0x84 -> 0x85
    's01-alloc-flag-set': dict(W),
    # a1 hot, a2 zero, seed 0xFF: bit0 AND bit1 cleared -> 0xFE
    's02-alloc-flag-clear': dict(W, a2=0, vflags=0xFF),
    # a1 zero (NULL arm), a2 hot, seed 0x00: VRamFlags -> 0x01
    's03-null-flag-set': dict(W, a1=0, vflags=0x00),
    # both zero, seed 0xAB: bits 2-7 kept, low bits cleared -> 0xA8
    's04-null-flag-clear': dict(W, a1=0, a2=0, vflags=0xAB),
    # operator new returns NULL: m_pDualTileRes = 0 (both images' je arm)
    's05-new-null': dict(W, new_null=True),
    # bit0 already set + a2 hot: 0x7F stays 0x7F (idempotence)
    's07-flag-idempotent': dict(W, vflags=0x7F),
    # dwFlags 0xFFFFFFFF -> 0xFFFFFFFD (only bit1 clears, bit0 already set)
    's08-dwflags-neg': dict(W, dwflags=0xFFFFFFFF, vflags=0x55),
    # overwrite guard, a1 zero: vt/render/dual seeds all rewritten
    # (dual -> 0), VRamFlags 0x55 -> 0x54
    's09-overwrite': dict(W, a1=0, vflags=0x55, dwflags=0x04),
}
