"""0x78D470 CResCache::ValidateFile(UINT nResFileID, LONG a3) -- check
whether the cache's copy of one key-table file is stale: resolve the
kt[nResFileID >> 20] name against the cache dir, stat it, and when the
on-disk size differs from the kt-record size purge EVERY cached entry
whose Entry::nIndex matches, restoring the size bookkeeping.

BOOL CResCache::ValidateFile(UINT nResFileID, LONG a3)
thiscall; `ret 8` (exe 0x78d71f, 2 stack args); eax = 1 normal exit
(GetStatus failed, size matched, or purge done) / 0 early-out.

exe 0x78D470 (disasm-verified 0x78D470-0x78D71F): SEH prolog; locals
CString sDirName [esp+0xc], CString sResolvedFileName [esp+0x10],
CString sFileName [esp+0x18], CFile [esp+0x28], CFileStatus
[esp+0x38]; 3 CString inline-inits from 0x8c1758 + CFile ctor
0x7fd58a BEFORE the first call.  a3 [esp+0x164 equivalent] is DEAD in
the exe (never read).  Flow:
  1. `mov ebx,[esp+0x160]; shr ebx,0x14` (0x78d4c2/0x78d4dc):
     nIndex = nResFileID >> 20 -- pure register op, no call.
  2. sDirName = m_sDirName (+0x108) via op-eq(CString&) 0x7fcd07.
  3. getfolder 0x786080 FindDirectoryInDirectoryList(&sDirName),
     ecx = g_pChitin + 0x542 (cDimm); `cmp eax,0x50; jne 4` (0x50 =
     DIMM_NOT_IN_DIRECTORY_LIST): == 0x50 falls into the early-out arm
     0x78d4fe -- 4 dtors (sResolvedFileName, CFile, sFileName,
     sDirName), xor eax,eax, jmp epilogue -> return 0 (NO AddTo
     DirectoryList arm here, unlike RefreshStatus).
  4. kt guards (both to 0x78d4fe / eax = 0): [chitin+0x78e]
     m_bInitialized == 0 (je 0x78d4fe) or ebx >= [chitin+0x796]
     m_nResFiles (jae 0x78d4fe).
  5. esi = 12*nIndex; sFileName = entries + kt[nIndex].
     nFileNameOffset via op-eq(char*) 0x7fcd57 (name ptr =
     [entries+12*n+4] + entries).
  6. temp = sDirName + sFileName (concat 0x7fcdfd, callee pops 12);
     resolve 0x781ac0 (ecx = chitin+0x1916 lAliases, args &temp then
     &sResolvedFileName); `test eax; sete byte [esp+0x17]`; dtor temp
     0x7fcc1a; flag set -> rebuild arm 0x78d5d1: concat again, temp2,
     sResolvedFileName = temp2 via 0x7fcd07, dtor temp2 (resolve
     FAILED -> fall back to the raw concatenated name).
  7. GetStatus 0x7fdddf (STATIC PASCAL, callee pops 8, args
     sResolvedFileName.pch then &CFileStatus, 0x78d610-0x78d612);
     eax == 0 -> je 0x78d6bc exit with eax = 1 at 0x78d703 -- NO
     assert lane in ValidateFile (unlike RefreshStatus), so a
     failed GetStatus is an ordinary TRUE.
  8. size check 0x78d61f-0x78d633: status.m_size [esp+0x44] vs
     [entries + 12*nIndex] kt nFileSize (+0!); equal -> je 0x78d6bc
     (exit eax = 1, no purge).
  9. size DIFFERS: push ebp / lea ebp,[edi+0x144] / push ebp /
     entercs [0x8472cc]; walk 0x78d64b-0x78d6ae from TAIL [edi+0x130]
     via pPrev (`mov esi,[esi+4]` at 0x78d65b, BEFORE the body --
     removing the current node is safe); per node: ebp = [curr+8]
     entry, eax = [entry] Entry::nIndex == ebx else skip; call
     DeleteFileFromCache 0x78cac0 (ecx = edi, arg nIndex, ret 4);
     `cmp eax,1; jne loop` (refusal skips the accounting); then
     m_nAvailableCacheSize +0x120 += [entry+8] nSize, m_nEntries
     +0x124 dec, removeat 0x7fb3e3 (ecx = edi+0x128, arg = curr saved
     at [esp+0x28]), del 0x7fc984(entry) cdecl + `add esp,4`;
     leavecs [0x8472c8] (arg = the spilled &m_criticalSection, ebp
     reload 0x78d6b0 / push 0x78d6b4 / pop 0x78d6bb).  Exit: 4 dtors,
     eax = 1, `ret 8`.

ours ?ValidateFile@CResCache@@QAEHIH@Z 0x6ee630 (map): same flow
call-for-call, same exit taxonomy -- `UINT nIndex = nResFileID >> 20`
mirrors the shift, a3 unused, `!= DIMM_NOT_IN_DIRECTORY_LIST` guard,
the two independent kt-guard ifs, ResolveFileName == FALSE -> assign
the raw concat, GetStatus + `static_cast<DWORD>(m_size) !=
nFileSize` purge, GetTailPosition/GetPrev tail walk with
`DeleteFileFromCache(pEntry->nIndex) == TRUE` -> avail += nSize,
m_nEntries -= 1, RemoveAt(curr), delete pEntry, unconditional
`return TRUE` at the end of the guard body.

Divergences, all absorbed:
- locals: ours calls the CString default ctor ??0CString@@QAE@XZ at
  the prologue where exe inline-inits from 0x8c1758 -- ours-only stub
  'str_ctor' inline_ok (Task 202 empty-literal precedent).
- walk shape: exe calls RemoveAt 0x7fb3e3 (frees the node) + ONE del
  (the entry); ours INLINES the unlink (head/tail/count writes) +
  ??3 node (0xc) + ??3 entry (0x18).  'removeat' is an exe-only stub
  whose action store_this replicates ours' inline unlink end-state
  through ecx = this+0x128 (per-set stores: single-node purge ->
  [(4,4,0),(8,4,0),(0xc,4,0)]; 2-node purge removing the TAIL node ->
  [(8,4,head),(0xc,4,1)] -- tail = prev, count 2 -> 1, head
  untouched, and the surviving head node's pNext is planted 0 so
  ours' pPrev->pNext = pNext write changes nothing); 'del' is one
  stub name with per-side conv (exe cdecl 1/0, ours stdcall 2/8
  ??3@YAXPAXI@Z), BOTH inline_ok (call counts differ 1 vs 2).
- concat: exe callee pops 12 (sret shape) vs ours free ??H cdecl
  `add esp,0xc` -- declared thiscall/nargs 3 on BOTH sides so the raw
  lists align; arg_masks[0]=0 kills the ecx artifact (c78cac0).
- GetStatus call SHAPE differs: exe PASCAL (callee pops 8, no add esp
  after the 0x78d612 call) vs ours cdecl (2, caller pops) -- per-side
  conv/pop; both args masked (path cell stub-dead, the CFileStatus
  local is never written by the stub so the size compare reads the
  same zero-filled stack both sides).
- SEH + /GS: ours has the fs:[0] chain + cookie (internal, no stubs);
  both sides end `ret 8`.

KNOWN STRUCT-LAYOUT DIVERGENCE (deliberate compat deviation, NOT a
ValidateFile bug -- do not "fix"): ours' CResCache::Entry is 24
bytes, exe's is 12.  ours' CTime wraps the modern 8-byte time_t so
Entry = { nIndex @0, CTime @4, nSize @0x10, pad -> 0x18 } (ours
reads nSize at pEntry+0x10 -- 0x6ee84a `mov eax,[eax+0x10]` --
frees it with sized ??3 0x18 -- 0x6ee894 `push 0x18`); exe's VC6
CTime is 4 bytes so Entry = { nIndex @0, CTime @4, nSize @8 } ->
12 (exe reads [entry+8] at 0x78d672-0x78d67d and frees it with the
1-arg cdecl ??3).  nIndex @0 and the list node shape {pNext,pPrev,
data} are identical, so the walk/match/remove all agree -- only the
nSize read offset differs.  Absorbed the Task-162 way: the fixture
plants the SAME logical nSize value at BOTH entry+8 and entry+0x10
(each side reads its own offset; the other side's copy is dead), so
the accounting compares real behavior, not layout.  Changing compat
CTime to 4 bytes would be a compat/-layout rewrite -- out of scope.

Stub policy: every callee recorded on BOTH sides under one name,
plain default ret 0 except the controls ('getfolder' dir-list probe,
'resolve' nonzero = resolved, 'getstatus' 1/0 -- LEGAL flip here, no
assert lane, 'cdelfile' 1/0 the DeleteFileFromCache refusal).
g_pChitin is read through [0x8cf6d8]/('map', g_pChitin) -> fixed band
0x10048000; NO vtable hook needed (ValidateFile makes no vcall).

Fixtures: this = CResCache blob (m_sDirName +0x108 preset 0
stub-dead, m_nCacheSize +0x11c preset OLD_SIZE untouched,
m_nAvailableCacheSize +0x120 and m_nEntries +0x124 preset stale
values the purge overwrites, m_lEntries +0x128 head/tail/count per
set); g_pChitin ('map' pair) -> band 0x10048000, cDimm receivers
chitin+0x542 / chitin+0x1916 raw, keyTable bInitialized +0x78E,
m_nResFiles +0x796 = nres, entries base +0x792 = kt blk (12-byte
records: nFileSize +0 = ktsize -- the size-compare operand,
nFileNameOffset +4 = 0x40 -> same kt+0x40 char* token both sides;
NO flag field use in ValidateFile).  Args: rid cell = 0x100123 (>> 20
= 1), a3 cell = 7 (dead both sides, honestly equal).  Entry list per
set: single node {next=0, prev=0, data=e1} head=tail=count 1, or the
2-node chain n2.prev = n1 with n1.next planted 0 (nothing reads
pNext; the exe walk only follows pPrev).  e1/e2 nSize = 0x4000; nIndex per set.  blk order this/rid/a3/kt/n1/n2/e1/e2 identical
both sides.

Sets (10): full (single node, match at the only node: purge, avail
+= 0x4000, entries 5 -> 4, list empty), not-in-dirlist (getfolder
0x50 -> eax = 0, dtors only), kt-uninit (guard 1 -> eax = 0),
idx-oob (nres = 1 < index 1 -> eax = 0), resolve-rebuild (rebuild
arm: 2nd concat + assign + temp2 dtor), gst-fail (GetStatus 0 ->
skip the purge entirely, still eax = 1 -- legal flip, NO assert
lane), size-match (ktsize = 0 == status size -> no entercs), cdel-
refuse (DeleteFileFromCache 0 -> walk runs, no accounting/removeat/
del, list intact), walk-empty (head = 0: entercs/leavecs, no loop),
purge-2nodes (n2 tail matches idx 1 and is purged, n1 head idx 5
walks no-match, final head = tail = n1, count 1).

Precedents: c78d090 (same CResCache blob + g_pChitin band + concat/
resolve/dir-list/getstatus per-side PASCAL + removeat store_this +
del per-side idioms), c78cac0 (DeleteFileFromCache address pair +
'val' arg cells), c426ee0 (per-side iat/code critical-section shims).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCache::ValidateFile',
    'short': 'ValidateFile: purge stale-size entries for one kt file',
    'exe': 0x78D470,
    'ours': ('map', '?ValidateFile@CResCache@@QAEHIH@Z'),
    'convention': 'thiscall',
    'this_class': 'CResCache',
    'this_size': 0x168,
    'members': ('m_bInitialized', 'm_sDirName', 'm_nCacheSize',
                'm_nAvailableCacheSize', 'm_nEntries', 'm_lEntries',
                'm_criticalSection'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'str_ctor_ours': ('map', '??0CString@@QAE@XZ'),  # ours-only
        'ctd_orig': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'ctor_cfile_orig': 0x7FD58A,
        'ctor_cfile_ours': ('map', '??0CFile@@QAE@XZ'),
        'dtor_cfile_orig': 0x7FD5DF,
        'dtor_cfile_ours': ('map', '??1CFile@@UAE@XZ'),
        'str_assign_orig': 0x7FCD07,   # operator=(const CString&)
        'str_assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'str_assign_ch_orig': 0x7FCD57,  # operator=(const char*)
        'str_assign_ch_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'getfolder_orig': 0x786080,    # FindDirectoryInDirectoryList
        'getfolder_ours': ('map',
                           '?FindDirectoryInDirectoryList@CDimm@@'
                           'QAEHABVCString@@@Z'),
        'str_concat_orig': 0x7FCDFD,   # CString_Concat (pops 12)
        'str_concat_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'resolve_orig': 0x781AC0,      # AliasList ResolveFileName
        'resolve_ours': ('map',
                         '?ResolveFileName@CAliasList@@'
                         'QAEHABVCString@@AAV2@@Z'),
        'getstatus_orig': 0x7FDDDF,    # static; PASCAL on the exe
        'getstatus_ours': ('map',
                           '?GetStatus@CFile@@SAHPBDAAUCFileStatus@@@Z'),
        'cdelfile_orig': 0x78CAC0,     # DeleteFileFromCache
        'cdelfile_ours': ('map', '?DeleteFileFromCache@CResCache@@'
                                 'QAEHI@Z'),
        'entercs_orig': 0x8472CC,      # bound IAT slot
        'entercs_ours': ('map',
                         '?EnterCriticalSection@@'
                         'YAXPAUCRITICAL_SECTION@@@Z'),
        'leavecs_orig': 0x8472C8,      # bound IAT slot
        'leavecs_ours': ('map',
                         '?LeaveCriticalSection@@'
                         'YAXPAUCRITICAL_SECTION@@@Z'),
        'removeat_orig': 0x7FB3E3,     # CTypedPtrList::RemoveAt, exe-only
        'del_orig': 0x7FC984,          # operator delete(void*)
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'u32',
}

# rid/a3: the two stack-arg cells.  ktinit/nres: chitin+0x78E/+0x796.
# ktsize: kt[1].nFileSize at +0 (the size-compare operand).  walk/two:
# the entry-list shape.  e1idx/e2idx: Entry::nIndex.  gf/res/gst/cdel:
# the control stub rets.
SETS = {
    'full': dict(gf=0x40, res=1, gst=1, ktsize=0x4000, walk=1, two=0,
                 e1idx=1, cdel=1),
    'not-in-dirlist': dict(gf=0x50, res=1, gst=1, ktsize=0x4000,
                           walk=1, two=0, e1idx=1, cdel=1),
    'kt-uninit': dict(gf=0x40, res=1, gst=1, ktsize=0x4000, walk=1,
                      two=0, e1idx=1, cdel=1, ktinit=0),
    'idx-oob': dict(gf=0x40, res=1, gst=1, ktsize=0x4000, walk=1,
                    two=0, e1idx=1, cdel=1, nres=1),
    'resolve-rebuild': dict(gf=0x40, res=0, gst=1, ktsize=0x4000,
                            walk=1, two=0, e1idx=1, cdel=1),
    'gst-fail': dict(gf=0x40, res=1, gst=0, ktsize=0x4000, walk=1,
                     two=0, e1idx=1, cdel=1),
    'size-match': dict(gf=0x40, res=1, gst=1, ktsize=0, walk=1,
                       two=0, e1idx=1, cdel=1),
    'cdel-refuse': dict(gf=0x40, res=1, gst=1, ktsize=0x4000, walk=1,
                        two=0, e1idx=1, cdel=0),
    'walk-empty': dict(gf=0x40, res=1, gst=1, ktsize=0x4000, walk=0,
                       two=0, e1idx=1, cdel=1),
    'purge-2nodes': dict(gf=0x40, res=1, gst=1, ktsize=0x4000, walk=1,
                         two=1, e1idx=5, e2idx=1, cdel=1),
}

CHITIN = 0x10048000             # fixed pre-mapped band (c78a900)
FNAME_OFF = 0x40                # kt[k].nFileNameOffset
# LOW on purpose: final_state compares SNAPSHOT+kept-writes, presets are
# invisible, so the RMW result IS the compared value -- and vptr_norm zap()
# zeroes any write VALUE inside the side's PE span (ours reaches ~0x1100000,
# orig stops far below), so 0x1000000+0x4000=0x1004000 was zeroed ours-only.
# 0x200000 keeps every avail result under 0x400000 on both sides.
OLD_SIZE = 0x200000             # pre-set m_nCacheSize/m_nAvailable
OLD_ENTRIES = 5                 # pre-set m_nEntries
ENTRY_SIZE = 0x4000             # Entry::nSize, e1/e2
RES_ID = 0x100123               # >> 20 -> kt index 1


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')
    orig = side == 'orig'

    if not orig:
        import layout
        oc = layout.our_offsets(pdb, 'CResCache')
        assert oc['m_sDirName'][0] == 0x108, oc
        assert oc['m_nCacheSize'][0] == 0x11c, oc
        assert oc['m_nAvailableCacheSize'][0] == 0x120, oc
        assert oc['m_nEntries'][0] == 0x124, oc
        assert oc['m_lEntries'][0] == 0x128, oc

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rid = blk_alloc(4)         # nResFileID stack-arg cell
    a3 = blk_alloc(4)          # dead second arg
    kt = blk_alloc(0x80)       # 4 x 12-byte key-table records
    n1 = blk_alloc(0xc)        # list node (head)
    n2 = blk_alloc(0xc)        # list node (tail, 2-node sets)
    e1 = blk_alloc(0x18)       # Entry at the head node
    e2 = blk_alloc(0x18)       # Entry at the tail node
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('rid', rid, 4, 'val'), ('a3', a3, 4, 'val')])
    m.set_arg('rid', 0, pack('<I', RES_ID))
    m.set_arg('a3', 0, pack('<I', 7))

    # this blob: m_sDirName stub-dead, stale cache bookkeeping the
    # purge overwrites (m_nCacheSize is NOT touched by ValidateFile).
    m.uc.mem_write(this + 0x0, pack('<I', 0))
    m.uc.mem_write(this + 0x108, pack('<I', 0))
    m.uc.mem_write(this + 0x11c, pack('<I', OLD_SIZE))
    m.uc.mem_write(this + 0x120, pack('<I', OLD_SIZE))
    m.uc.mem_write(this + 0x124, pack('<I', OLD_ENTRIES))

    # g_pChitin arm -- read on every path (getfolder at minimum).  No
    # vtable: ValidateFile makes no vcall.
    m.uc.mem_write(a('gchitin'), pack('<I', CHITIN))
    m.uc.mem_write(CHITIN + 0x78e,
                   pack('<I', inp.get('ktinit', 1)))
    m.uc.mem_write(CHITIN + 0x796,
                   pack('<I', inp.get('nres', 2)))
    m.uc.mem_write(CHITIN + 0x792, pack('<I', kt))
    for i in range(4):
        m.uc.mem_write(kt + 12 * i + 0, pack('<I', inp['ktsize']))
        m.uc.mem_write(kt + 12 * i + 4, pack('<I', FNAME_OFF))

    # entries: e1 at the head node (no-match in 2-node sets), e2 at
    # the tail node (the 2-node match).  nSize is planted at BOTH
    # +8 (exe Entry offset) and +0x10 (ours Entry offset, 8-byte
    # compat CTime) -- see the layout note above; each side reads
    # only its own offset.
    m.uc.mem_write(e1 + 0, pack('<I', inp['e1idx']))
    m.uc.mem_write(e1 + 8, pack('<I', ENTRY_SIZE))
    m.uc.mem_write(e1 + 0x10, pack('<I', ENTRY_SIZE))
    m.uc.mem_write(e2 + 0, pack('<I', inp.get('e2idx', 1)))
    m.uc.mem_write(e2 + 8, pack('<I', ENTRY_SIZE))
    m.uc.mem_write(e2 + 0x10, pack('<I', ENTRY_SIZE))

    # the entry list.  Both walks start at tail [this+0x130] and
    # advance via pPrev [node+4] BEFORE the body, so the tail node is
    # visited first and can be removed safely.  n1.next is planted 0
    # even in the 2-node chain: the exe walk never reads pNext, and
    # ours' inline RemoveAt writes pPrev->pNext = pNext = 0 over it.
    if inp['walk'] and inp['two']:
        m.uc.mem_write(n1 + 0, pack('<I', 0))
        m.uc.mem_write(n1 + 4, pack('<I', 0))
        m.uc.mem_write(n1 + 8, pack('<I', e1))
        m.uc.mem_write(n2 + 0, pack('<I', 0))
        m.uc.mem_write(n2 + 4, pack('<I', n1))
        m.uc.mem_write(n2 + 8, pack('<I', e2))
        m.uc.mem_write(this + 0x128 + 4, pack('<I', n1))   # head
        m.uc.mem_write(this + 0x128 + 8, pack('<I', n2))   # tail
        m.uc.mem_write(this + 0x128 + 0xc, pack('<I', 2))  # count
    elif inp['walk']:
        m.uc.mem_write(n1 + 0, pack('<I', 0))
        m.uc.mem_write(n1 + 4, pack('<I', 0))
        m.uc.mem_write(n1 + 8, pack('<I', e1))
        m.uc.mem_write(this + 0x128 + 4, pack('<I', n1))   # head
        m.uc.mem_write(this + 0x128 + 8, pack('<I', n1))   # tail
        m.uc.mem_write(this + 0x128 + 0xc, pack('<I', 1))  # count
    else:
        m.uc.mem_write(this + 0x128 + 4, pack('<I', 0))
        m.uc.mem_write(this + 0x128 + 8, pack('<I', 0))
        m.uc.mem_write(this + 0x128 + 0xc, pack('<I', 0))

    def stub(name, addr, conv, nargs, pop, masks=None, inline=False,
             ret=0):
        d = {'name': name, 'addr': addr, 'conv': conv, 'nargs': nargs,
             'pop': pop, 'default': {'ret': ret}, 'inline_ok': inline}
        if masks:
            d['arg_masks'] = masks
        m.add_stub(d)

    # ours-only: CString default ctors where exe inline-inits from
    # 0x8c1758 (Task 202 empty-literal precedent) -- dropped.
    if not orig:
        stub('str_ctor', a('str_ctor'), 'thiscall', 0, 0, inline=True)

    # dtors: counts match per arm (sResolvedFileName/CFile/sFileName/
    # sDirName [+ per-iteration temps]) -- kept strict so an arm split
    # still shows.
    stub('ctd', a('ctd'), 'thiscall', 0, 0)
    stub('ctor_cfile', a('ctor_cfile'), 'thiscall', 0, 0)
    stub('dtor_cfile', a('dtor_cfile'), 'thiscall', 0, 0)

    # sDirName = m_sDirName (+ sResolvedFileName = temp2 in the
    # rebuild arm): src = this+0x108, honest both sides.
    stub('str_assign', a('str_assign'), 'thiscall', 1, 4)
    # sFileName = kt[nIndex] name char* -- arg computed identically.
    stub('str_assign_ch', a('str_assign_ch'), 'thiscall', 1, 4)

    # directory-list probe: == 0x50 (DIMM_NOT_IN_DIRECTORY_LIST) ->
    # early-out eax = 0 (polarity INVERTED vs RefreshStatus, whose
    # addfolder arm this function lacks).
    stub('getfolder', a('getfolder'), 'thiscall', 1, 4,
         ret=inp['gf'])

    # temp = sDirName + sFileName: exe callee pops 12 (sret shape),
    # ours cdecl with the caller cleaning 0xc -- thiscall/nargs 3 on
    # both sides so the raw lists align; arg_masks[0]=0 kills the ecx
    # artifact.
    stub('str_concat', a('str_concat'), 'thiscall', 3,
         12 if orig else 0, masks=[0, None, None, None])

    # alias resolve (nonzero = resolved; 0 -> the rebuild arm).
    stub('resolve', a('resolve'), 'thiscall', 2, 8,
         ret=inp['res'])

    # static CFile::GetStatus(LPCTSTR, CFileStatus&) -- PASCAL on the
    # exe (callee pops 8, NO add esp after the 0x78d612 call) vs ours
    # cdecl (`add esp,8`); a caller-pop stub on the exe side desyncs
    # esp 8/call (c78d090 walk-empty UC_ERR_FETCH_UNMAPPED).  ret is a
    # LEGAL control here: ValidateFile has NO assert lane (exe je
    # 0x78d6bc -> eax = 1; ours just skips the purge), unlike
    # RefreshStatus's fatal UTIL_ASSERT.
    stub('getstatus', a('getstatus'), 'stdcall' if orig else 'cdecl',
         2, 8 if orig else 0, masks=[0, 0], ret=inp['gst'])

    # the purge: DeleteFileFromCache(nIndex) -- ret 1 proceeds with
    # the accounting + removal, ret 0 (cdel-refuse set) skips them.
    stub('cdelfile', a('cdelfile'), 'thiscall', 1, 4,
         ret=inp['cdel'])

    # critical section: exe bound IAT stdcall (callee pops 4) vs ours
    # compat shims cdecl (caller pops 4); the arg is &this+0x144 --
    # honest both sides (exe spills it at 0x78d641 and passes the
    # spilled ebp at 0x78d6b4).
    for nm, xtra in (('entercs', 'entercs'), ('leavecs', 'leavecs')):
        m.add_stub({'name': nm,
                    'kind': 'iat' if orig else 'code',
                    'addr': a(xtra),
                    'conv': 'stdcall' if orig else 'cdecl',
                    'nargs': 1, 'pop': 4 if orig else 0,
                    'default': {'ret': 0}})

    # list walk: exe-only RemoveAt -- inline_ok (ours inlines the
    # unlink); the store_this replicates ours' inline unlink
    # end-state through ecx = this+0x128.  Single-node purge: node ==
    # head == tail -> head = next = 0, tail = prev = 0, count 1 -> 0.
    # 2-node purge (the TAIL node matches): tail = prev = n1, count
    # 2 -> 1, head untouched.
    if orig:
        stores = ([(8, 4, n1), (0xc, 4, 1)] if inp['two'] else
                  [(4, 4, 0), (8, 4, 0), (0xc, 4, 0)])
        m.add_stub({'name': 'removeat', 'addr': a('removeat'),
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'default': {'ret': 0},
                    'action': 'store_this',
                    'stores': stores})

    # node/entry frees: exe RemoveAt frees the node then del frees
    # the entry; ours ??3 node (0xc) + ??3 entry (0x18) inline.
    # Counts differ per purge -> inline_ok both; the real delete code
    # must not run either way.
    stub('del', a('del'), 'cdecl' if orig else 'stdcall',
         1 if orig else 2, 0 if orig else 8, inline=True)

    return m
