"""0x77E830 CResWave::Release -- drop one demand; at zero, drop the
parsed wave (and free the WAVEFORMATEX when the source was compressed).

exe 0x77E830 (thiscall, `ret`, returns int).  Walk (listing-verified):
`mov eax,[0x8cf6d8]` 0x77e830 (g_pChitin), `lea ecx,[eax+0x542]`
0x77e83b (cDimm), `push esi` this 0x77e83a, `call 0x787ba0` 0x77e841
(CDimm::Release -- the demand decrement and CDimm bookkeeping live in
that callee; ours reaches the same callee through its out-of-line
CRes::Release shim `g_pChitin->cDimm.Release(this)`, which executes
natively and fires the same watched stub); `mov edi,eax` 0x77e846
(return value carried to the tail).  Clear gate 0x77e848-0x77e84f:
`cmp [esi+0x40],ebx(0)` / `jg 0x77e890` -- demands still > 0 returns
rc with the object untouched.  Clear block 0x77e854-0x77e85f: m_bParsed
`[esi+0x54]`, m_nWaveNormalSize `[esi+0x58]`, m_nWaveCompressedSize
`[esi+0x5c]`, m_pWaveData `[esi+0x60]` zeroed; m_bCompressed
`[esi+0x50]` 0x77e851/`je 0x77e88d` selects the WAVEFORMATEX arm:
compressed with m_pWaveFormatEx `[esi+0x64]` == 0 0x77e864 falls into
the UtilAssert call 0x77e869-0x77e87e (`push 0 / 0x8b9850 / 0x8b9800 /
0x362; call 0x780c00` -- cdecl, the call site cleans `add esp,0x10`
0x77e87e and FALLS THROUGH into the free 0x77e881), then the non-NULL
compressed arm `jne 0x77e881` -> `call 0x7fc984` (operator delete,
cdecl wrapper with a plain `ret` 0x7fc98e -- the call site cleans
`add esp,4` 0x77e88a) on the held pointer; 0x77e88d `[esi+0x64]=0`;
`mov eax,edi; ret` 0x77e890-0x77e895.

Ours expresses the identical shape (src/CResWave.cpp Release): gate
`GetDemands() <= 0`, clear m_bParsed/m_nWaveNormalSize/
m_nWaveCompressedSize/m_pWaveData, `if (m_bCompressed) { UTIL_ASSERT(
m_pWaveFormatEx != NULL); delete m_pWaveFormatEx; }`,
`m_pWaveFormatEx = NULL`, return rc.  Codegen deltas absorbed by
inline_ok single-side stubs: the exe's operator delete is unsized
(plain-ret wrapper) while ours is the sized ??3 -- both cdecl with the
CALLER cleaning (ours' call site `add esp,8` 0x6f2503/0x6f2508), so
both stubs pop 0; MSVC NULL-guards ours' delete (ours' build
0x6f24f9/0x6f24fe `test eax,eax; je` assert path).  FINDING, arm left
undriven (c428ad0 precedent): the exe's compressed-NULL arm drives
UtilAssert 0x780c00 and its call site falls through into the free,
while ours' CUtil::UtilAssert is noreturn -- ours' build has int3
padding directly after the call 0x6f2526 (int3 at 0x6f252b), so a
failed assert cannot fall through on ours' side; both are fatal in
practice, but the exe's compiler-emitted recovery path has no ours
counterpart to compare.  All driven sets keep m_pWaveFormatEx non-NULL
when compressed; the UtilAssert noreturn stub stays registered as the
safety net.
The fixture plants a fake chitin blk into BOTH sides' own g_pChitin
slot (c4282c0 idiom) so the cDimm this-pointer token `chitin+0x542` is
identical; nothing dereferences it (CDimm::Release is stubbed).

Sets: 'rel-active' (demands 2 -> `jg` taken, no writes, rc returned),
'rel-clear-uncompressed' (demands 0, uncompressed -> four-field clear,
m_pWaveFormatEx zeroed, no free), 'rel-clear-compressed' (compressed
with a format block -> assert skipped, delete fires inline_ok,
m_pWaveFormatEx zeroed), each returning the scripted rc identically.

Precedents: c77e710 (fake-chitin g_pChitin plant, single-side inline_ok
compat leaves), c77e790 (same-class member offsets live-checked),
c428ad0 (assert-arm divergence flagged and left undriven).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified).  Ours resolves live
# through the build map by symbol.
EXE = {
    'rel': 0x787BA0,     # CDimm::Release (stubbed watched; ret 4 0x787bf8)
    'assert': 0x780C00,  # CUtil::UtilAssert (exe flavor; noreturn stub)
    'opdel': 0x7FC984,   # operator delete (unsized wrapper, plain ret)
    'gchitin': 0x8CF6D8,  # g_pChitin
}

OURS = {
    'rel': ('map', '?Release@CDimm@@QAEHPAVCRes@@@Z'),
    'assert': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    'opdel': ('map', '??3@YAXPAXI@Z'),
    'gchitin': ('map', '?g_pChitin@@3PAVCChitin@@A'),
}

CASE = {
    'name': 'CResWave::Release',
    'short': 'CResWave::Release',
    'exe': 0x77E830,
    'ours': ('map', '?Release@CResWave@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResWave',
    'this_size': 0x68,
    'members': ('m_bCompressed', 'm_bParsed', 'm_nWaveNormalSize',
                'm_nWaveCompressedSize', 'm_pWaveData', 'm_pWaveFormatEx'),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',
}

SETS = {
    # Demands still outstanding: `jg 0x77e890` taken, nothing written,
    # the scripted rc is returned unchanged.
    'rel-active': dict(demands=2, compressed=0, fmt=False, rel_ret=1),
    # Last demand gone, uncompressed: four-field clear + m_pWaveFormatEx
    # zeroed, no free call.
    'rel-clear-uncompressed': dict(demands=0, compressed=0, fmt=False,
                                   rel_ret=0),
    # Last demand gone, compressed with a live format block: assert arm
    # skipped (non-NULL), delete fires (inline_ok both sides).
    'rel-clear-compressed': dict(demands=0, compressed=1, fmt=True,
                                 rel_ret=0),
    # not driven: compressed with a NULL format pointer (the UtilAssert
    # arm -- exe falls through its assert into the free, ours' assert is
    # noreturn; see the FINDING note in the docstring).
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in EXE}
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    # Live-check ours against the exe literals: the clear stores
    # `[esi+0x54]` 0x77e854 / `[esi+0x58]` 0x77e859 / `[esi+0x5c]`
    # 0x77e85c / `[esi+0x60]` 0x77e85f, m_bCompressed `[esi+0x50]`
    # 0x77e851/`je 0x77e88d`, the gate `[esi+0x40]` 0x77e848, the free's
    # pointer `[esi+0x64]` 0x77e864, and the cDimm this-pointer +0x542
    # 0x77e83b.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cw = layout.our_offsets(pdb, 'CResWave')
        assert cw['m_bCompressed'][0] == 0x50, cw['m_bCompressed']
        assert cw['m_bParsed'][0] == 0x54, cw['m_bParsed']
        assert cw['m_nWaveNormalSize'][0] == 0x58, cw['m_nWaveNormalSize']
        assert cw['m_nWaveCompressedSize'][0] == 0x5C, cw['m_nWaveCompressedSize']
        assert cw['m_pWaveData'][0] == 0x60, cw['m_pWaveData']
        assert cw['m_pWaveFormatEx'][0] == 0x64, cw['m_pWaveFormatEx']
        cr = layout.our_offsets(pdb, 'CRes')
        assert cr['field_40'][0] == 0x40, cr['field_40']
        cc = layout.our_offsets(pdb, 'CChitin')
        assert cc['cDimm'][0] == 0x542, cc['cDimm']

    # Fake chitin blk into BOTH sides' own g_pChitin slot: the cDimm
    # this-pointer pushed to the watched CDimm::Release is chitin+0x542
    # identically (nothing dereferences it -- the callee is stubbed).
    chitin = blk_alloc(0x2000)
    m.uc.mem_write(a['gchitin'], struct.pack('<I', chitin))

    if inp['fmt']:
        fmtblk = blk_alloc(0x12)
        m.set_this(0x64, struct.pack('<I', fmtblk))  # m_pWaveFormatEx
    m.set_this(0x40, struct.pack('<I', inp['demands']))
    m.set_this(0x50, struct.pack('<I', inp['compressed']))

    # --- watched callee (the compared stream) ---------------------------
    # CDimm::Release: the demand decrement + CDimm bookkeeping callee.
    # Stubbed on both sides with the same scripted rc (its body is
    # CDimm-scope -- ours reaches it natively through CRes::Release).
    m.add_stub({'name': 'CDimm::Release', 'kind': 'code', 'addr': a['rel'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': inp['rel_ret']}})
    # --- inline_ok compat leaves (excluded from the strict calls lane) --
    # UtilAssert flavors: the failed assert terminates the process on
    # both sides -- ours' call site has int3 padding right after the
    # call (noreturn, ours' build 0x6f2526 -> int3 at 0x6f252b) and the
    # exe's dialog function 0x780c00 likewise never lets Release keep
    # running for real, so the stub ends the side's run AT the call
    # (machine.py fix 3) and run_case compares the two terminations.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': a['assert'],
                'conv': 'cdecl', 'nargs': 4, 'noreturn': True,
                'inline_ok': True})
    # operator delete flavors: exe 0x7fc984 is a cdecl wrapper whose
    # body is `push [esp+4]; call free; pop ecx; ret` -- plain `ret`
    # 0x7fc98e, so pop 0 (the call site's `add esp,4` 0x77e88a cleans);
    # ours' sized ??3 is cdecl too -- its call site cleans with
    # `add esp,8` (ours' build 0x6f2503/0x6f2508), so pop 0 here as
    # well; c77e710's pop 8 was never exercised (the guard skipped the
    # call) and would over-pop here.
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a['opdel'],
                'conv': 'cdecl', 'nargs': 2 if side == 'ours' else 1,
                'pop': 0,
                'default': {'ret': 0}, 'inline_ok': True})
    return m
