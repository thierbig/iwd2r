"""0x5982C0 CInfToolTip::Render (thiscall, BOOL).

Evidence docs/evidence/5982c0.md (built here); survey task-224 row 5.
Exe body 0x5982c0..0x598762 (ret 0x20, 8 stack args, this=esi): reads
pVidInf by inlining CChitin::GetCurrentVideoMode (0x597e00): ebp =
[[0x8CF6D8 g_pChitin] + 0x3C4 pActiveEngine] + 4 (CWarp::pVidMode),
NULL-checked at 0x5982d3 -> return 0.  GetFrameSize 0x7ADD80 twice
((2, [esi+0x5DC], &size2, 0) then (1, [esi+0x5DA], &size1, 0) -- exe
pushes ebx=0 for the trailing BYTE flag at 0x5982ea/0x598303; ours passed
TRUE=1, port-fixed to FALSE),
nWidth1/2 = size.cx >> 1 (sar), SequenceSet(0) 0x7AE290, FrameSet(0)
0x7ADFF0, CResCell::Demand 0x77F4E0 on [esi+0xA8] pRes (NULL -> tail
return 0 at 0x5982d5), RealizePalette([esp+0x84] dwFlags) 0x7AE210,
GetCurrentFrameSize 0x7AD800, FXPrep 0x79C770 (&rFXRect,
dwRenderFlags = dwFlags|0x101 (or at 0x59839b), &pt0, &pt0, &rFXClip),
FXLock 0x79D050 (&rFXClip, dwRenderFlags) -- fail lane 0x5983e7 =
pRes->Release 0x77F820 + return 0.  Happy path: GetCurrentCenterPoint
0x7AD520, FXRender 0x79D180 #1 (this, x = ptCenter.x - (rFXRect.left +
frameSize.cx - rFXRect.right)/2 (sar at 0x59844f), ptCenter.y, &rFXClip,
BYTE 1, dwRenderFlags) -- fail lane 0x598464 = UtilAssert 0x780C00
(0x42c, file, "FALSE", NULL) + FXUnlock 0x79DB10 (dwRenderFlags, NULL,
&pt0) + Release + return 0.  RenderText 0x598770 (pVidInf, size1.cx, 0,
&rFXClip, dwRenderFlags, nMaxWidth = [esi+0x5E4]-w2-w1 via 16-bit subs --
ZERO-extended, so the lane needs the value >= 0), RealizePalette
(dwRenderFlags) -- second call at 0x5984f5 pushes edi, GetCurrentCenterPoint,
the nDestX/nDestY clamp block 0x598508..0x5985a5 (field_5E0 via movsx,
divided by a PLAIN sar 0x598515 -- floor, so the negative-field_5E0 lane
is out of scope; rClip derefs [r],[r+8],[r+4],[r+0xC]),
SequenceSet(2)/FrameSet([esi+0x5DC])/GetCurrentCenterPoint, FXRender #2
(x = ptCenter.x + nWidth1 + field_5E0 - nWidth2, fail lane 0x457),
SequenceSet(1)/FrameSet([esi+0x5DA])/GetCurrentCenterPoint, FXRender #3
(ptCenter.x, ptCenter.y, fail lane 0x46c), FXUnlock (dwRenderFlags, NULL,
&pt0), FXBltToBack 0x79CC90 (&rFXRect, nDestX, nDestY, 0, 0, rClip,
dwRenderFlags), Release, return 1.  Dead params: nSurface/x... no --
nSurface, pClipPoly, nPolys, nTransVal are never read in the body (only
arg-slot reads in the listing are rClip/x/y/dwFlags).

Ours (src/CInfCursor.cpp Render, // 0x5982C0): same lattice -- static_cast
chain g_pBaldurChitin->GetCurrentVideoMode() (ours runs it out-of-line;
exe inlines it), GetFrameSize(2/1, field_5DC/5DA, ..., FALSE -- ours had
TRUE, a port deviation fixed this row to match the exe flag pushes), Demand
guard, RealizePalette(dwFlags), FXPrep/FXLock guard, three FXRender
guards with UTIL_ASSERT(FALSE) whose __LINE__ comments (1068/1111/1132)
match the exe push literals 0x42c/0x457/0x46c, RenderText with
static_cast<SHORT>(field_5E4 - ...), RealizePalette(dwRenderFlags)
(matches exe's edi), clamp block, FXUnlock/FXBltToBack/Release, TRUE.
DEVIATION noted at src/CInfCursor.cpp:622: ours wraps the tooltip text in
s_toolTipTextLock inside RenderText -- RenderText is STUBBED on both
sides, so the lock is outside the compared lane.

Stub net: every engine helper is a stub on BOTH sides.  GetFrameSize /
GetCurrentFrameSize / GetCurrentCenterPoint are callable actions that
write deterministic CSize/CPoint values through the stack out-pointers
(ret-only stubs would leave per-side stack garbage in the locals and
poison every downstream FX* arg record); GetFrameSize's record carries
ALL args including the flag BYTE (0 == 0 after the src FALSE fix; the
&CSize slot is normalized to 'STACK*' because explicit recs bypass
machine.py's stack normalization).
Demand/FXLock carry the scripted rets that flip lanes (s04/s05).  RenderText is stubbed both sides (real bodies diverge: ours takes
s_toolTipTextLock + CString CRT mallocs + m_font.GetRes()->Demand).
Everything else
ret-only with default record.  Runs REAL: the pVidInf chain reads (exe
inlined, ours out-of-line GetCurrentVideoMode -- unstubbed real calls
never enter the stub call streams, row-4 lesson), all rClip derefs and
clamp arithmetic, all field reads.

Fixture: this = blk_alloc(0x658) preseeded field_5DA/5DC/5E0/5E4 (words)
and pRes at +0xA8 via live offsets (ours layout.our_offsets on the build
PDB: pRes=168, field shorts at exe offsets; CBaldurChitin::pActiveEngine
asserted == 0x3C4, CWarp::pVidMode == 4 -- exe EXE_OFF literals).  The
pVidInf chain: chitin = blk_alloc(0x400), engine = blk_alloc(0x40),
vidinf = blk_alloc(0x200); [chitin global of the side] = chitin,
[chitin+0x3C4] = engine, [engine+4] = vidinf, Demand ret = res+0x20
(res = blk_alloc(0x40)).  rClip is a 16-byte 'ref' cell packed per set.
BLK_PTR[0] = BLK_LO pins identical plants across the two build() calls.

Sets (5): s01 happy dwFlags=0 mid-clamp; s02 dwFlags=0x200 wider clip;
s03 different fields + tight clip (both clamp arms) -- fields positive,
so the movsx/negative lanes stay out of scope; s04 Demand ret 0 (early
FALSE -- stub-ret flip, 5-call stream); s05 FXLock ret 0 (Release +
FALSE flip).  A sixth set (FXRender #1 ret 0) was dropped: the exe's
UtilAssert call sites are not noreturn (exe 0x7ADDD7 does add esp,0x10
after call 0x780C00 and continues), while ours' UTIL_ASSERT sites are
noreturn-padded (call thunk 0x406aaf then int3 at 0x62c1dd) -- with the
assert stubbed, ours falls into the int3 and ERRORs.  Structural
compiler-attribution artifact, not a source difference: both binaries
abort at runtime; the lane past the assert is excluded from compare.
"""

import struct

# exe side literals; ours resolves live from the build PDB (asserted equal).
EXE_OFF = dict(pres=0xA8, f5da=0x5DA, f5dc=0x5DC, f5e0=0x5E0, f5e4=0x5E4,
               active_engine=0x3C4, vid_mode=4)

CASE = {
    'name': 'CInfToolTip::Render',
    'short': 'CInfToolTip::Render',
    'exe': 0x5982C0,
    'ours': ('map', '?Render@CInfToolTip@@UAEHHHHABVCRect@@PAVCVidPoly@@HIH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x658,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gfs_orig': 0x7ADD80,
        'gfs_ours': ('map', '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
        'gcfs_orig': 0x7AD800,
        'gcfs_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_orig': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'demand_orig': 0x77F4E0,
        'demand_ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
        'release_orig': 0x77F820,
        'release_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'realpal_orig': 0x7AE210,
        'realpal_ours': ('map', '?RealizePalette@CVidCell@@QAEXI@Z'),
        'gcp_orig': 0x7AD520,
        'gcp_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
        'fxprep_orig': 0x79C770,
        'fxprep_ours': ('map', '?FXPrep@CVidInf@@QAEHAAVCRect@@IABVCPoint@@1ABV2@@Z'),
        'fxlock_orig': 0x79D050,
        'fxlock_ours': ('map', '?FXLock@CVidInf@@QAEHAAVCRect@@I@Z'),
        'fxrender_orig': 0x79D180,
        'fxrender_ours': ('map', '?FXRender@CVidInf@@QAEHPAVCVidCell@@HHABVCRect@@EI@Z'),
        'fxunlock_orig': 0x79DB10,
        'fxunlock_ours': ('map', '?FXUnlock@CVidInf@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxb2b_orig': 0x79CC90,
        'fxb2b_ours': ('map', '?FXBltToBack@CVidInf@@QAEHAAVCRect@@HHHHABV2@I@Z'),
        'rtext_orig': 0x598770,
        'rtext_ours': ('map', '?RenderText@CInfToolTip@@QAEXPAVCVidInf@@HHABVCRect@@IF@Z'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u32',
}


def _first(v):
    e = v[0] if isinstance(v, (list, tuple)) and v else v
    if isinstance(e, tuple):
        e = e[0]
    return e


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STACK_LO, STACK_SZ, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO

    def _srec(vals):
        # explicit action recs bypass machine.py's default STACK*/blk
        # normalization, so map per-side stack-local addresses by hand
        # (the binaries lay their frames out differently); blk addresses
        # are pinned identical across sides by the BLK_PTR reset.
        return ['STACK*' if isinstance(v, int)
                and STACK_LO <= v < STACK_LO + STACK_SZ else v
                for v in vals]

    exe = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x400)
    engine = blk_alloc(0x40)
    vidinf = blk_alloc(0x200)
    res = blk_alloc(0x40)
    rrect = blk_alloc(16)
    cells = {n: blk_alloc(4) for n in
             ('nsurf', 'x', 'y', 'poly', 'npolys', 'flags', 'trans')}

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('nSurface', cells['nsurf'], 4, 'val'),
        ('x', cells['x'], 4, 'val'),
        ('y', cells['y'], 4, 'val'),
        ('rClip', rrect, 16, 'ref'),
        ('pClipPoly', cells['poly'], 4, 'val'),
        ('nPolys', cells['npolys'], 4, 'val'),
        ('dwFlags', cells['flags'], 4, 'val'),
        ('nTransVal', cells['trans'], 4, 'val'),
    ])

    if exe:
        off = EXE_OFF
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        tt = layout.our_offsets(pdb, 'CInfToolTip')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        wp = layout.our_offsets(pdb, 'CWarp')
        off = dict(pres=_first(tt['pRes']),
                   f5da=_first(tt['field_5DA']),
                   f5dc=_first(tt['field_5DC']),
                   f5e0=_first(tt['field_5E0']),
                   f5e4=_first(tt['field_5E4']),
                   active_engine=_first(bc['pActiveEngine']),
                   vid_mode=_first(wp['pVidMode']))
        # live-vs-exe layout witnesses (port keeps exe offsets; a header
        # drift must fail loudly here, not as a phantom set DIFF).
        assert off['pres'] == EXE_OFF['pres']
        for k in ('f5da', 'f5dc', 'f5e0', 'f5e4'):
            assert off[k] == EXE_OFF[k], k
        assert off['active_engine'] == EXE_OFF['active_engine']
        assert off['vid_mode'] == EXE_OFF['vid_mode']

    # pVidInf chain: [chitin global] = chitin; [chitin+0x3C4] = engine;
    # [engine+4] = vidinf; [this+0xA8] = res (identical addresses both
    # sides via the BLK_PTR reset).
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off['active_engine'], struct.pack('<I', engine))
    m.uc.mem_write(engine + off['vid_mode'], struct.pack('<I', vidinf))
    m.uc.mem_write(this + off['pres'], struct.pack('<I', res))

    # CInfToolTip field preseeds (words; all positive -- the exe divides
    # field_5E0 with a plain sar (floor) so the negative lane is out of
    # scope, and RenderText's nMaxWidth sub is 16-bit zero-extending).
    m.uc.mem_write(this + off['f5da'], struct.pack('<H', inp.get('f5da', 0x21)))
    m.uc.mem_write(this + off['f5dc'], struct.pack('<H', inp.get('f5dc', 0x22)))
    m.uc.mem_write(this + off['f5e0'], struct.pack('<H', inp.get('f5e0', 0x30)))
    m.uc.mem_write(this + off['f5e4'], struct.pack('<H', inp.get('f5e4', 0x140)))

    # arg cells + rClip
    m.uc.mem_write(cells['nsurf'], struct.pack('<i', 3))
    m.uc.mem_write(cells['x'], struct.pack('<i', inp.get('x', 0x64)))
    m.uc.mem_write(cells['y'], struct.pack('<i', inp.get('y', 0x50)))
    m.uc.mem_write(cells['poly'], struct.pack('<I', 0))
    m.uc.mem_write(cells['npolys'], struct.pack('<i', 2))
    m.uc.mem_write(cells['flags'], struct.pack('<I', inp.get('dwflags', 0)))
    m.uc.mem_write(cells['trans'], struct.pack('<I', 0x40))
    l, t, r, b = inp.get('rect', (0, 0, 0x140, 0xF0))
    m.uc.mem_write(rrect, struct.pack('<iiii', l, t, r, b))

    def code(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code',
                'addr': addrs[key + '_' + side], 'conv': conv,
                'nargs': nargs, 'pop': pop, 'inline_ok': True,
                'default': {'ret': 0}}
        spec.update(kw)
        m.add_stub(spec)

    # callable out-param writers: deterministic CSize/CPoint through the
    # stack pointers (per-side stack garbage would poison FX* records).
    def gfs_action(mm, raw):
        # raw = [this, nFrame, fieldShort, &CSize(STACK*), BYTE(E)]
        n = raw[1]
        mm.uc.mem_write(raw[3], struct.pack('<ii', 0x40 + 2 * n,
                                            0x20 + 2 * n))
        # full-arg record incl. the flag BYTE (0 == 0 after the src
        # FALSE fix); the &CSize slot normalizes to 'STACK*'.
        return (0, _srec(raw))

    def gcfs_action(mm, raw):
        mm.uc.mem_write(raw[1], struct.pack('<ii', 0x60, 0x28))
        return (0, _srec(raw))

    def gcp_action(mm, raw):
        mm.uc.mem_write(raw[1], struct.pack('<ii', 0x320, 0x258))
        return (0, _srec(raw))

    code('CVidCell::GetFrameSize', 'gfs', 'thiscall', 4, 0x10,
         action=gfs_action)
    code('CVidCell::GetCurrentFrameSize', 'gcfs', 'thiscall', 2, 8,
         action=gcfs_action)
    code('CVidCell::GetCurrentCenterPoint', 'gcp', 'thiscall', 2, 8,
         action=gcp_action)
    code('CVidCell::SequenceSet', 'seqset', 'thiscall', 1, 4)
    code('CVidCell::FrameSet', 'frameset', 'thiscall', 1, 4)
    code('CResCell::Demand', 'demand', 'thiscall', 0, 0,
         rets=[inp.get('demand', res + 0x20)] * 2)
    code('CResCell::Release', 'release', 'thiscall', 0, 0)
    code('CVidCell::RealizePalette', 'realpal', 'thiscall', 1, 4)
    code('CVidInf::FXPrep', 'fxprep', 'thiscall', 5, 0x14)
    code('CVidInf::FXLock', 'fxlock', 'thiscall', 2, 8,
         rets=[1 if inp.get('fxlock', 1) else 0] * 2)
    code('CVidInf::FXRender', 'fxrender', 'thiscall', 6, 0x18, rets=[1, 1, 1])
    code('CVidInf::FXUnlock', 'fxunlock', 'thiscall', 3, 0xC)
    code('CVidInf::FXBltToBack', 'fxb2b', 'thiscall', 7, 0x1C)
    # RenderText: stubbed BOTH sides (ours takes s_toolTipTextLock +
    # CString CRT mallocs + m_font.GetRes()->Demand -- deliberate
    # deviation at src/CInfCursor.cpp:622 keeps that lane out of compare).
    code('CInfToolTip::RenderText', 'rtext', 'thiscall', 6, 0x18)
    return m


SETS = {
    's01-happy': dict(dwflags=0, x=0x64, y=0x50, rect=(0, 0, 0x140, 0xF0)),
    's02-flags200': dict(dwflags=0x200, x=0x120, y=0x90,
                         rect=(0, 0, 0x190, 0x12C)),
    's03-clamp': dict(dwflags=0x100, x=0x200, y=0x300,
                      rect=(0x50, 0x40, 0x60, 0x55),
                      f5da=0x31, f5dc=0x32, f5e0=0x58, f5e4=0x200),
    's04-demand0': dict(demand=0),
    's05-fxlock0': dict(fxlock=0),
}
