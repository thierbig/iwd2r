"""0x77F190 CResBitmap::DecrementDemands -- release the bitmap resource from
the DIMM manager, then if the demand count has reached zero clear the parse
state (bParsed + both BMP header pointers).

Vanilla (annotate /tmp/b9-77f190.txt): thiscall; loads the g_pChitin global
(0x8CF6D8) and calls CDimm::Release 0x787BA0 on cDimm at chitin+0x542 with
this as argument; then reads [this+0x40] (the demand count) INLINE and, when
it is <= 0 (`cmp/jg`), zeroes [this+0x58], [this+0x60], [this+0x64]
(bParsed / pBitmapFileHeader / pBitmapInfoHeader per docs/evidence/77F190.md
-- despite the Ghidra name the function never decrements the count itself).
Plain `ret`, returns nothing.  Ours (src/CResBitmap.cpp:257, compiled
0x6e7e00): `mov 0xec7158,%ecx` (our g_pChitin), `lea 0x304(%ecx),%ecx`
(our cDimm -- the CChitin.h `/* 0542 */` guess comment does NOT match our
compiled layout), call Release, then calls CRes::GetDemands via ILT 0x411efa
(the exe inlined the field read) and clears +0x6C/+0x74/+0x78.

KNOWN LAYOUT DRIFT, reported NEEDS-STATE (CRes/CChitin packing): every field
touch point sits at a different compiled address on our side -- the cleared
fields at +0x6C/+0x74/+0x78 vs the exe's +0x58/+0x60/+0x64 (our CRes base
compiles 0x14 larger, c4028a0 precedent), and cDimm at g_pChitin+0x304 vs
the exe's +0x542.  The clears are WRITES at drifted addresses, so the
rows-1/2 dual-preseed trick (read-only fields) cannot apply: with
this_size = 0x40 both sides' clear offsets (+0x58 onward) fall outside the
state snapshot, so clearing sets land EQUAL(state) at best -- the divergence
shows only as a write-sequence address difference.  Fixing the layout means
resizing CRes (base of every resource class) and CChitin -- coordinator
scope, not a row fix.

cDimm reconciliation: the Release stub records its ECX bit-exactly (stub
thiscall index 0), and the exe computes it as [literal]+0x542 while ours
computes [literal]+0x304 -- so the two g_pChitin literals are seeded with
values 0x23E apart, making both sides compute and pass the IDENTICAL cDimm
address to the stub.  The exe's literal is 0x8CF6D8 (annotate), ours'
0xEC7158 (iwd2r.map, section 3 = .data).  The computed address is only ever
passed to the stubbed Release (action free), never dereferenced.

Stubbed both sides, NOT inline_ok: CDimm::Release -- its recorded
(cDimm, this-res) call is the core semantic pin on every set.  Ours-only
CRes::GetDemands is inline_ok (scripted ret = the demand count; the exe
reads [this+0x40] inline, so ours' extra call must not appear in the
normalized log).  Returns 'void'.
"""

import struct

CASE = {
    'name': 'CResBitmap::DecrementDemands',
    'short': 'ResBitmap::DecrementDemands',
    'exe': 0x77F190,
    'ours': ('map', '?DecrementDemands@CResBitmap@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'extra': {'rel_orig': 0x787BA0,
              'rel_ours': ('map', '?Release@CDimm@@QAEHPAVCRes@@@Z'),
              'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ')},
    'returns': 'void',
}

EXE_GPCHITIN = 0x8CF6D8        # exe .data literal (annotate 0x77f190)
OURS_GPCHITIN = 0xEC7158       # ours .data literal (iwd2r.map)
EXE_CDIMM_OFF = 0x542          # exe: lea ecx,[eax+0x542]
OURS_CDIMM_OFF = 0x304         # ours compiled: lea 0x304(%ecx),%ecx


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    res = blk_alloc(0x80)       # clear fields at +0x58..+0x64 exe / +0x6C..+0x78 ours
    cdimm = blk_alloc(0x10)     # only ever passed in ECX to the stubbed Release
    m = Machine(side, pe, addrs[side], 'thiscall', res, 0x40, [])

    demands = inp['demands']
    # exe reads the count at [this+0x40] inline; ours' real GetDemands field
    # sits at +0x54 (packing drift) -- preseeded too, though stubbed.
    m.uc.mem_write(res + 0x40, struct.pack('<i', demands))
    m.uc.mem_write(res + 0x54, struct.pack('<i', demands))
    # Non-zero sentinels at every clear offset on both layouts: a clear set's
    # writes stay visible in the write sequence, a skip set provably leaves
    # them untouched.  All offsets are above this_size, snapshot-free.
    for off in (0x58, 0x60, 0x64, 0x6C, 0x74, 0x78):
        m.uc.mem_write(res + off, struct.pack('<I', 0xBEEF0000 | off))

    # g_pChitin literals seeded so both sides compute the SAME cDimm address
    # (exe +0x542 vs ours +0x304; see docstring).
    gval = (cdimm - EXE_CDIMM_OFF) if side == 'orig' else (cdimm - OURS_CDIMM_OFF)
    lit = EXE_GPCHITIN if side == 'orig' else OURS_GPCHITIN
    m.uc.mem_write(lit, struct.pack('<I', gval & 0xFFFFFFFF))

    m.add_stub({'name': 'CDimm::Release', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'free'})
    if side != 'orig':          # ours calls GetDemands; the exe reads the field
        m.add_stub({'name': 'CRes::GetDemands', 'kind': 'code',
                    'addr': addrs['gd_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [demands & 0xFFFFFFFF],
                    'inline_ok': True})
    return m


SETS = {
    'set1-demands0-clear':   dict(demands=0),
    'set2-demands1-skip':    dict(demands=1),
    'set3-demands2-skip':    dict(demands=2),
    'set4-demands-negative': dict(demands=-1),
    'set5-demands-int-max':  dict(demands=0x7FFFFFFF),
}
