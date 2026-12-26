"""0x788480 CDimm::ServiceRequest(CRes* pRes, UINT nBytesToRead).

exe 0x788480 (224 instrs): guard on this->field_274 (non-NULL = a read is
in flight elsewhere) then two halves sharing one CS (g_pChitin+0x2FC):

  - If dwFlags & 4 (resource already has data): if m_pCurrentList is one
    of the three REQUESTED queues, EnterCS / re-check field_274, dwFlags&4,
    m_pData, membership; RemoveAt(old POSITION); move m_pCurrentList to the
    dwFlags&3-matched SERVICED queue (2->Medium, 3->High, else Low);
    AddTail -> m_pCurrentListPos; LeaveCS; return. Not-requested or
    m_pData==NULL fall out earlier.
  - Else: EnterCS; m_nID split — (m_nID>>20) < m_nResFiles -> file path
    (CResFile::GetFileSize on m_ppResFiles[i]); else if (m_nID&0xFFF00000)
    >= 0xFC000000 -> CD path (CDimm::LocalGetResourceSize); otherwise
    invalidate (dwFlags &= ~0x10, field_274 = 0, LeaveCS, return).
    dwFlags & 0x14 also invalidates. nSize==0 -> LeaveCS. Alloc(pRes,nSize)
    FALSE -> LeaveCS. Success: RemoveAt/AddTail to the dwFlags&3 queue,
    LeaveCS(0x2FC), EnterCS(g_pChitin+0x32C), read half:
    nBytesToRead >= nSize -> one read of nSize; else read nBytesToRead,
    and only if it came up short AND field_CE is neither pRes nor NULL,
    a second read of the remainder; flags |= 4, &= ~0x10 on completion.
    field_CE == pRes stores the partial count in field_D2 and keeps the
    0x10 bit; full read NULLs field_CE and stores nSize.

Ours (src/CDimm.cpp 0x788480): same structure with compat
CList<CObject*,CObject*> in place of MFC CObList (same call/arg shape),
and m_nID read via a real ?GetID@CRes@@QAEIXZ call where the exe inlined
the [esi+4C] load (stubbed ours-only, inline_ok).

Fixture: pRes block at CRes offsets, this at CDimm offsets, m_ppResFiles
-> array -> fake CResFile, fake CChitin block for g_pChitin (CS objects
at +0x2FC/+0x32C, contents unused). All callee rets are set parameters
(nsize/alloc/nread); the list machinery itself (AddTail/RemoveAt bodies)
is stubbed at matched addresses both sides — the compared surface is the
caller-visible behaviour: which queue receives pRes, the POSITION stored
to m_pCurrentListPos, nSize/flags/field_CE/field_D2 writes, and the
callee-choice flips (LocalGetResourceSize vs GetFileSize,
LocalReadResource vs ReadResource, driven by the same m_nID bits).
"""
import struct

CASE = {
    'name': 'CDimm::ServiceRequest(CRes*,UINT)',
    'short': 'request-queue move + CD/file read plumbing, 10 stubs',
    'exe': 0x788480,
    'ours': ('map', '?ServiceRequest@CDimm@@QAEXPAVCRes@@I@Z'),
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
    nb_cell = blk_alloc(4)          # 'val' args read their cell, not the literal
    lw = {'rqL': this + 0x5E, 'rqM': this + 0x7A, 'rqH': this + 0x96,
          'junk': pres + 0x30, 'none': 0}[inp.get('lwhich', 'none')]
    pd = pres + 0x20 if inp.get('pdata') == 'p' else 0
    ce = {'self': pres, 'other': pres + 0x28, 'null': 0}[inp.get('ce', 'null')]
    f274 = 0x9000 if inp.get('f274') == 'set' else 0
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x280,
                [('pRes', pres, PRES_SZ, 'ref'),
                 ('nBytes', nb_cell, 4, 'val')])

    def W(a, v):
        m.uc.mem_write(a, struct.pack('<I', v))
    W(nb_cell, inp['nb'])
    W(this + 0xCE, ce)
    W(this + 0xE2, inp['nfiles'])
    W(this + 0xEC, pp)
    W(pp, crf)
    W(this + 0x274, f274)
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
    # entry guard: field_274 NULL, no flag-4 branch taken
    'set1-f274-null-early-out':
        dict(f274='null', flags=0x00, lwhich='none', pdata='null', nb=0x10,
             nresid=0x12345000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0, ce='null'),
    # flag-4 branch, but field_274 re-check fails inside the CS
    'set2-flag4-cs-f274-null':
        dict(f274='null', flags=0x04, lwhich='rqL', pdata='p', nb=0x10,
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # flag-4 but m_pCurrentList in no REQUESTED queue: bare return, no CS
    'set3-flag4-not-requested':
        dict(f274='set', flags=0x04, lwhich='junk', pdata='p', nb=0x10,
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # flag-4, requested, m_pData NULL: EnterCS + LeaveCS only
    'set4-flag4-pdata-null':
        dict(f274='set', flags=0x04, lwhich='rqL', pdata='null', nb=0x10,
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # flag-4 moves: dwFlags&3 -> 0/1 Low, 2 Medium, 3 High
    'set5-flag4-move-low':
        dict(f274='set', flags=0x05, lwhich='rqL', pdata='p', nb=0x10,
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    'set6-flag4-move-medium':
        dict(f274='set', flags=0x06, lwhich='rqM', pdata='p', nb=0x10,
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    'set7-flag4-move-high':
        dict(f274='set', flags=0x07, lwhich='rqH', pdata='p', nb=0x10,
             nresid=0x1000, nfiles=1, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # main path, CD id (idx>=files, id&0xFFF00000>=0xFC000000), full read
    'set8-cd-full-read':
        dict(f274='set', flags=0x01, lwhich='rqL', pdata='p', nb=0x1000,
             nresid=0xFC000123, nfiles=1, nsize=0x1000, alloc=1, nread=0x1000,
             pos=0x4433, ce='self'),
    # main path, CD id, partial first read + second read of the remainder
    'set9-cd-partial-second-read':
        dict(f274='set', flags=0x01, lwhich='rqL', pdata='p', nb=0x100,
             nresid=0xFC000123, nfiles=1, nsize=0x1000, alloc=1, nread=0x100,
             pos=0x4433, ce='other'),
    # main path, file id, full read, field_CE NULL -> completed stores
    'set10-file-full-read-ce-null':
        dict(f274='set', flags=0x00, lwhich='rqL', pdata='p', nb=0x2000,
             nresid=0x00123000, nfiles=2, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # main path, file id, partial read, field_CE third-party -> second read
    'set11-file-partial-other-ce':
        dict(f274='set', flags=0x02, lwhich='rqM', pdata='p', nb=0x100,
             nresid=0x00130000, nfiles=2, nsize=0x800, alloc=1, nread=0x100,
             pos=0x4433, ce='other'),
    # main path, file id, partial read, field_CE == pRes: partial stored,
    # no second read, flags keep the 0x10 bit
    'set12-file-partial-ce-self':
        dict(f274='set', flags=0x02, lwhich='rqM', pdata='p', nb=0x100,
             nresid=0x00130000, nfiles=2, nsize=0x800, alloc=1, nread=0x100,
             pos=0x4433, ce='self'),
    # Alloc returns FALSE: LeaveCS with the nSize store as the only effect
    'set13-alloc-fail':
        dict(f274='set', flags=0x00, lwhich='rqL', pdata='p', nb=0x800,
             nresid=0x00123000, nfiles=2, nsize=0x800, alloc=0, nread=0x800,
             pos=0x4433, ce='null'),
    # file size 0: LeaveCS before the Alloc call
    'set14-nsize-zero':
        dict(f274='set', flags=0x00, lwhich='rqL', pdata='p', nb=0x800,
             nresid=0x00123000, nfiles=2, nsize=0, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # bad id (idx>=files and not CD range): invalidate block
    'set15-invalidate-bad-id':
        dict(f274='set', flags=0x10, lwhich='none', pdata='p', nb=0x800,
             nresid=0x00211000, nfiles=2, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
    # valid file id but dwFlags & 0x14: same invalidate block
    'set16-invalidate-flag-0x10':
        dict(f274='set', flags=0x10, lwhich='none', pdata='p', nb=0x800,
             nresid=0x00123000, nfiles=2, nsize=0x800, alloc=1, nread=0x800,
             pos=0x4433, ce='null'),
}
