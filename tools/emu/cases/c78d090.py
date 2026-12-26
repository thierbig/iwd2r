"""0x78D090 CResCache::RefreshStatus(const CString& sDirName) -- re-read
CacheSize from the INI, rebuild m_sDirName, flush the whole entry list
(clearing each entry's key-table "cached" flag), then walk the key
table re-adding every file that still opens, and set m_bInitialized.

int CResCache::RefreshStatus(const CString& sDirName)
thiscall; `ret 4` (1 stack arg); eax = 1 success / 0 early-out.

exe 0x78D090 (disasm-verified 0x78D090-0x78D46D): SEH prolog; locals
CString v1 (dir), v2 (raw name), v3 (resolved), concat temps, CFile,
CFileStatus; 3 CString inline-inits from 0x8c1758 + CFile ctor
0x7fd58a run BEFORE the first call.  Flow:
  1. gppii: ecx = [0x8cf6d8]g_pChitin; vcall [vtbl+0xa0]
     GetIniFileName (ret pushed RAW as lpFileName); push 0xaf; push
     "CacheSize" 0x8b9e3c; push "Config" 0x8b9e34; call [0x847310]
     GetPrivateProfileIntA (IAT).  Clamp: `cmp eax,0x7d; jl clamp;
     cmp eax,0x863; jle keep` -> 175; `imul eax,0xf4240` -> product
     stored to BOTH m_nCacheSize +0x11c and m_nAvailableCacheSize
     +0x120 (exe stores the raw INI value to +0x11c first at 0x78d112,
     ours clamps in registers and stores only the product -- kept-write
     sequences differ, final state equal: EQUAL(state) on INI sets).
  2. strcmp 0x7e7a54 (cdecl) v1-copy?? -- exe 0x78d15e: cmp [esi],
     [0x8c5cf8] ("") via the CRT helper; != 0 -> op-eq(CString&)
     0x7fcd07: m_sDirName (+0x108) = sDirName.
  3. v1 = m_sDirName via op-eq(CString&) 0x7fcd07.
  4. getfolder: ecx = g_pChitin + 0x542 (cDimm), push &v1, call
     0x786080 FindDirectoryInDirectoryList; `cmp eax,0x50; jne walk`
     (0x50 = DIMM_NOT_IN_DIRECTORY_LIST).
  5. only when == 0x50: addfolder 0x782240 AddToDirectoryList(&v1,0);
     `test eax; je fail` (eax = 0, 4 dtors, ret).
  6. EnterCriticalSection [0x8472cc](&this+0x144).
  7. ONE list walk 0x78d20e-0x78d27a: head = [this+0x12c]; per node:
     RemoveAt 0x7fb3e3 (ecx = this+0x128 list base at fire, `lea
     ebp,[edi+0x128]` / `mov ecx,ebp` at 0x78d225/0x78d235 -- unlink
     head/tail/count), entry = [node+8], flag-clear guard chain
     ([chitin+0x78e] init, nIndex < [chitin+0x796], entries
     [chitin+0x792] != 0) -> `and word [entries+12*n+0xa], 0xfdff`
     at 0x78d263, del 0x7fc984 (frees the entry).
  8. post-walk 0x78d27b+: +0x120 = +0x11c, m_nEntries +0x124 = 0,
     LeaveCriticalSection [0x8472c8].
  9. main loop, k = 0..[chitin+0x624] (CDimm::m_nResFiles): TWO
     INDEPENDENT guards -- 0x78d2b5 [chitin+0x78e]==0 -> return FALSE;
     0x78d2c3 k >= [chitin+0x796] -> return FALSE (either alone
     exits; ours' old code collapsed them into `!init && k>=n` --
     THE FIX below).
 10. v2 = (entries + kt[k].nFileNameOffset) via op-eq(char*) 0x7fcd57;
 11. resolve: ecx = chitin+0x1916 (lAliases), push &v3, push temp
     (v1+v2 via concat 0x7fcdfd, callee pops 12), call 0x781ac0
     ResolveFileName; eax==0 -> rebuild arm: concat again, v3 = temp2
     via 0x7fcd07, dtor temp2.  dtor temp 0x7fcc1a either way.
 12. open: push 0, push 0x20, push v3.pch, ecx = &cFile, call 0x7fd69c
     (callee pops 12); eax != 0 -> close 0x7fd8b7, zero CFileStatus,
     GetStatus 0x7fdddf (STATIC PASCAL, callee pops 8 -- NO add esp
     after the 0x78d3bb call); eax==0 -> the
     assert lane (exe logs and CONTINUES -- ours' UTIL_ASSERT at
     0x6ee381 is FATAL int3: getstatus is scripted ret=1 in every set,
     the AccessFileInCache fatal-assert divergence); then AddFileToCache
     0x78c350 (k, &status.m_mtime, status.m_size).
 13. not-opened arm (open failed): the same nested guard chain +
     `and word [entries+12*k+0xa], 0xfdff` at 0x78d39f.
 14. success: m_bInitialized [this] = 1, dtors v3/cFile/v2/v1, eax = 1,
     ret 4.  Early-outs and the fail arm run the same 4 dtors.

ours ?RefreshStatus@CResCache@@QAEHABVCString@@@Z 0x6edf60 (disasm-
verified 0x6edf60-0x6ee34e, int3 pad to the next function at 0x6ee430):
same flow call-for-call, same exit taxonomy.  Divergences, all
absorbed:
- locals: ours calls the CString default ctor ??0CString@@QAE@XZ at
  the prologue where exe inline-inits from 0x8c1758 -- ours-only stub
  'str_ctor' inline_ok (Task 202 empty-literal precedent; no
  CStringData planted either side so the ctor must not run).
- walk shape: exe calls RemoveAt 0x7fb3e3 (frees the node) + del
  0x7fc984 (frees the entry), ours INLINES the unlink (head/tail/
  count writes at 0x6ee0ba-0x6ee0d8, `dec [edi+0x134]`) + ??3 node
  (0xc) at 0x6ee0e2 + ??3 entry (0x18) at 0x6ee128.  'removeat' is an
  exe-only stub whose action store_this replicates ours' inline
  unlink end-state for the single zero-terminator planted node
  (stores [(4,4,0),(8,4,0),(0xc,4,0)] through ecx = this+0x128:
  head = next = 0, tail = prev = 0, count 1 -> 0); 'del'
  is one stub name with per-side conv (exe cdecl 1/0, ours stdcall
  2/8 ??3@YAXPAXI@Z), BOTH inline_ok -- per-iteration call counts
  differ (exe 1, ours 2) but the unlink WRITES match, and the kept
  kt flag-clear proves the walk ran.
- strcmp spelling: exe calls plain CRT strcmp 0x7e7a54 (cdecl, 2
  stack args); ours calls the member ?Compare@CString@@QBEHPBD@Z
  (thiscall).  Shape differs -> one stub name 'cmpdir', per-side
  conv/pop, inline_ok both; the scripted ret drives the empty-string
  flip (cmpdir-equal set skips the m_sDirName assign on both sides).
- SEH + /GS: ours has an fs:[0] chain save/restore and a cookie check
  (call 0x40c67b at the common tail 0x6ee333) -- internal, no stubs;
  both sides end `ret 4` (exe 0x78d46d, ours 0x6ee34e).
- concat: exe callee pops 12 (sret shape) vs ours free ??H cdecl
  `add esp,0xc` -- declared thiscall/nargs 3 on BOTH sides so the raw
  lists align; arg_masks[0]=0 kills the ecx artifact (c78cac0).
- open flags: exe pushes 0x20, ours pushes 0 (modeRead) -- masked;
  pch slot stub-dead -- masked.  GetStatus call SHAPE differs: exe
  PASCAL (callee pops 8, no add esp at 0x78d3c0) vs ours cdecl (2,
  caller pops at 0x6ee28a) -- per-side conv/pop; both args masked
  (path cell stub-dead, status local never written by the stub).

THE FIX (src/CResCache.cpp, cites exe 0x78d2b5-0x78d2bd and
0x78d2c3-0x78d2c9): ours collapsed the two independent main-loop
guards into `if (!bInitialized && nIndex >= m_nResFiles) return
FALSE`, which (a) walks m_pResFileNameEntries while the key table is
UNINITIALIZED when k < m_nResFiles (exe returns FALSE at 0x78d2bd),
and (b) reads entries[k] OUT OF BOUNDS when the table is initialized
but k >= m_nResFiles (exe returns FALSE at 0x78d2c9).  Replaced with
two independent early-return ifs.  kt-uninit / idx-oob sets flip
them; the pre-fix binary (built during row 7) shows the collapsed
shape at 0x6ee180-0x6ee18f (`jne` skips the range check when
init != 0).

Stub policy: every callee recorded on BOTH sides under one name
unless noted, plain default ret 0 except the controls ('gppii' INI
value, 'getfolder' 0x50-vs-other, 'addfolder' 1-vs-0, 'resolve'
1-vs-0, 'file_open' 1-vs-0, 'cmpdir' -1-vs-0); 'getstatus' ret=1 in
EVERY set (fatal-assert divergence).  g_pChitin->GetIniFileName is a
VCALL through the planted vtable: [gchitin]=CHITIN, [CHITIN]=VT,
[VT+0xa0]=hook; exe hook = 0x78d470 (ValidateFile entry, never
reached otherwise), ours hook = ('map', ValidateFile body) -- the
stub rets the "chitin.ini" blk which both sides push RAW as gppii's
lpFileName (exe `push eax` 0x78d0f9, ours `push eax` 0x6edfe0).
vptr_norm per c78c130; m_bInitialized is only ever WRITTEN here (no
offset-0 read either side -- the earlier uninit-cache set idea was
dropped).

Fixtures: this = CResCache blob (m_bInitialized +0x0 preset 0,
m_sDirName +0x108 preset 0 -- stub-dead, m_nCacheSize/m_nAvailable
CacheSize +0x11c/+0x120 preset 0x1000000, m_nEntries +0x124 preset 5,
m_lEntries +0x128 head/tail/count per set); g_pChitin ('map' pair)
-> fixed band 0x10048000 with vtable hook, cDimm receivers chitin+
0x542 / chitin+0x1916 (raw, same both sides), keyTable bInitialized
+0x78E, m_nResFiles +0x796 = nres, entries base +0x792 = kt blk (12-
byte records, nFileNameOffset +4 = 0x40 -> same kt+0x40 char* token
both sides, flags +0xA = 0xFFFF so the clear is a visible kept write
-> 0xFDFF), loop bound CDimm::m_nResFiles chitin+0x624 = looptop.
The list node: single MFC terminator {next=0, prev=0, data=entry},
head = tail = node, count = 1 -- both walks advance esi = [esi] first
and iterate while next != 0, so a self-linked node spins forever.
entry nIndex = 1 (< nres).  sDirName param is a CString& ('ref' push,
cell stub-dead).  blk order this/sb/strbuf/kt/node/entry identical
both sides.

Sets (11): full (2 loop iterations, resolve ok, all opens succeed,
walk clears kt[1]), resolve-rebuild (rebuild arm per iteration),
open-fail (not-opened arm clears kt[0], no close/getstatus/addfile),
walk-empty (head = 0: no removeat/del/walk flag-clear), kt-uninit
(main-loop guard 1 -> FALSE after the walk -- FIX FLIP), idx-oob
(nres = 0: guard 2 fires at k = 0 -- FIX FLIP), ini-clamp-low (5 ->
175 -> 175e6), ini-clamp-high (99999 -> 175), cmpdir-equal (strcmp
ret 0: m_sDirName = sDirName skipped), in-dirlist (getfolder 0x40,
addfolder called), addfolder-fail (getfolder 0x40, addfolder 0 ->
fail arm eax = 0, no critical section).

Precedents: c78cac0 (same CResCache blob + g_pChitin band + concat/
resolve/dir-list stub pairs + strcmp spelling), c426ee0 (per-side
iat/code gppii idiom), c78c130 (vptr_norm).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCache::RefreshStatus',
    'short': 'RefreshStatus: flush entries, re-add openable files',
    'exe': 0x78D090,
    'ours': ('map', '?RefreshStatus@CResCache@@QAEHABVCString@@@Z'),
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
        'addfolder_orig': 0x782240,    # AddToDirectoryList
        'addfolder_ours': ('map',
                           '?AddToDirectoryList@CDimm@@'
                           'QAEHABVCString@@H@Z'),
        'cmpdir_orig': 0x7E7A54,       # plain CRT strcmp
        'cmpdir_ours': ('map', '?Compare@CString@@QBEHPBD@Z'),
        'str_concat_orig': 0x7FCDFD,   # CString_Concat (pops 12)
        'str_concat_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'resolve_orig': 0x781AC0,      # AliasList ResolveFileName
        'resolve_ours': ('map',
                         '?ResolveFileName@CAliasList@@'
                         'QAEHABVCString@@AAV2@@Z'),
        'file_open_orig': 0x7FD69C,
        'file_open_ours': ('map', '?Open@CFile@@UAEHPBDIPAX@Z'),
        'file_close_orig': 0x7FD8B7,
        'file_close_ours': ('map', '?Close@CFile@@UAEXXZ'),
        'getstatus_orig': 0x7FDDDF,    # static, cdecl on both sides
        'getstatus_ours': ('map',
                           '?GetStatus@CFile@@SAHPBDAAUCFileStatus@@@Z'),
        'addfile_orig': 0x78C350,      # AddFileToCache(k, &mtime, size)
        'addfile_ours': ('map',
                         '?AddFileToCache@CResCache@@QAEXIABVCTime@@I@Z'),
        'gppii_orig': 0x847310,        # bound IAT slot
        'gppii_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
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
        'hook_orig': 0x78D470,         # vtable+0xa0 -> ValidateFile
        'hook_ours': ('map', '?ValidateFile@CResCache@@QAEHIH@Z'),
    },
    'returns': 'u32',
}

# ini: the GetPrivateProfileIntA ret (175 = default).  ktinit/nres:
# chitin+0x78E / +0x796.  looptop: chitin+0x624 (CDimm::m_nResFiles).
# walk: plant the one-node entry list.  gf/af/res/open/cd: the control
# stub rets.
SETS = {
    'full': dict(ktinit=1, nres=2, looptop=2, walk=1, ini=175, gf=0x50,
                 af=1, res=1, open=1, cd=-1),
    'resolve-rebuild': dict(ktinit=1, nres=2, looptop=2, walk=1,
                            ini=175, gf=0x50, af=1, res=0, open=1,
                            cd=-1),
    'open-fail': dict(ktinit=1, nres=2, looptop=2, walk=1, ini=175,
                      gf=0x50, af=1, res=1, open=0, cd=-1),
    'walk-empty': dict(ktinit=1, nres=2, looptop=2, walk=0, ini=175,
                       gf=0x50, af=1, res=1, open=1, cd=-1),
    'kt-uninit': dict(ktinit=0, nres=2, looptop=2, walk=1, ini=175,
                      gf=0x50, af=1, cd=-1),
    'idx-oob': dict(ktinit=1, nres=0, looptop=2, walk=1, ini=175,
                    gf=0x50, af=1, cd=-1),
    'ini-clamp-low': dict(ktinit=1, nres=2, looptop=2, walk=1, ini=5,
                          gf=0x50, af=1, res=1, open=1, cd=-1),
    'ini-clamp-high': dict(ktinit=1, nres=2, looptop=2, walk=1,
                           ini=99999, gf=0x50, af=1, res=1, open=1,
                           cd=-1),
    'cmpdir-equal': dict(ktinit=1, nres=2, looptop=2, walk=1, ini=175,
                         gf=0x50, af=1, res=1, open=1, cd=0),
    'in-dirlist': dict(ktinit=1, nres=2, looptop=2, walk=1, ini=175,
                       gf=0x40, af=1, res=1, open=1, cd=-1),
    'addfolder-fail': dict(ktinit=1, nres=2, looptop=2, walk=1, ini=175,
                           gf=0x40, af=0, cd=-1),
}

CHITIN = 0x10048000             # fixed pre-mapped band (c78a900)
VT = CHITIN + 0x2000            # planted CChitin vtable
FNAME_OFF = 0x40                # kt[k].nFileNameOffset
KT_FLAGS = 0xFFFF               # pre-planted "cached" bits; the walk
                                # clear makes kt[1] 0xFDFF, the
                                # not-opened arm makes kt[0] 0xFDFF
OLD_SIZE = 0x1000000            # pre-set m_nCacheSize/m_nAvailable
OLD_ENTRIES = 5                 # pre-set m_nEntries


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
        assert oc['m_bInitialized'][0] == 0x0, oc
        assert oc['m_sDirName'][0] == 0x108, oc
        assert oc['m_nCacheSize'][0] == 0x11c, oc
        assert oc['m_nAvailableCacheSize'][0] == 0x120, oc
        assert oc['m_nEntries'][0] == 0x124, oc
        assert oc['m_lEntries'][0] == 0x128, oc

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sb = blk_alloc(4)          # the const CString& param cell
    strbuf = blk_alloc(12)     # "chitin.ini" -- the GetIniFileName ret
    kt = blk_alloc(0x80)       # 4 x 12-byte key-table records
    node = blk_alloc(0xc)      # single self-linked CPtrList node
    entry = blk_alloc(0x18)    # Entry, nIndex = 1
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('sd', sb, 4, 'ref')])

    # this blob: m_bInitialized preset 0 (the success path writes 1),
    # stub-dead m_sDirName, stale cache bookkeeping the run overwrites.
    m.uc.mem_write(this + 0x0, pack('<I', 0))
    m.uc.mem_write(this + 0x108, pack('<I', 0))
    m.uc.mem_write(this + 0x11c, pack('<I', OLD_SIZE))
    m.uc.mem_write(this + 0x120, pack('<I', OLD_SIZE))
    m.uc.mem_write(this + 0x124, pack('<I', OLD_ENTRIES))
    if inp['walk']:
        m.uc.mem_write(this + 0x128 + 4, pack('<I', node))   # head
        m.uc.mem_write(this + 0x128 + 8, pack('<I', node))   # tail
        m.uc.mem_write(this + 0x128 + 0xc, pack('<I', 1))    # count
    else:
        m.uc.mem_write(this + 0x128 + 4, pack('<I', 0))
        m.uc.mem_write(this + 0x128 + 8, pack('<I', 0))
        m.uc.mem_write(this + 0x128 + 0xc, pack('<I', 0))

    # g_pChitin arm -- read on every path (getfolder at minimum).
    m.uc.mem_write(a('gchitin'), pack('<I', CHITIN))
    m.uc.mem_write(CHITIN, pack('<I', VT))              # vtable ptr
    m.uc.mem_write(VT + 0xa0, pack('<I', a('hook')))    # GetIniFileName
    m.uc.mem_write(strbuf, b'chitin.ini\x00')
    m.uc.mem_write(CHITIN + 0x78e, pack('<I', inp['ktinit']))
    m.uc.mem_write(CHITIN + 0x796, pack('<I', inp['nres']))
    m.uc.mem_write(CHITIN + 0x792, pack('<I', kt))
    m.uc.mem_write(CHITIN + 0x624, pack('<I', inp['looptop']))
    for i in range(4):
        m.uc.mem_write(kt + 12 * i + 4, pack('<I', FNAME_OFF))
        m.uc.mem_write(kt + 12 * i + 0xA, pack('<H', KT_FLAGS))
    # the one list node: proper MFC terminator (next = prev = 0), data
    # = entry (nIndex < nres).  BOTH walks advance esi = [esi] before
    # the body and iterate while next != 0 -- a self-linked node loops
    # forever (first-run 2M-instruction budget ERRORs on 10 sets).
    m.uc.mem_write(node + 0, pack('<I', 0))
    m.uc.mem_write(node + 4, pack('<I', 0))
    m.uc.mem_write(node + 8, pack('<I', entry))
    m.uc.mem_write(entry + 0, pack('<I', 1))    # Entry::nIndex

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

    # dtors: counts match per arm (v3/cFile/v2/v1 [+ per-iteration
    # temps]) -- kept strict so an arm split still shows.
    stub('ctd', a('ctd'), 'thiscall', 0, 0)
    stub('ctor_cfile', a('ctor_cfile'), 'thiscall', 0, 0)
    stub('dtor_cfile', a('dtor_cfile'), 'thiscall', 0, 0)

    # m_sDirName = sDirName (when not empty) + v1 = m_sDirName
    # (+ v3 = temp2 in the rebuild arms).
    stub('str_assign', a('str_assign'), 'thiscall', 1, 4)
    # v2 = kt[k] name char* -- arg computed identically both sides.
    stub('str_assign_ch', a('str_assign_ch'), 'thiscall', 1, 4)

    # controls: directory-list probe (0x50 sentinel), folder add.
    stub('getfolder', a('getfolder'), 'thiscall', 1, 4,
         ret=inp.get('gf', 0x50))
    stub('addfolder', a('addfolder'), 'thiscall', 2, 8,
         ret=inp.get('af', 1))

    # empty-name probe: exe CRT strcmp (cdecl, 2) vs ours CString::
    # Compare (thiscall) -- shape differs, inline_ok both; the ret
    # drives the assign-skip flip.
    stub('cmpdir', a('cmpdir'), 'cdecl' if orig else 'thiscall',
         2 if orig else 1, 0 if orig else 4, inline=True,
         ret=inp.get('cd', -1))

    # temp = v1 + v2: exe callee pops 12 (sret shape), ours cdecl with
    # the caller cleaning 0xc -- thiscall/nargs 3 on both sides so the
    # raw lists align; arg_masks[0]=0 kills the ecx artifact.
    stub('str_concat', a('str_concat'), 'thiscall', 3,
         12 if orig else 0, masks=[0, None, None, None])

    # controls: alias resolve (nonzero = resolved), file open.
    stub('resolve', a('resolve'), 'thiscall', 2, 8,
         ret=inp.get('res', 1))
    stub('file_open', a('file_open'), 'thiscall', 3, 12,
         masks=[None, 0, 0, None],         # pch stub-dead, flags differ
         ret=inp.get('open', 1))
    stub('file_close', a('file_close'), 'thiscall', 0, 0)

    # static CFile::GetStatus(LPCTSTR, CFileStatus&) -- PASCAL: exe
    # `call 0x7fdddf` with NO add esp after (0x78d3bb->0x78d3c0, callee
    # pops 8) vs ours cdecl `add esp,8` at 0x6ee28a.  Per-side conv/pop;
    # a caller-pop stub on the exe side desyncs esp by 8 per call and
    # the epilogue `ret 4` fetches garbage (first-run walk-empty
    # UC_ERR_FETCH_UNMAPPED at eip=0).  ret 1 in EVERY set: exe logs
    # the failed GetStatus and continues, ours' UTIL_ASSERT path at
    # 0x6ee381 is a fatal int3 (AccessFileInCache divergence).
    stub('getstatus', a('getstatus'), 'stdcall' if orig else 'cdecl',
         2, 8 if orig else 0, masks=[0, 0], ret=1)

    # AddFileToCache(k, &mtime, size): &mtime is a local-address token
    # -- masked; k and size compare honestly (size = 0 both sides, the
    # zeroed status local).
    stub('addfile', a('addfile'), 'thiscall', 3, 12,
         masks=[None, None, 0, None])

    # INI read: exe bound IAT (stdcall, callee pops 16) vs ours compat
    # shim (cdecl, caller pops 16).  arg_cstr: section/key literals
    # live at different addresses per side -- compare CONTENTS.
    m.add_stub({'name': 'gppii',
                'kind': 'iat' if orig else 'code',
                'addr': a('gppii'),
                'conv': 'stdcall' if orig else 'cdecl',
                'nargs': 4, 'pop': 16 if orig else 0,
                'arg_cstr': [True, True, None, None],
                'default': {'ret': inp.get('ini', 175)}})

    # critical section: exe bound IAT stdcall (callee pops 4) vs ours
    # compat shims cdecl (caller pops 4); the arg is &this+0x144 --
    # honest both sides.
    for nm, xtra, pop_o in (('entercs', 'entercs', 0),
                            ('leavecs', 'leavecs', 0)):
        m.add_stub({'name': nm,
                    'kind': 'iat' if orig else 'code',
                    'addr': a(xtra),
                    'conv': 'stdcall' if orig else 'cdecl',
                    'nargs': 1, 'pop': 4 if orig else 0,
                    'default': {'ret': 0}})

    # list walk: exe-only RemoveAt -- inline_ok (ours inlines the
    # unlink); the store_this replicates ours' inline unlink end-state
    # for the single zero-terminator node through ecx = this+0x128:
    # node == head -> head = next = 0, node == tail -> tail = prev = 0,
    # count 1 -> 0.
    if orig:
        m.add_stub({'name': 'removeat', 'addr': a('removeat'),
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'default': {'ret': 0},
                    'action': 'store_this',
                    'stores': [(4, 4, 0), (8, 4, 0), (0xc, 4, 0)]})

    # node/entry frees: exe RemoveAt frees the node then del frees the
    # entry; ours ??3 node (0xc) + ??3 entry (0x18) inline.  Counts
    # differ per iteration -> inline_ok both; the real delete code
    # must not run either way.
    stub('del', a('del'), 'cdecl' if orig else 'stdcall',
         1 if orig else 2, 0 if orig else 8, inline=True)

    # g_pChitin->GetIniFileName vcall hook: rets the "chitin.ini" blk,
    # which both sides push RAW as gppii's lpFileName.
    stub('getinifile', a('hook'), 'thiscall', 0, 0, ret=strbuf)
    return m
