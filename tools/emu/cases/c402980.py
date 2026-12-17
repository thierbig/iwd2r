"""0x402980 CResBinary::Release() -- release the resource, drop the
demand latch only when the count runs out.

exe (objdump 0x402980-0x4029A2): push esi/edi; call CRes::Release
0x77E5F0 -> edi = result; ecx = this; call CRes::GetDemands 0x77E550;
test eax,eax; jg 0x40299D keeps [esi+0x54]; else [esi+0x54] = 0; return
edi.  ours src/CResBinary.cpp (marker 0x402980, port 3490c4282):
CRes::Release() qualified call, then `if (GetDemands() <= 0) field_54 =
0;`, return the result.

Callees:
  CRes::Release -- STUBBED both sides (exe 0x77E5F0 / ours the map
    symbol): the real bodies walk g_pChitin->cDimm->Release and its
    refcount bookkeeping, none of which exist under the emulator.  The
    stub returns a fixed 2 both sides -- the value flows straight to
    the return either way.
  CRes::GetDemands -- runs REAL on both sides (exe 0x77E550 / ours
    ?GetDemands@CRes@@QAEHXZ: `mov eax,[this+0x40]; ret` on both),
    watched under one name so the per-side call lists must agree
    (proves ours really calls it rather than folding field_40).

Layout: this seeded through ctx['off'][side] (exe offsets from the
src/CRes.h + src/CResBinary.h comments, ours live from the build PDB;
they agree: CRes 0x50 bytes + field_50/field_54).  field_50 pre-seeded
with the 0xDEADC0DE sentinel -- Release never touches it, every set
proves that.  field_54 pre-seeded 1 except the already-clear set.

Undriven arms, by design: none -- the jg 0x40299D is driven both ways
(demands > 0 keeps the latch, demands <= 0 clears it) and the
already-clear latch is covered too.

MEASURED (oracle emu, 2026-12-17, fresh x86 RelWithDebInfo link of
this tree): 7/7 EQUAL -- stub result 2 returned, latch cleared iff
demands <= 0, field_50 sentinel untouched throughout.
"""

import struct

CASE = {
    'name': 'CResBinary::Release',
    'short': 'CResBinary::Release',
    'exe': 0x402980,
    'ours': ('map', '?Release@CResBinary@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResBinary',
    'this_size': 0x58,
    'members': ('field_40', 'field_50', 'field_54'),
    'field_mapped': False,
    'extra': {
        'rel_orig': 0x77E5F0,
        'rel_ours': ('map', '?Release@CRes@@QAEHXZ'),
        'gd_orig': 0x77E550,
        'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(0x58, ctx['our_end'])
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    m.set_this(off['field_50'], struct.pack('<I', inp['f50']))
    m.set_this(off['field_54'], struct.pack('<i', inp['f54']))
    m.set_this(off['field_40'], struct.pack('<i', inp['f40']))

    m.add_stub({'name': 'CRes::Release', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': 2}})
    m.add_watch({'name': 'CRes::GetDemands', 'addr': addrs['gd_' + side],
                 'conv': 'thiscall', 'nargs': 0})
    return m


W = dict(f50=0xDEADC0DE, f54=1)

SETS = {
    # demands 3 > 0: the latch survives, CRes::Release's 2 is returned.
    'demands3-keep': dict(W, f40=3),
    # demands 1 > 0: boundary above the clear, latch survives.
    'demands1-keep': dict(W, f40=1),
    # demands 0: latch cleared to 0.
    'demands0-clear': dict(W, f40=0),
    # demands -1 (negative edge): <= 0, latch cleared.
    'demands-negative-clear': dict(W, f40=-1),
    # demands INT_MIN: <= 0 still, latch cleared.
    'demands-min-clear': dict(W, f40=-0x80000000),
    # demands INT_MAX: > 0, latch survives.
    'demands-max-keep': dict(W, f40=0x7FFFFFFF),
    # latch already 0 with demands 0: stays 0, nothing re-latches.
    'already-clear': dict(W, f40=0, f54=0),
}
