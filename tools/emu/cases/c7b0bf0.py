"""emu case 0x7B0BF0 CVidMosaic::GetSize (ours ?GetSize@CVidMosaic@@QAEXAAVCSize@@H@Z).

thiscall void(CSize& frameSize, BOOL bDemanded), ret 8 (exe listing
0x7B0BF0..0x7B0C77).  Exe body: assert pRes != NULL (UtilAssert 0x780C00
cdecl with line 0x14c0, file 0x8BAC90 "ChVidImage.cpp", expr 0x8AFC08
"pRes != NULL", NULL at 0x7B0BFD..0x7B0C0E); if !bDemanded -> pRes->Demand
(0x780560 at 0x7B0C26); frameSize.cx = (WORD)pRes->GetMosaicWidth(
m_bDoubleSize) (0x780310 at 0x7B0C38, and eax,0xffff at 0x7B0C41, store
[edi] 0x7B0C46); frameSize.cy = (WORD)pRes->GetMosaicHeight(m_bDoubleSize)
(0x780340 at 0x7B0C55, store [edi+4] 0x7B0C5F); if !bDemanded ->
pRes->Release (0x7805A0 at 0x7B0C6E).  Our src (CVidMosaic.cpp GetSize)
expresses the same five arms, with UTIL_ASSERT (CUtil.h:27) expanding to
UtilAssert(__LINE__, __FILE__, "pRes != NULL", NULL).

The pRes == NULL arm itself is NOT emulated: UtilAssert terminates the
process in both binaries, so the arm has no comparable continuation.
The exe's CUtil::UtilAssert 0x780C00 strrchr's the file basename
(0x7E9BD0), sprintf's the ASSERTION FAILED buffer (0x7E8317), calls
g_pChitin [0x8CF6D8] twice (0x78EC20 = SuspendThreads and vtable
[eax+0x9C] = ShutDown) and tail-jmps abort 0x7E9BB9 at 0x780C6D -- it
never returns; the exe's GetSize only carries continuation code
(add esp,0x10 at 0x7B0C13, resume 0x7B0C17) because MSVC did not know
the callee is noreturn.  Ours declares UtilAssert __declspec(noreturn)
(CUtil.h:12) and ends in abort(), so the failed-assert arm compiles to
call + int3 dead-end (my build: GetSize 0x8427D0, int3 0x842847).  In a
real run both processes die inside the assert; stubbing UtilAssert to
return would fault ours at that int3 (observed: UC_ERR_EXCEPTION at
0x842847) while the exe side kept going, which is codegen artifact, not
semantics.

The four comparable callees are stubbed under paired names (exe
literals above / ours map names): Demand ?Demand@CResMosaic@@QAEPAXXZ,
GetMosaicWidth/Height ?GetMosaic{Width,Height}@CResMosaic@@QAEGH@Z
(thiscall, pop their 4-byte arg), Release ?Release@CResMosaic@@QAEHXZ.
The width/height stubs return values with dirty upper halves
(0x10040/0x10050) so the and eax,0xffff zero-extension is pinned: any
sign-extension or missing mask diffs.

Fixture: this = CVidMosaic (0xB4); [this+0xA4] = pRes (fake block;
never dereferenced, only passed in ecx), [this+0xB0] = m_bDoubleSize;
frameSize is an 8-byte 'ref' arg block the function writes {cx,cy} into.
Exe member offsets are the listing literals; the ours lane reads
pRes/m_bDoubleSize live from the PDB (layout.our_offsets) and asserts
0xA4/0xB0 (c7b0980 pattern; exe layout cannot see them through the empty
CResHelper base, c7b0b20 precedent).

SETS: set1-demanded (b=1: no Demand/Release, width+height only) and
set2-undemanded (b=0: Demand + width + height + Release).
"""

CASE = {
    'name': 'CVidMosaic::GetSize',
    'short': 'CVidMosaic::GetSize',
    'exe': 0x7B0BF0,
    'ours': ('map', '?GetSize@CVidMosaic@@QAEXAAVCSize@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidMosaic',
    'this_size': 0xB4,
    'members': (),          # exe layout can't see pRes through the empty
                            # CResHelper base (c7b0b20 precedent); offsets
                            # below: exe listing literals, ours via PDB
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {'demand_orig': 0x780560,      # CResMosaic::Demand
              'demand_ours': ('map', '?Demand@CResMosaic@@QAEPAXXZ'),
              'w_orig': 0x780310,           # CResMosaic::GetMosaicWidth
              'w_ours': ('map', '?GetMosaicWidth@CResMosaic@@QAEGH@Z'),
              'h_orig': 0x780340,           # CResMosaic::GetMosaicHeight
              'h_ours': ('map', '?GetMosaicHeight@CResMosaic@@QAEGH@Z'),
              'rel_orig': 0x7805A0,         # CResMosaic::Release
              'rel_ours': ('map', '?Release@CResMosaic@@QAEHXZ')},
    'returns': 'void',
}

WIDTH = 0x10040    # dirty upper half: the 0xffff mask must drop it
HEIGHT = 0x10050


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, 'CVidMosaic')
        o_pres, o_dbl = offs['pRes'][0], offs['m_bDoubleSize'][0]
        assert (o_pres, o_dbl) == (0xA4, 0xB0), \
            'layout drift: %s' % ((o_pres, o_dbl),)
    else:
        o_pres, o_dbl = 0xA4, 0xB0   # exe listing literals (0x7B0BF3/0x7B0C2B)

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pRes = blk_alloc(0x40) if inp['pres'] else 0
    fs = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('frameSize', fs, 8, 'ref'),
                 ('bDemanded', blk_alloc(4), 4, 'val')])
    m.set_arg('bDemanded', 0, struct.pack('<I', inp['dem']))
    m.set_this(o_pres, struct.pack('<I', pRes))
    m.set_this(o_dbl, bytes((inp['dbl'],)))

    def stub(name, o, ours_name, nargs=0, ret=0, pop=0, masks=None,
             cstrs=None):
        spec = {'name': name, 'kind': 'code',
                'addr': addrs[o] if side == 'orig' else addrs[ours_name],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop,
                'default': {'ret': ret}}
        if masks:
            spec['arg_masks'] = masks
        if cstrs:
            spec['arg_cstr'] = cstrs
        m.add_stub(spec)

    stub('CResMosaic::Demand', 'demand_orig', 'demand_ours')
    stub('CResMosaic::GetMosaicWidth', 'w_orig', 'w_ours',
         nargs=1, pop=4, ret=WIDTH)
    stub('CResMosaic::GetMosaicHeight', 'h_orig', 'h_ours',
         nargs=1, pop=4, ret=HEIGHT)
    stub('CResMosaic::Release', 'rel_orig', 'rel_ours')
    return m


SETS = {
    'set1-demanded': dict(dem=1, dbl=0, pres=1),
    'set2-undemanded': dict(dem=0, dbl=0, pres=1),
}
