"""0x77F190 CResBitmap::DecrementDemands -- release the bitmap resource from
the DIMM manager, then if the demand count has reached zero clear the parse
state (bParsed + both BMP header pointers).

Vanilla (annotate /tmp/b9-77f190.txt): thiscall; loads the g_pChitin global
(0x8CF6D8) and calls CDimm::Release 0x787BA0 on cDimm at chitin+0x542 with
this as argument; then reads [this+0x40] (the demand count) INLINE and, when
it is <= 0 (`cmp/jg`), zeroes [this+0x58], [this+0x60], [this+0x64]
(bParsed / pBitmapFileHeader / pBitmapInfoHeader per docs/evidence/77F190.md
-- despite the Ghidra name the function never decrements the count itself).
Plain `ret`, returns nothing.  Ours (src/CResBitmap.cpp:257) compiles the
identical shape: mov <g_pChitin literal>,%ecx; lea 0x542(%ecx),%ecx (cDimm);
call Release; call CRes::GetDemands via the ILT (the exe inlined the field
read); and clears the same +0x58/+0x60/+0x64 -- the 2026-12-06 CRes/CChitin
relayout aligned ours to the exe stride (verified by objdump of both
listings; the NEEDS-STATE packing-drift report this case used to carry is
obsolete).

Ours-side constants are read LIVE (c509100 pattern): the g_pChitin .data
literal address resolves from iwd2r.map via a ('map', ...) extra, and ours'
cDimm offset + the three cleared-member offsets come from the build PDB in
the ours build only.  The exe side keeps vanilla literals (0x8CF6D8,
+0x542, +0x58/+0x60/+0x64), which never rot.  (The hard-coded ours values
this case used before -- literal 0xEC7158, cDimm +0x304 -- rotted with that
same relayout and produced ours Release(blk+0x80 -> 0x542) on every set.)

cDimm reconciliation: the Release stub records its ECX bit-exactly (stub
thiscall index 0), and both sides compute the cDimm address as
[g_pChitin literal] + <per-side cDimm offset> -- each literal is seeded
with (cdimm - its own side's offset), so both sides pass the IDENTICAL
cDimm address to the stub.  The computed address is only ever passed to the
stubbed Release (action free), never dereferenced.

Stubbed both sides, NOT inline_ok: CDimm::Release -- its recorded
(cDimm, this-res) call is the core semantic pin on every set.  Ours-only
CRes::GetDemands is inline_ok (scripted ret = the demand count; the exe
reads [this+0x40] inline, so ours' extra call must not appear in the
normalized log).  Returns 'void'.

MEASURED (2026-12-06, post-relayout): 5 EQUAL -- the two clear sets
(demands 0 / -1) and the three skip sets (demands 1 / 2 / 0x7FFFFFFF) all
match bit-exactly, every set recording CDimm::Release(<same cdimm>, this).
"""

import struct
from pathlib import Path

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
              'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
              'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A')},
    'returns': 'void',
}

EXE_GPCHITIN = 0x8CF6D8        # exe .data literal (objdump 0x77f190: mov 0x8cf6d8)
EXE_CDIMM_OFF = 0x542          # exe: lea 0x542(%eax),%ecx


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    res = blk_alloc(0x80)       # clear fields at +0x58/+0x60/+0x64 both sides
    cdimm = blk_alloc(0x10)     # only ever passed in ECX to the stubbed Release
    m = Machine(side, pe, addrs[side], 'thiscall', res, 0x40, [])

    demands = inp['demands']
    # the exe reads the count at [this+0x40] inline; ours reads it through
    # the stubbed GetDemands, so this write is exe-side input only.
    m.uc.mem_write(res + 0x40, struct.pack('<i', demands))
    # Non-zero sentinels at every clear offset: a clear set's writes stay
    # visible in the write sequence, a skip set provably leaves them
    # untouched.  The exe offsets are vanilla literals; ours' come live from
    # the build PDB (ctx['off']['ours'], populated because this_class is
    # set).  All sit above this_size, snapshot-free.
    clears = {0x58, 0x60, 0x64}
    if side == 'ours':
        clears |= {ctx['off']['ours'][n] for n in
                   ('bParsed', 'pBitmapFileHeader', 'pBitmapInfoHeader')}
    for off in clears:
        m.uc.mem_write(res + off, struct.pack('<I', 0xBEEF0000 | off))

    # g_pChitin literals seeded so both sides compute the SAME cDimm address
    # (per-side cDimm offset: exe literal +0x542, ours read live from the
    # build PDB -- the literal ADDRESS itself is vanilla exe vs
    # map-resolved ours).
    if side == 'orig':
        lit, cdim_off = EXE_GPCHITIN, EXE_CDIMM_OFF
    else:
        import layout
        cdim_off = layout.our_offsets(
            str(Path(pe.path).with_suffix('.pdb')), 'CChitin')['cDimm'][0]
        lit = addrs['gpc_ours']
    m.uc.mem_write(lit, struct.pack('<I', (cdimm - cdim_off) & 0xFFFFFFFF))

    m.add_stub({'name': 'CDimm::Release', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'free'})
    if side != 'orig':          # ours calls GetDemands; the exe reads the field
        m.add_stub({'name': 'CRes::GetDemands', 'kind': 'code',
                    'addr': addrs['gd_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [demands & 0xFFFFFFFF],
                    'inline_ok': True})
        # ours holds the resource's own lock while it clears, a DEVIATION
        # (src/CResBitmap.cpp): two virtual calls the exe does not make
        page = blk_alloc(0x40)
        lock = ctx['off']['ours']['field_20']
        m.uc.mem_write(res + lock, struct.pack('<I', page))
        for name, slot, code, pop in (('CCriticalSection::Lock', 4, 0x10, 4),
                                      ('CCriticalSection::Unlock', 8, 0x20, 0)):
            m.uc.mem_write(page + slot, struct.pack('<I', page + code))
            m.add_stub({'name': name, 'kind': 'code', 'addr': page + code,
                        'conv': 'thiscall', 'nargs': pop // 4, 'pop': pop,
                        'rets': [1], 'inline_ok': True})
    return m


SETS = {
    'set1-demands0-clear':   dict(demands=0),
    'set2-demands1-skip':    dict(demands=1),
    'set3-demands2-skip':    dict(demands=2),
    'set4-demands-negative': dict(demands=-1),
    'set5-demands-int-max':  dict(demands=0x7FFFFFFF),
}
