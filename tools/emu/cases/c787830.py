"""CDimm::PartialServiceRequest (exe 0x787830) - service-side incremental
read: void thiscall(CRes* pRes, UINT nBytesToRead).  Enters g_pChitin's
SECOND crit section (+0x32C, not Alloc's +0x2FC; EnterCriticalSection IAT
0x8472CC @0x7897.., Leave 0x8472C8); if field_274 (+0x274) is NULL it
leaves and returns.  Else nResID = pRes->m_nID (+0x4C -- the exe INLINES
CRes::GetID as a field read); gate (id >> 20) < m_nResFiles (+0xE2) ||
(id & 0xFFF00000) >= 0xFC000000 skips the body otherwise.  Size: CD band
-> m_ppResFiles[id >> 20]->GetFileSize(id) (0x78A280), else
LocalGetResourceSize(pRes) (0x786F30).  nRemaining = size - field_D2
(+0xD2); ==0 -> leave.  nBytesToRead < nRemaining (small arm): CD ->
m_ppResFiles[..]->ReadResource(id, pRes->m_pData (+8), nBytesToRead,
field_D2) (0x78A7E0), else LocalReadResource(pRes, nBytesToRead,
field_D2) (0x787180); field_CE (+0xCE) == pRes-or-NULL -> field_CE =
pRes, field_D2 += nBytesRead.  Else (big arm): read nRemaining; short
read -> same partial update; complete -> field_CE = NULL, field_D2 =
nRemaining and pRes->dwFlags (+4) &= ~0x10 |= 0x04.
ours ?PartialServiceRequest@CDimm@@QAEXPAVCRes@@I@Z,
src/CDimm.cpp:1898 (void; same branch conditions verbatim).

Fixture: this = CDimm blob in the COMPARED blk band so field_CE /
field_D2 / flags / field_274 are observed.  pRes and the decoy pRes2
(the field_CE "somebody else is servicing" blocker) are blk blobs; the
resfile pointer array is a 16KB blk blob so a LOCAL-band id's
(id >> 20) = 0xFC4 array touch (if either side hoists the load before
the branch) stays mapped.  m_ppResFiles[10] = the CResFile `this` blob
for the CD-arm stubs.  m_pData -> a small blk buffer.

Waivers (all listing-verified):
1. GetFileSize / LocalGetResourceSize / ReadResource / LocalReadResource
   stubbed on BOTH sides (exe addrs above / ours map symbols) -- all four
   are NON-virtual direct calls on both sides.  Per-set `default` rets
   drive the arms; args compared in full (id, buffer, count, offset).
2. CRes::GetID is INLINED in the exe ([edi+0x4C] field read) but ours
   calls the out-of-line ?GetID@CRes@@QAEIXZ (src/CRes.cpp:131):
   ours-only inline_ok stub returning the set's id (c5ece70 pattern).
3. Enter/LeaveCriticalSection stubbed inline_ok on both sides; both pass
   the same crit pointer (the shared chitin blob +0x32C), exe through IAT
   slots 0x8472CC / 0x8472C8, ours through its platform wrappers
   ?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z /
   ?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z (c789710 pattern).
4. Ours-only @__security_check_cookie inline_ok keep_eax (c781E60
   precedent).
5. field_274 is only ever compared against NULL on both sides; non-NULL
   sets plant a dummy 1 (never dereferenced -- verified in both bodies).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CDimm::PartialServiceRequest',
    'short': 'CDimm::PartialServiceRequest',
    'exe': 0x787830,
    'ours': ('map', '?PartialServiceRequest@CDimm@@QAEXPAVCRes@@I@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': ('field_CE', 'field_D2', 'm_nResFiles', 'm_ppResFiles',
                'field_274'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gfs_orig': 0x78A280,      # CResFile::GetFileSize(RESID)
        'gfs_ours': ('map', '?GetFileSize@CResFile@@QAEII@Z'),
        'lrs_orig': 0x786F30,      # CDimm::LocalGetResourceSize(CRes*)
        'lrs_ours': ('map', '?LocalGetResourceSize@CDimm@@QAEIPAVCRes@@@Z'),
        'rd_orig': 0x78A7E0,       # CResFile::ReadResource(RESID,LPVOID,UINT,UINT)
        'rd_ours': ('map', '?ReadResource@CResFile@@QAEIIPAXII@Z'),
        'lrd_orig': 0x787180,      # CDimm::LocalReadResource(CRes*,UINT,UINT)
        'lrd_ours': ('map', '?LocalReadResource@CDimm@@QAEHPAVCRes@@II@Z'),
        'gid_ours': ('map', '?GetID@CRes@@QAEIXZ'),
        'ecs_orig': 0x8472CC,      # EnterCriticalSection IAT slot
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs_orig': 0x8472C8,      # LeaveCriticalSection IAT slot
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'u32',
}

SETS = {
    # field_274 == NULL: EnterCS + LeaveCS only, nothing else
    'gate-closed': dict(f274=0),
    # id >> 20 == m_nResFiles(16) and CD band: gate fails, body skipped
    'id-gate-fails': dict(id=0x01000000, gfs=0x400),
    # CD band, small arm, field_CE == NULL -> field_CE = pRes, +nBytesRead
    'cd-small-partial': dict(gfs=0x400, d2=0x100, nbr=0x100, rr=0x100),
    # same but field_CE = pRes2 (another CRes): no state update at all
    'cd-small-ce-blocked': dict(gfs=0x400, d2=0x100, nbr=0x100, rr=0x100,
                                ce2=1),
    # big arm, full read (nBytesRead == nRemaining): complete --
    # field_CE = NULL, field_D2 = nRemaining, flags 0x14 -> 0x04
    'cd-big-complete': dict(gfs=0x400, d2=0x100, nbr=0x1000, rr=0x300),
    # big arm, short read: partial update like the small arm
    'cd-big-partial': dict(gfs=0x400, d2=0x100, nbr=0x1000, rr=0x250),
    # LOCAL band (0xFC400000): LocalGetResourceSize + LocalReadResource,
    # small arm from field_D2 == 0
    'local-small-partial': dict(id=0xFC400000, lrs=0x400, d2=0, nbr=0x100,
                                lrd=0x100),
    # size == field_D2: nRemaining == 0 -> leave without reading
    'size-equal': dict(gfs=0x100, d2=0x100, nbr=0x100),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pres = blk_alloc(0x60)     # CRes: +4 dwFlags / +8 m_pData / +0x4C m_nID
    pres2 = blk_alloc(0x60)    # the field_CE blocker CRes ('ce2')
    presfile = blk_alloc(0x40)  # CResFile `this` for the CD-arm stubs
    rfa = blk_alloc(0x4000)    # m_ppResFiles array (covers id >> 20 = 0xFC4)
    pbuf = blk_alloc(0x100)    # pRes->m_pData (passed, never dereferenced)
    nbzb = blk_alloc(4)        # holds the by-value nBytesToRead ('val' push)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('pRes', pres, 0x60, 'ref'),
                 ('nBytesToRead', nbzb, 4, 'val')])
    m.uc.mem_write(nbzb, pack('<I', inp.get('nbr', 0x100)))

    if side == 'ours':
        import layout
        di = layout.our_offsets(pdb, 'CDimm')
        off_ce = di['field_CE'][0]
        off_d2 = di['field_D2'][0]
        off_nrf = di['m_nResFiles'][0]
        off_pprf = di['m_ppResFiles'][0]
        off_274 = di['field_274'][0]
        ri = layout.our_offsets(pdb, 'CRes')
        # exe offsets, listing-verified: +0xCE/+0xD2/+0xE2/+0xEC/+0x274;
        # CRes +4 flags / +8 data / +0x4C id (inlined GetID read)
        assert off_ce == 0xCE
        assert off_d2 == 0xD2
        assert off_nrf == 0xE2
        assert off_pprf == 0xEC
        assert off_274 == 0x274
        assert ri['dwFlags'][0] == 4
        assert ri['m_pData'][0] == 8
        assert ri['m_nID'][0] == 0x4C
    else:
        off_ce, off_d2, off_nrf, off_pprf, off_274 = 0xCE, 0xD2, 0xE2, 0xEC, 0x274

    # CRes plants (identical both sides): flags 0x14 (0x10|0x04), live
    # m_pData, the set's RESID; pRes2 mirrors the layout
    for c in (pres, pres2):
        m.uc.mem_write(c + 4, pack('<I', 0x14))
        m.uc.mem_write(c + 8, pack('<I', pbuf))
        m.uc.mem_write(c + 0x4C, pack('<I', inp.get('id', 0x00A00000)))

    # CDimm state: resfile table, field_CE, field_D2, m_nResFiles, field_274
    m.uc.mem_write(this + off_pprf, pack('<I', rfa))
    m.uc.mem_write(rfa + 4 * 10, pack('<I', presfile))  # entry for 0x00A00000
    m.uc.mem_write(this + off_nrf, pack('<I', 16))
    m.uc.mem_write(this + off_ce,
                   pack('<I', pres2 if inp.get('ce2') else 0))
    m.uc.mem_write(this + off_d2, pack('<I', inp.get('d2', 0)))
    m.uc.mem_write(this + off_274, pack('<I', inp.get('f274', 1)))

    # g_pChitin -> chitin blob; crit section state at +0x32C (band is
    # pre-mapped by the harness -- no mem_map, c789710 pattern)
    chitin = 0x10048000
    m.uc.mem_write(chitin + 0x32C, pack('<I', 0x1004A000))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # COMPARED calls: which size the CD/local arms asked for and which
    # read landed (args in full).  All four are non-virtual on both
    # sides, so every set fires the same names symmetrically.
    stub('CResFile::GetFileSize', a('gfs'), 'thiscall', 1, 4,
         default={'ret': inp.get('gfs', 0)})
    stub('CDimm::LocalGetResourceSize', a('lrs'), 'thiscall', 1, 4,
         default={'ret': inp.get('lrs', 0)})
    stub('CResFile::ReadResource', a('rd'), 'thiscall', 4, 16,
         rets=[inp.get('rr', 0)])
    stub('CDimm::LocalReadResource', a('lrd'), 'thiscall', 3, 12,
         rets=[inp.get('lrd', 0)])

    # exe INLINES GetID ([edi+0x4C] @0x78784F-class); ours calls it out
    # of line -- ours-only inline_ok stub
    if side == 'ours':
        stub('CRes::GetID', a('gid'), 'thiscall', 0, 0,
             arg_masks=[None], default={'ret': inp.get('id', 0x00A00000)},  # lint: ok (resource id, >>20 selects the rfa entry, not an address)
             inline_ok=True)

    if side == 'orig':
        stub('ecs', a('ecs'), 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
        stub('lcs', a('lcs'), 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
    else:
        stub('ecs', a('ecs'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0})
        stub('lcs', a('lcs'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m
