"""0x788860 CDimm::ServiceRequest(CRes* pRes).

exe 0x788860 (73 instrs): the one-argument sibling of 0x788480 — same
two halves, but the read half has no nBytesToRead parameter, so every
read is a whole-nSize (or remainder) read:

  - Entry guard on this->field_270 (NULL -> bare ret). If dwFlags & 4:
    EnterCS(0x2FC) only when m_pCurrentList is one of the three
    REQUESTED queues; re-check field_270, dwFlags & 4, m_pData;
    RemoveAt(old POSITION); move m_pCurrentList to the dwFlags&3
    SERVICED queue; AddTail -> m_pCurrentListPos; LeaveCS; ret.
  - Else full service: EnterCS(0x2FC); field_270 re-check; invalidate
    gate ((id out of range AND not CD-high) OR dwFlags & 0x14) ->
    [UTIL_ASSERT(FALSE) when dwFlags & 0x10, covered by the 0x17bf
    call site 0x788ba8 — the case reaches the block only via the
    bad-id route so the assert stays cold on both sides]; nSize =
    GetFileSize or LocalGetResourceSize; nSize==0 or !Alloc ->
    LeaveCS, field_270 = NULL, ret; RemoveAt + AddTail to the
    dwFlags&3 queue; LeaveCS(0x2FC), EnterCS(0x32C); field_270
    re-check; one ReadResource(nResID, m_pData, nSize, 0) or
    LocalReadResource(pRes, nSize, 0); short read with field_CE
    third-party -> second read of nSize - nBytesRead then
    flags |= 4 &= ~0x10; completion or field_CE==pRes/NULL bookkeeping
    on field_CE/field_D2; LeaveCS(0x32C); field_270 = NULL (0x788bc3,
    shared tail of every full-service exit) -> ret 4.

Ours (src/CDimm.cpp 0x788860): same structure with compat
CList<CObject*,CObject*> in place of MFC CObList, and m_nID via a real
?GetID@CRes@@QAEIXZ call where the exe inlined the [esi+4C] load
(stubbed ours-only, inline_ok). Two fixes landed for this row
(b8e0c5da2 covered the shared 3-list re-test; the invalidate-gate
parenthesisation and the missing post-read field_270 = NULL landed
with this case): exe 0x788977-0x788991 invalidates on
(oob && top<0xFC000000) || flags&0x14, and 0x788bc3 stores
field_270 = 0 after LeaveCS(0x32C) on every full-service exit.

Fixture: same shape as c788480 — pRes block, this at CDimm offsets,
m_ppResFiles -> array -> fake CResFile, fake CChitin for g_pChitin.
All callee rets are set parameters; the compared surface is queue
choice, POSITION store, nSize/flags/field_CE/field_D2 writes,
field_270 teardown, and the callee-choice flips driven by the m_nID
bits.
"""
import struct

CASE = {
    'name': 'CDimm::ServiceRequest(CRes*)',
    'short': 'request-queue move + whole-resource read plumbing, 10 stubs',
    'exe': 0x788860,
    'ours': ('map', '?ServiceRequest@CDimm@@QAEXPAVCRes@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x280,
    'members': (),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'ents_orig': 0x8472CC,  # exe IAT slot for EnterCriticalSection
        'leav_orig': 0x8472C8,  # exe IAT slot for LeaveCriticalSection
        'ents_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'leav_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'rema_orig': 0x7FB3E3,  # CObList::RemoveAt (ILT)
        'rema_ours': ('map', '?RemoveAt@?$CList@PAVCObject@@PAV1@@@QAEXPAU__POSITION@@@Z'),
        'addt_orig': 0x7FBE4E,  # CObList::AddTail (ILT)
        'addt_ours': ('map', '?AddTail@?$CList@PAVCObject@@PAV1@@@QAEPAU__POSITION@@PAVCObject@@@Z'),
        'lgrs_orig': 0x786F30,  # CDimm::LocalGetResourceSize (ILT)
        'lgrs_ours': ('map', '?LocalGetResourceSize@CDimm@@QAEIPAVCRes@@@Z'),
        'gfsl_orig': 0x78A280,  # CResFile::GetFileSize (ILT)
        'gfsl_ours': ('map', '?GetFileSize@CResFile@@QAEII@Z'),
        'allo_orig': 0x789710,  # CDimm::Alloc (ILT)
        'allo_ours': ('map', '?Alloc@CDimm@@QAEHPAVCRes@@I@Z'),
        'lrdr_orig': 0x787180,  # CDimm::LocalReadResource (ILT)
        'lrdr_ours': ('map', '?LocalReadResource@CDimm@@QAEHPAVCRes@@II@Z'),
        'rrdr_orig': 0x78A7E0,  # CResFile::ReadResource (ILT)
        'rrdr_ours': ('map', '?ReadResource@CResFile@@QAEIIPAXII@Z'),
        'geti_ours': ('map', '?GetID@CRes@@QAEIXZ'),
        'gpc_orig': 0x8CF6D8,   # exe g_pChitin
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}

PRES_SZ = 0x50


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x280)
    pres = blk_alloc(PRES_SZ)
    crf = blk_alloc(0x20)
    pp = blk_alloc(8)
    chit = blk_alloc(0x400)
    lw = {'rqL': this + 0x5E, 'rqM': this + 0x7A, 'rqH': this + 0x96,
          'junk': pres + 0x30, 'none': 0}[inp.get('lwhich', 'none')]
    pd = pres + 0x20 if inp.get('pdata') == 'p' else 0
    ce = {'self': pres, 'other': pres + 0x28, 'null': 0}[inp.get('ce', 'null')]
    f270 = 0x9000 if inp.get('f270') == 'set' else 0
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x280,
                [('pRes', pres, PRES_SZ, 'ref')])

    def W(a, v):
        m.uc.mem_write(a, struct.pack('<I', v))
    W(this + 0xCE, ce)
    W(this + 0xE2, inp['nfiles'])
    W(this + 0xEC, pp)
    W(pp, crf)
    W(this + 0x270, f270)
    W(pres + 0x04, inp['flags'])
    W(pres + 0x08, pd)
    W(pres + 0x0C, lw)
    W(pres + 0x48, inp['pos'])
    W(pres + 0x4C, inp['nresid'])
    W(addrs['gpc_' + side], chit)

    # exe calls CS via IAT slots; ours calls the real compat wrappers
    # directly -> kind must follow the call shape (iat overwrites addr).
    m.add_stub({'name': 'EnterCriticalSection', 'addr': addrs['ents_' + side],
                'kind': 'iat' if side == 'orig' else 'code',
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'inline_ok': True})
    m.add_stub({'name': 'LeaveCriticalSection', 'addr': addrs['leav_' + side],
                'kind': 'iat' if side == 'orig' else 'code',
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'inline_ok': True})
    if side == 'ours':
        # exe inlines the [esi+4C] load; ours calls the real accessor.
        m.add_stub({'name': 'CRes::GetID', 'addr': addrs['geti_ours'],
                    'kind': 'code', 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': inp['nresid']}})
    m.add_stub({'name': 'List::RemoveAt', 'addr': addrs['rema_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'List::AddTail', 'addr': addrs['addt_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0x1601}})
    m.add_stub({'name': 'CDimm::LocalGetResourceSize',
                'addr': addrs['lgrs_' + side], 'kind': 'code',
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': inp['nsize']}})
    m.add_stub({'name': 'CResFile::GetFileSize', 'addr': addrs['gfsl_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': inp['nsize']}})
    m.add_stub({'name': 'CDimm::Alloc', 'addr': addrs['allo_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': inp['alloc']}})
    m.add_stub({'name': 'CDimm::LocalReadResource',
                'addr': addrs['lrdr_' + side], 'kind': 'code',
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'default': {'ret': inp['nread']}})
    m.add_stub({'name': 'CResFile::ReadResource', 'addr': addrs['rrdr_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'default': {'ret': inp['nread']}})
    return m


SETS = {
    # entry guard: field_270 NULL -> bare ret before any flag test
    'set1-f270-null-early-out':
        dict(f270='null', flags=0x00, lwhich='none', pdata='null',
             nresid=0x12345000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0, ce='null'),
    # flag-4 branch, but field_270 re-check fails inside the CS
    'set2-flag4-cs-f270-null':
        dict(f270='null', flags=0x04, lwhich='rqL', pdata='p',
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # flag-4 but m_pCurrentList in no REQUESTED queue: bare return, no CS
    'set3-flag4-not-requested':
        dict(f270='set', flags=0x04, lwhich='junk', pdata='p',
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # flag-4, requested, m_pData NULL: EnterCS + LeaveCS only
    'set4-flag4-pdata-null':
        dict(f270='set', flags=0x04, lwhich='rqL', pdata='null',
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # flag-4 moves: dwFlags&3 -> 0/1 Low, 2 Medium, 3 High
    'set5-flag4-move-low':
        dict(f270='set', flags=0x05, lwhich='rqL', pdata='p',
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    'set6-flag4-move-medium':
        dict(f270='set', flags=0x06, lwhich='rqM', pdata='p',
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    'set7-flag4-move-high':
        dict(f270='set', flags=0x07, lwhich='rqH', pdata='p',
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # main path, CD id (idx>=files, id&0xFFF00000>=0xFC000000), full read
    'set8-cd-full-read':
        dict(f270='set', flags=0x01, lwhich='rqL', pdata='p',
             nresid=0xFC000123, nfiles=1, nsize=0x1000, alloc=1, nread=0x1000,
             pos=0x4433, ce='self'),
    # main path, CD id, partial first read + second read of the remainder
    'set9-cd-partial-second-read':
        dict(f270='set', flags=0x01, lwhich='rqL', pdata='p',
             nresid=0xFC000123, nfiles=1, nsize=0x1000, alloc=1, nread=0x100,
             pos=0x4433, ce='other'),
    # main path, file id, full read, field_CE NULL -> completed stores
    # (witness for the post-read field_270 = NULL teardown at 0x788bc3)
    'set10-file-full-read-ce-null':
        dict(f270='set', flags=0x00, lwhich='rqL', pdata='p',
             nresid=0x00123000, nfiles=2, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # main path, file id, partial read, field_CE third-party -> second read
    'set11-file-partial-other-ce':
        dict(f270='set', flags=0x02, lwhich='rqM', pdata='p',
             nresid=0x00130000, nfiles=2, nsize=0x800, alloc=1, nread=0x100,
             pos=0x4433, ce='other'),
    # main path, file id, partial read, field_CE == pRes: partial stored,
    # no second read, flags keep the 0x10 bit
    'set12-file-partial-ce-self':
        dict(f270='set', flags=0x02, lwhich='rqM', pdata='p',
             nresid=0x00130000, nfiles=2, nsize=0x800, alloc=1, nread=0x100,
             pos=0x4433, ce='null'),
    # Alloc returns FALSE: LeaveCS + field_270 = NULL
    'set13-alloc-fail':
        dict(f270='set', flags=0x00, lwhich='rqL', pdata='p',
             nresid=0x00123000, nfiles=2, nsize=0x800, alloc=0, nread=0x800,
             pos=0x4433, ce='null'),
    # file size 0: LeaveCS + field_270 = NULL before the Alloc call
    'set14-nsize-zero':
        dict(f270='set', flags=0x00, lwhich='rqL', pdata='p',
             nresid=0x00123000, nfiles=2, nsize=0, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # bad id (idx>=files and not CD range), dwFlags & 0x10 clear: invalidate
    # block via the 0x788987 jump, assert at 0x788ba8 stays cold
    'set15-invalidate-bad-id':
        dict(f270='set', flags=0x00, lwhich='none', pdata='p',
             nresid=0x00211000, nfiles=2, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # full read with field_CE third-party: no completion stores, teardown only
    'set16-full-read-other-ce':
        dict(f270='set', flags=0x00, lwhich='rqL', pdata='p',
             nresid=0x00123000, nfiles=2, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='other'),
}
