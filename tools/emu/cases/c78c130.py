"""0x78C130 CResCache::AccessFileInCache(UINT nIndex) -- make sure one
key-table entry (a BIF) is present in the cache list, resolving the
entry's file name through the alias list first.

void CResCache::AccessFileInCache(UINT nIndex)
thiscall; `ret 4` (1 stack arg).  Writes NO this-fields -- the verdict
rides entirely on the call list (stack writes are dropped by keep()).

exe 0x78C130 (disasm-verified 0x78c180-0x78c2fc, listing for the head):
SEH prolog (scope table 0x8442c0); locals CString v1@ebp-0x18,
v2@ebp-0x1c, v3@ebp-0x14 -- inline-initialized from the empty-string
global 0x8c1758 with NO ctor calls -- and CFile@ebp-0x2c (ctor
0x7fd58a); status buffer @ebp-0x144 (VC6 CFileStatus: ctime+0, mtime+4,
atime+8, size+0xC).  Flow:
  1. guard `mov eax,[edi]; test; je exit` -- m_bInitialized (this+0).
  2. v1 = m_sDirName (this+0x108) via op-eq(CString&) 0x7fcd07 @0x78c18f
     (push eax, callee pops 4).
  3. getfolder: ecx = [0x8cf6d8]g_pChitin + 0x542 (cResourceManager),
     push &v1, call 0x786080 GetGameFolderIndex @0x78c1a4 (callee pops
     4); `cmp eax,0x50; jne 0x78c1cd` (0x50 = DIMM_NOT_IN_DIRECTORY_LIST).
  4. only when == 0x50: addfolder 0x782240 AddFolderToGamePaths(&v1, 0)
     @0x78c1c0 (2 pushes, callee pops 8); `test eax; je exit`.
  5. key-table guards @0x78c1cd-0x78c1eb: [chitin+0x78E] (key table
     bInitialized) test -> exit; esi = [ebp+8] nIndex vs [chitin+0x796]
     m_nResFiles, `jae exit`; entries base [chitin+0x792].
  6. v2 = char* via op-eq(char*) 0x7fcd57 @0x78c204, arg =
     [entries + idx*12 + 4] + entries (Entry.nFileNameOffset relative
     to the entries base) -- the fixture plants that dword so both
     sides compute the SAME blk token.
  7. temp = concat: the temp lands in the REUSED param slot [ebp+8]
     (sret first) `push &v2; push &v1; push &[ebp+8]`, call 0x7fcdfd
     CString_Concat @0x78c215 (3 pushes, callee pops 12; ecx = &temp
     left over from the lea -- an artifact, masked).
  8. resolve: ecx = chitin+0x1916 (lAliases), push &v3, push &temp,
     call 0x781ac0 AliasList_ResolveFolderPath @0x78c22e (callee pops
     8); `test eax; sete bl` -- bl = (eax == 0) = NEEDS folder prefix.
  9. dtor temp 0x7fcc1a @0x78c23f.
 10. rebuild arm (bl): concat again @0x78c254, v3 = temp via 0x7fcd07
     @0x78c261, dtor temp2 @0x78c26d.
 11. open: push 0, push 0, push v3.pch ([ebp-0x14]), ecx = &cFile,
     call 0x7fd69c CFile::Open @0x78c27d (callee pops 12);
     `test eax; je exit`.
 12. close 0x7fd8b7 @0x78c289; then GetFileTimeData(v3.pch, &status)
     0x7fdddf @0x78c299 (2 pushes, callee pops 8); `test eax;
     jne 0x78c2ba` -- on FAILURE exe calls AssertionFailed(0x29e2
     [=10722, the ChDimm.cpp line], 0x8b9a18, 0x8a636c, 0) @0x78c2b2
     cdecl `add esp,0x10` and CONTINUES (exe asserts are non-fatal).
 13. now: `lea ecx,[ebp+8]; push ecx`, call 0x7fb1a6
     GetCurrentUnixEpochSecondsWrapper @0x78c2be (callee pops 4; ecx
     AND stack arg0 both point at the reused param slot -- sret shape),
     `mov edx,[eax]` -- DEREFERENCES the return, so the scripted ret
     must be mapped -- then status.mtime = [eax] @0x78c2ce (stack).
 14. updateattrs: push &status, push v3.pch, call 0x7fdf44
     UpdateFileAttributes @0x78c2da (callee pops 8).
 15. add_entry: push [ebp-0x138] (m_size), push &[ebp-0x140] (&mtime),
     push esi (nIndex saved at 0x78c1e0), ecx = edi, call 0x78c350
     AddCachedBifEntry @0x78c2f7.
exit 0x78c2fc: CFile dtor 0x7fd5df, CString dtors v3/v2/v1 (0x7fcc1a
@0x78c30f/0x78c31b/0x78c32a), `ret 4` @0x78c33f.

ours ??4... AccessFileInCache (disasm-verified at ?AccessFileInCache@
CResCache@@QAEXI@Z 0x6eca90): same flow call-for-call.  Divergences,
all absorbed:
- locals: ours calls the CString default ctor ??0CString@@QAE@XZ three
  times (0x6ecac3/0x6ecace/0x6ecae0 via ILT -> 0x906670) where exe
  inline-inits from 0x8c1758 -- ours-only stub 'str_ctor' inline_ok
  (3-vs-0 count), the Task 202 empty-literal precedent (ours' empty
  literal 0xEB1D94 differs from exe's 0x8c1758, so the ctor must not
  run: the fixture plants no CStringData for either).
- dirs: ours 0x4b7a00 ?FindDirectoryInDirectoryList@CDimm@@ (same 0x50
  sentinel, cmp eax,0x50 at 0x6ecb24) and 0x4b5220 ?AddToDirectoryList
  @CDimm@@H -- the exe names are the listing's GetGameFolderIndex /
  AddFolderToGamePaths; one stub name each side, same receiver shape
  (g_pChitin + 0x542).
- resolve: ours 0x48aaf0 ?ResolveFileName@CAliasList@@QAEHABVCString@@
  AAV2@@Z, SAME POLARITY as exe (`test esi; jne found` at 0x6ecbd0 vs
  exe `test eax; sete bl`), so one scripted ret drives both arms.
- concat: exe callee pops 12 (sret-thiscall shape) vs ours free
  ??H@YA?AVCString@@ABV0@0@Z 0x906750 cdecl `add esp,0xc` -- declared
  thiscall/nargs 3 on BOTH sides so the raw arg lists align (4 slots),
  arg_masks[0]=0 kills the ecx artifact; ours pop 0 (caller cleans).
- GetFileTimeData twin: ours ?GetStatus@CFile@@SAHPBDAAUCFileStatus@@@Z
  0x908940 static cdecl (`add esp,8`); exe callee pops 8.  OURS
  ASSERTS FATAL on FALSE (UtilAssert at the ChDimm.cpp:10722 site,
  int3-padded noreturn) where exe's AssertionFailed returns -- the
  FALSE arm is deliberately never driven and getstatus is scripted
  ret 1 in every set (documented divergence, not a fix: ours chose a
  hard assert).
- now: exe sret-shaped wrapper whose return the caller DEREFERENCES;
  ours INLINED CTime::GetCurrentTime into a direct ?iwd2r_time@@YA_JPA_J@Z
  (0x911010; the map's ?GetCurrentTime@CTime@@SA?AV1@XZ 0x6edc40 is an
  incremental-copy wrapper over the same ILT) with an eax:edx pair --
  shape divergence, inline_ok, scripted ret = a mapped blk on both
  sides (exe reads [ret]; ours stores the pair to stack, dropped).
  The time VALUE is dead by final state (mtime is a stack local both
  sides; add_entry only records its ADDRESS token).
- updateattrs: exe 0x7fdf44 UpdateFileAttributes(pch, &status) vs ours
  ?SetStatus@CFile@@SAXPBDABUCFileStatus@@@Z 0x909230 with a DEAD push 0
  before the two real args (caller cleans 0xc) -- the ours NOTE in
  src/CResCache.cpp ("unknown unwind changes around SetStatus") marks
  this as a DELIBERATE DEVIATION, kept, stubbed inline_ok (arg lists
  would misalign 3-vs-2; the status buffer is a dropped stack region
  and nothing reads it).
- m_size lane: ours zero-fills its 24-byte status (m_size = 0 -> token
  0x00000000) while exe's stubbed GetFileTimeData leaves stack garbage
  -> add_entry's arg_masks[3] = 0 masks the size slot on both sides.
  The real writes (GetStatus filling m_size) are exactly what a stub
  cannot reproduce; the token loss is recorded here.

Stub policy: every callee recorded on BOTH sides under one name, plain
default ret 0 except the four controls ('getfolder' 0x50-vs-other,
'addfolder' 1-vs-0, 'resolve' 1-vs-0, 'file_open' 1-vs-0) and
'getstatus' ret 1 everywhere (the fatal-assert rule above).  vptr_norm
per c78c020/c78bf50.  No UtilAssert stub: every path that reaches it
errors loudly instead (tripwire).

Fixtures: this = CResCache blob (m_bInitialized +0x0, m_sDirName +0x108
planted 0 -- the op-eq stubs never deref it); g_pChitin ('map' pair)
-> fixed band 0x10048000 with keyTable bInitialized +0x78E,
m_nResFiles +0x796 = 8, entries base +0x792 = kt blk; kt[ni].nFileNameOffset
(+12*ni+4) = 0x40 -> both sides' str_assign_ch arg normalizes to the
same blk token.  nIndex is the single stack arg ('ni', val).

Sets (8): the full resolved path, the rebuild arm, in-list-already
(getfolder != 0x50), open-fail (early exit, no close/getstatus), key
table uninitialized, nIndex out of range, cache uninitialized (exit
before g_pChitin is read), addfolder failure.  Not driven: exe's
non-fatal assert arm (would fault ours' fatal UtilAssert -- see stub
policy).

Precedents: c78c020 (CResCache this blob, g_pChitin band + key table
plant, IAT-vs-cdecl pair style), c78a900 (g_pChitin ('map') pair +
pdb member-offset asserts), c41dfe0 (CString sret/callee-stub idioms,
inline_ok semantics), c4297c0 ('ctd' stubbed-callee).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCache::AccessFileInCache',
    'short': 'AccessFileInCache: resolve one key-table entry, add it',
    'exe': 0x78C130,
    'ours': ('map', '?AccessFileInCache@CResCache@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CResCache',
    'this_size': 0x168,
    'members': ('m_bInitialized', 'm_sDirName', 'm_nEntries',
                'm_lEntries', 'm_criticalSection'),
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
        'str_concat_orig': 0x7FCDFD,   # CString_Concat (callee pops 12)
        'str_concat_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'getfolder_orig': 0x786080,    # GetGameFolderIndex
        'getfolder_ours': ('map',
                           '?FindDirectoryInDirectoryList@CDimm@@'
                           'QAEHABVCString@@@Z'),
        'addfolder_orig': 0x782240,    # AddFolderToGamePaths
        'addfolder_ours': ('map',
                           '?AddToDirectoryList@CDimm@@'
                           'QAEHABVCString@@H@Z'),
        'resolve_orig': 0x781AC0,      # AliasList_ResolveFolderPath
        'resolve_ours': ('map',
                         '?ResolveFileName@CAliasList@@'
                         'QAEHABVCString@@AAV2@@Z'),
        'file_open_orig': 0x7FD69C,
        'file_open_ours': ('map', '?Open@CFile@@UAEHPBDIPAX@Z'),
        'file_close_orig': 0x7FD8B7,
        'file_close_ours': ('map', '?Close@CFile@@UAEXXZ'),
        'getstatus_orig': 0x7FDDDF,    # GetFileTimeData (callee pops 8)
        'getstatus_ours': ('map',
                           '?GetStatus@CFile@@SAHPBDAAUCFileStatus@@@Z'),
        'now_orig': 0x7FB1A6,          # ...EpochSecondsWrapper (sret)
        'now_ours': ('map', '?iwd2r_time@@YA_JPA_J@Z'),
        'updateattrs_orig': 0x7FDF44,  # UpdateFileAttributes
        'updateattrs_ours': ('map',
                             '?SetStatus@CFile@@SAXPBDABUCFileStatus@@@Z'),
        'add_entry_orig': 0x78C350,    # AddCachedBifEntry
        'add_entry_ours': ('map',
                           '?AddFileToCache@CResCache@@'
                           'QAEXIABVCTime@@I@Z'),
    },
    'returns': 'void',
}

# binit0: CResCache::m_bInitialized (this+0).  ktinit: chitin+0x78E.
# ni: the nIndex param (m_nResFiles is 8 in every set).  gf/af/res/
# open: the four control stub rets.
SETS = {
    'added-resolved': dict(binit0=1, ktinit=1, ni=3, gf=0x50, af=1,
                           res=1, open=1),
    'added-rebuilt': dict(binit0=1, ktinit=1, ni=3, gf=0x50, af=1,
                          res=0, open=1),
    'in-list': dict(binit0=1, ktinit=1, ni=3, gf=0x40, af=1,
                    res=1, open=1),
    'open-fail': dict(binit0=1, ktinit=1, ni=3, gf=0x50, af=1,
                      res=0, open=0),
    'kt-uninit': dict(binit0=1, ktinit=0, ni=3, gf=0x50, af=1),
    'idx-oob': dict(binit0=1, ktinit=1, ni=8, gf=0x50, af=1),
    'addfolder-fail': dict(binit0=1, ktinit=1, ni=3, gf=0x50, af=0),
    'uninit-cache': dict(binit0=0, ni=3),
}

CHITIN = 0x10048000             # fixed pre-mapped band (c78a900)
M_NRESFILES = 8
FNAME_OFF = 0x40                # kt[ni].nFileNameOffset


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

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

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    ni = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('ni', ni, 4, 'val')])
    m.set_arg('ni', 0, pack('<I', inp['ni']))

    # this blob: m_bInitialized, empty m_sDirName (the op-eq stubs
    # never deref it), everything else 0 (no list walk on this path).
    m.uc.mem_write(this + 0x0, pack('<I', inp['binit0']))
    m.uc.mem_write(this + 0x108, pack('<I', 0))

    # time value the 'now' stub ret points at (exe derefs it at
    # 0x78c2c3; ours just stores the pair -- dead by final state).
    tblk = blk_alloc(4)
    m.uc.mem_write(tblk, pack('<I', 0x5A17D200))

    # g_pChitin arm -- every set except 'uninit-cache' reads it (the
    # getfolder call runs before the key-table guards).
    if inp['binit0']:
        kt = blk_alloc(0x100)
        m.uc.mem_write(a('gchitin'), pack('<I', CHITIN))
        m.uc.mem_write(CHITIN + 0x78E, pack('<I', inp['ktinit']))
        m.uc.mem_write(CHITIN + 0x796, pack('<I', M_NRESFILES))
        m.uc.mem_write(CHITIN + 0x792, pack('<I', kt))
        for i in range(M_NRESFILES):
            m.uc.mem_write(kt + 12 * i + 4, pack('<I', FNAME_OFF))
    else:
        # exit happens at the m_bInitialized guard; g_pChitin unread.
        m.uc.mem_write(a('gchitin'), pack('<I', 0))

    def stub(name, addr, conv, nargs, pop, masks=None, inline=False,
             ret=0):
        d = {'name': name, 'addr': addr, 'conv': conv, 'nargs': nargs,
             'pop': pop, 'default': {'ret': ret}, 'inline_ok': inline}
        if masks:
            d['arg_masks'] = masks
        m.add_stub(d)

    # ours-only: three CString default ctors where exe inline-inits
    # from 0x8c1758 (Task 202 empty-literal precedent) -- dropped.
    if not orig:
        stub('str_ctor', a('str_ctor'), 'thiscall', 0, 0, inline=True)

    # dtors: counts match per arm (temp [+ temp2] + v3/v2/v1) -- kept
    # strict so an arm split still shows.
    stub('ctd', a('ctd'), 'thiscall', 0, 0)
    stub('ctor_cfile', a('ctor_cfile'), 'thiscall', 0, 0)
    stub('dtor_cfile', a('dtor_cfile'), 'thiscall', 0, 0)

    # v1 = m_sDirName (+ v3 = temp in the rebuild arm).
    stub('str_assign', a('str_assign'), 'thiscall', 1, 4)
    # v2 = kt[ni] name char* -- arg computed identically both sides.
    stub('str_assign_ch', a('str_assign_ch'), 'thiscall', 1, 4)

    # temp = v1 + v2: exe callee pops 12 (sret shape), ours cdecl with
    # the caller cleaning 0xc -- declare thiscall/nargs 3 on both sides
    # so the raw lists align; arg_masks[0]=0 kills the ecx artifact
    # (exe lea &temp, ours leftover receiver).
    stub('str_concat', a('str_concat'), 'thiscall', 3,
         12 if orig else 0, masks=[0, None, None, None])

    # controls: directory-list probe (0x50 sentinel), folder add,
    # alias resolve (same polarity both sides), file open.
    stub('getfolder', a('getfolder'), 'thiscall', 1, 4,
         ret=inp.get('gf', 0x40))
    stub('addfolder', a('addfolder'), 'thiscall', 2, 8,
         ret=inp.get('af', 1))
    stub('resolve', a('resolve'), 'thiscall', 2, 8,
         ret=inp.get('res', 1))
    stub('file_open', a('file_open'), 'thiscall', 3, 12,
         masks=[None, 0, None, None],      # v3.pch value is stub-dead
         ret=inp.get('open', 1))
    stub('file_close', a('file_close'), 'thiscall', 0, 0)

    # GetFileTimeData twin; ALWAYS ret 1 -- ours' FALSE arm is the
    # fatal UtilAssert (deliberate divergence, see docstring).  The
    # pch VALUE is stub-dead (inline-init 0x8c1758 vs ours 0) -> mask.
    stub('getstatus', a('getstatus'),
         'stdcall' if orig else 'cdecl', 2, 8 if orig else 0,
         masks=[0, None], ret=1)

    # now: exe sret-shaped (callee pops 4, ret derefed -> tblk), ours
    # inlined iwd2r_time cdecl eax:edx pair -- shape divergence,
    # inline_ok; the time value itself is dead by final state.
    stub('now', a('now'), 'thiscall' if orig else 'cdecl', 1,
         4 if orig else 0, inline=True, ret=tblk)

    # updateattrs: ours' dead push 0 misaligns the raw lists (3 vs 2)
    # and the NOTE marks the deviation deliberate -- inline_ok.
    stub('updateattrs', a('updateattrs'),
         'stdcall' if orig else 'cdecl', 2, 8 if orig else 0,
         inline=True)

    # AddCachedBifEntry(nIndex, &mtime, m_size): receiver, index,
    # &mtime (STACK* both), size (ours zeroes the status -> 0, exe
    # garbage) -> mask the size slot.
    stub('add_entry', a('add_entry'), 'thiscall', 3, 12,
         masks=[None, None, None, 0])
    return m
