"""0x78CAC0 CResCache::DeleteFileFromCache(UINT nIndex) -- clear the
key-table "cached" flag for one entry and delete its file from the
cache directory (skipping the delete when the base name is on the
static never-delete list).

int CResCache::DeleteFileFromCache(UINT nIndex)
thiscall; `ret 4` (1 stack arg); eax = 1 deleted / 0 skipped.

exe 0x78CAC0 (disasm-verified): SEH prolog; locals CString v1 (dir),
v2 (raw name), v3 (resolved), v4 (base name) and CFile; 3 CString
inline-inits from 0x8c1758 + CFile ctor 0x7fd58a run BEFORE the first
guard.  Flow:
  1. guard `cmp [esi],0; je exit` -- m_bInitialized (this+0); eax = 0.
  2. v1 = m_sDirName (this+0x108) via op-eq(CString&) 0x7fcd07.
  3. getfolder: ecx = [0x8cf6d8]g_pChitin + 0x542, push &v1, call
     0x786080 GetGameFolderIndex; `cmp eax,0x50; jne skip-add` (0x50 =
     DIMM_NOT_IN_DIRECTORY_LIST).
  4. only when == 0x50: addfolder 0x782240 AddFolderToGamePaths(&v1,0);
     `test eax; je exit`.
  5. key-table guards: [chitin+0x78E] (bInitialized) test -> exit;
     [ebp+8] nIndex vs [chitin+0x796] m_nResFiles `jae exit`; entries
     base [chitin+0x792].
  6. v2 = kt[ni].nFileNameOffset + entries via op-eq(char*) 0x7fcd57
     (the fixture plants [kt+12*ni+4] = 0x40 -> same blk token both
     sides).
  7. v4 = base name: revfind 0x7fab40 ReverseFind('\\'=0x5c) -> eax;
     `inc eax`; mid 0x7fa93d Mid(nFirst) sret &v4 (callee pops 8);
     find 0x7fd095 Find('.'): the 0 for the later SetAt ch is ALREADY
     on the stack (pushed before find's 0x2e) and find pops only 4 --
     the stale 0 becomes SetAt's ch at 0x7fd114 SetAt(find_ret, 0)
     (callee pops 8) which NUL-truncates v4 at the dot.
  8. static delete-list loop: count = [0x8fb92c] (int, signed jle
     against the cursor), cells [esi*4+0x8fb90c] (CString[]); strcmp
     0x7e7a54 (plain CRT strcmp, cdecl `add esp,8`) v4 vs cell;
     `test eax; je found-exit` (eax = 0, name is on the never-delete
     list) else `inc esi; jmp`.
  9. temp = v1 + v2: concat 0x7fcdfd, sret lands in the REUSED param
     slot [ebp+8] (3 pushes, callee pops 12).
 10. resolve: ecx = chitin+0x1916 (lAliases), push &v3, push &temp,
     call 0x781ac0 AliasList_ResolveFolderPath (callee pops 8);
     `test eax; jne resolved` (NONZERO = resolved, skip rebuild).
 11. dtor temp 0x7fcc1a.
 12. rebuild arm (eax == 0): concat again, v3 = temp2 via 0x7fcd07,
     dtor temp2.
 13. open: push 0, push 0x20, push v3.pch, ecx = &cFile, call 0x7fd69c
     CFile::Open (callee pops 12); `test eax; je found-exit`.
 14. found-exit 0x7cd2f0-ish: eax = 0, dtor v4, SKIP the flag clear --
     otherwise: close 0x7fd8b7; remove: push v3.pch, call 0x7fd9c8
     (DeleteFile wrapper, stdcall callee pops 4); flag clear
     re-checks [chitin+0x78E]/[ebp+8] vs [chitin+0x796]/[chitin+0x792]
     then `and word [entries+12*ni+0xA], 0xfdff` (clears the kt
     "cached" bit); eax = 1, dtor v4.
exit (both arms): CFile dtor 0x7fd5df, CString dtors v3/v2/v1, ret 4.
The guard exits jump PAST the v4 dtor (4 dtors), the found-exit runs 5.

ours ?DeleteFileFromCache@CResCache@@QAEHI@Z 0x6ed610 (disasm-verified
0x6ed610-0x6ed861): same flow call-for-call, same exit taxonomy.  Four
divergences, all absorbed:
- locals: ours calls the CString default ctor ??0CString@@QAE@XZ three
  times (0x6ed63a/0x6ed63f/0x6ed64c via ILT -> 0x906670) where exe
  inline-inits from 0x8c1758 -- ours-only stub 'str_ctor' inline_ok
  (Task 202 empty-literal precedent; no CStringData planted either
  side so the ctor must not run).
- find/SetAt shape: exe schedules SetAt's ch (a 0) BEFORE find and
  pops only find's own arg (raw 2-arg call, then SetAt 0x7fd114 pops
  the stale 0); ours compiles Find(ch) directly (1 arg) and INLINES
  SetAt as `mov ecx,[v4]; xor esi,esi; mov byte [eax+ecx],0`
  (0x6ed720-25) -- a REAL deref-store of [v4]+find_ret.  'find' is
  stubbed inline_ok on BOTH sides (raw 2-vs-1); exe-only 'setat'
  inline_ok.  The ours-side inline store is made harmless AND
  invisible by planting [v4] = LIST_SCRATCH (the machine's stack
  scratch below the frame): the byte store lands in the stack lane,
  which the verdict drops, and it stores 0 over 0 so nothing faults.
  The mid stub plants [v4] with rets_writes [[(0, [(LIST_SCRATCH,4)])]]
  on both sides -- the write goes THROUGH the sret pointer into the
  v4 cell (stack lane, dropped symmetric).
- strcmp spelling: exe calls plain CRT strcmp 0x7e7a54 (cdecl); ours
  calls the compat helper ?CStringCompare@@YAHPBD0@Z 0x906c50 (cdecl
  char*,char*).  One stub name 'strcmp' with per-side addresses; args
  compare HONESTLY (arg0 = the planted list-cell blk, arg1 = [v4] =
  LIST_SCRATCH, same tokens both sides, no mask) so the loop-vs-exit
  flip is proven by the scripted ret.
- remove: exe 0x7fd9c8 stdcall wrapper (callee pops 4) vs ours
  ?Remove@CFile@@SAXPBD@Z 0x908e20 STATIC VOID cdecl (`add esp,4` at
  0x6ed7f4).  Per-side conv/pop; the pch VALUE is stub-dead (exe
  inline-init 0x8c176c vs ours 0) -> arg_masks[0] = 0, same as
  file_open's pch slot; ret scripted 1 both sides (ours' eax is dead
  -- esi carries the result).
- concat: exe callee pops 12 (sret shape) vs ours free
  ??H@YA?AVCString@@ABV0@0@Z cdecl `add esp,0xc` -- declared
  thiscall/nargs 3 on BOTH sides so the raw lists align (4 slots);
  arg_masks[0]=0 kills the ecx artifact (exe lea &temp, ours leftover
  receiver).  The sret slot is the REUSED param cell [ebp+8] on both
  sides (ours' second concat too), so the sret STACK* tokens match.

Stub policy: every callee recorded on BOTH sides under one name,
plain default ret 0 except the controls ('getfolder' 0x50-vs-other,
'addfolder' 1-vs-0, 'resolve' 1-vs-0 [same polarity: nonzero =
resolved], 'file_open' 1-vs-0, 'revfind' 4 vs -1, 'strcmp' -1 vs 0)
and 'remove' ret 1.  vptr_norm per c78c130.  No UtilAssert stub: no
path here reaches one (the fatal-assert divergence of AccessFileInCache
is a GetStatus lane this function does not have).

Fixtures: this = CResCache blob (m_bInitialized +0x0, m_sDirName +0x108
planted 0 -- the op-eq stubs never deref it); g_pChitin ('map' pair)
-> fixed band 0x10048000 with keyTable bInitialized +0x78E, m_nResFiles
+0x796 = 8, entries base +0x792 = kt blk; kt[12*i+4] = 0x40 (name
offset, -> same blk+0x40 token both sides), kt[12*i+0xA] = 0xFFFF so
the flag-clear AND is a visible kept write on the delete path.  The
static never-delete list: exe literals 0x8fb92c (int count) and
0x8fb90c (CString[] cells) vs OURS PRESERVED SYMBOLS
('map','?dword_8FB92C@CResCache@@2HA') and
('map','?stru_8FB90C@CResCache@@2PAVCString@@A') -- both zero in the
file images, planted here (count = inp['count'], cell 0 = a plain heap
blk so strcmp's arg0 token matches).  nIndex is the single stack arg
('ni', val).  No 'entries-null' set: the name build at step 6
dereferences entries UNCONDITIONALLY (only the flag-clear re-checks
it), so entries = 0 faults on both sides identically -- nothing to
learn.

Sets (11): deleted (full path, resolve ok, 1 list entry, no match),
resolve-rebuild (rebuild arm), loop-nomatch2 (count = 2, two strcmp
calls), loop-match (strcmp ret 0 -> found-exit eax = 0, no
open/remove/clear), open-fail (exit after the resolve chain), no-
backslash (revfind -1 -> Mid(0) arg instead of 5), in-list (getfolder
!= 0x50, addfolder skipped), kt-uninit, idx-oob (ni = 8 = m_nResFiles,
exits before the name build), addfolder-fail, uninit-cache (exit at
the first guard, g_pChitin unread).

Precedents: c78c130 (CResCache this blob + g_pChitin band + key-table
plant + the same ctor/concat/dir-list stub pairs), c41dfe0 (sret/
rets_writes idioms), c4269c0 (store_arg write-through).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCache::DeleteFileFromCache',
    'short': 'DeleteFileFromCache: clear kt flag, delete unless listed',
    'exe': 0x78CAC0,
    'ours': ('map', '?DeleteFileFromCache@CResCache@@QAEHI@Z'),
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
        'cnt_orig': 0x8FB92C,          # static never-delete count
        'cnt_ours': ('map', '?dword_8FB92C@CResCache@@2HA'),
        'arr_orig': 0x8FB90C,          # static never-delete CString[]
        'arr_ours': ('map', '?stru_8FB90C@CResCache@@2PAVCString@@A'),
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
        'getfolder_orig': 0x786080,    # GetGameFolderIndex
        'getfolder_ours': ('map',
                           '?FindDirectoryInDirectoryList@CDimm@@'
                           'QAEHABVCString@@@Z'),
        'addfolder_orig': 0x782240,    # AddFolderToGamePaths
        'addfolder_ours': ('map',
                           '?AddToDirectoryList@CDimm@@'
                           'QAEHABVCString@@H@Z'),
        'revfind_orig': 0x7FAB40,      # ReverseFind(char)
        'revfind_ours': ('map', '?ReverseFind@CString@@QBEHD@Z'),
        'mid_orig': 0x7FA93D,          # Mid(int) sret
        'mid_ours': ('map', '?Mid@CString@@QBE?AV1@H@Z'),
        'find_orig': 0x7FD095,         # Find(char) -- stale-0 raw shape
        'find_ours': ('map', '?Find@CString@@QBEHD@Z'),
        'setat_orig': 0x7FD114,        # SetAt(int, char) -- exe-only
        'setat_ours': ('map', '?SetAt@CString@@QAEXHD@Z'),
        'strcmp_orig': 0x7E7A54,       # plain CRT strcmp
        'strcmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'str_concat_orig': 0x7FCDFD,   # CString_Concat (callee pops 12)
        'str_concat_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'resolve_orig': 0x781AC0,      # AliasList_ResolveFolderPath
        'resolve_ours': ('map',
                         '?ResolveFileName@CAliasList@@'
                         'QAEHABVCString@@AAV2@@Z'),
        'file_open_orig': 0x7FD69C,
        'file_open_ours': ('map', '?Open@CFile@@UAEHPBDIPAX@Z'),
        'file_close_orig': 0x7FD8B7,
        'file_close_ours': ('map', '?Close@CFile@@UAEXXZ'),
        'remove_orig': 0x7FD9C8,       # DeleteFile wrapper (stdcall)
        'remove_ours': ('map', '?Remove@CFile@@SAXPBD@Z'),
    },
    'returns': 'u32',
}

# binit0: CResCache::m_bInitialized (this+0).  ktinit: chitin+0x78E.
# ni: the nIndex param (m_nResFiles is 8 in every set).  count: the
# static never-delete list length.  gf/af/res/open/rf/sc: the control
# stub rets.
SETS = {
    'deleted': dict(binit0=1, ktinit=1, ni=3, count=1, gf=0x50, af=1,
                    res=1, open=1, rf=4, sc=-1),
    'resolve-rebuild': dict(binit0=1, ktinit=1, ni=3, count=1, gf=0x50,
                            af=1, res=0, open=1, rf=4, sc=-1),
    'loop-nomatch2': dict(binit0=1, ktinit=1, ni=3, count=2, gf=0x50,
                          af=1, res=1, open=1, rf=4, sc=-1),
    'loop-match': dict(binit0=1, ktinit=1, ni=3, count=1, gf=0x50, af=1,
                       res=1, open=1, rf=4, sc=0),
    'open-fail': dict(binit0=1, ktinit=1, ni=3, count=1, gf=0x50, af=1,
                      res=0, open=0, rf=4, sc=-1),
    'no-backslash': dict(binit0=1, ktinit=1, ni=3, count=1, gf=0x50,
                         af=1, res=1, open=1, rf=-1, sc=-1),
    'in-list': dict(binit0=1, ktinit=1, ni=3, count=1, gf=0x40, af=1,
                    res=1, open=1, rf=4, sc=-1),
    'kt-uninit': dict(binit0=1, ktinit=0, ni=3, count=1, gf=0x50, af=1),
    'idx-oob': dict(binit0=1, ktinit=1, ni=8, count=1, gf=0x50, af=1),
    'addfolder-fail': dict(binit0=1, ktinit=1, ni=3, count=1, gf=0x50,
                           af=0),
    'uninit-cache': dict(binit0=0, ni=3, count=1),
}

CHITIN = 0x10048000             # fixed pre-mapped band (c78a900)
M_NRESFILES = 8
FNAME_OFF = 0x40                # kt[ni].nFileNameOffset
KT_FLAGS = 0xFFFF               # pre-planted "cached" bits, cleared to
                                # 0xFDFF by the AND on the delete path


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, LIST_SCRATCH, Machine,
                         blk_alloc)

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
    # never deref it), everything else 0.
    m.uc.mem_write(this + 0x0, pack('<I', inp['binit0']))
    m.uc.mem_write(this + 0x108, pack('<I', 0))

    # strcmp arg0: the never-delete list cell content -- a plain heap
    # blk so the raw arg token matches both sides.
    nameb = blk_alloc(4)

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
            m.uc.mem_write(kt + 12 * i + 0xA, pack('<H', KT_FLAGS))
    else:
        # exit happens at the m_bInitialized guard; g_pChitin unread.
        m.uc.mem_write(a('gchitin'), pack('<I', 0))

    # static never-delete list (both sides zero in the file images).
    m.uc.mem_write(a('cnt'), pack('<i', inp['count']))
    m.uc.mem_write(a('arr'), pack('<I', nameb))

    def stub(name, addr, conv, nargs, pop, masks=None, inline=False,
             ret=0, rets_writes=None):
        d = {'name': name, 'addr': addr, 'conv': conv, 'nargs': nargs,
             'pop': pop, 'default': {'ret': ret}, 'inline_ok': inline}
        if masks:
            d['arg_masks'] = masks
        if rets_writes:
            d['rets_writes'] = rets_writes   # spec top level, not default
        m.add_stub(d)

    # ours-only: three CString default ctors where exe inline-inits
    # from 0x8c1758 (Task 202 empty-literal precedent) -- dropped.
    if not orig:
        stub('str_ctor', a('str_ctor'), 'thiscall', 0, 0, inline=True)

    # dtors: counts match per arm (temp [+ temp2] + v3/v2/v1 [+ v4])
    # -- kept strict so an arm split still shows.
    stub('ctd', a('ctd'), 'thiscall', 0, 0)
    stub('ctor_cfile', a('ctor_cfile'), 'thiscall', 0, 0)
    stub('dtor_cfile', a('dtor_cfile'), 'thiscall', 0, 0)

    # v1 = m_sDirName (+ v3 = temp2 in the rebuild arm).
    stub('str_assign', a('str_assign'), 'thiscall', 1, 4)
    # v2 = kt[ni] name char* -- arg computed identically both sides.
    stub('str_assign_ch', a('str_assign_ch'), 'thiscall', 1, 4)

    # controls: directory-list probe (0x50 sentinel), folder add.
    stub('getfolder', a('getfolder'), 'thiscall', 1, 4,
         ret=inp.get('gf', 0x50))
    stub('addfolder', a('addfolder'), 'thiscall', 2, 8,
         ret=inp.get('af', 1))

    # v4 = base name: revfind drives Mid's nFirst (eax+1) and find's
    # ret drives ours' inline SetAt store address (eax) -- scripted,
    # so the 'no-backslash' set flips a real recorded arg.
    stub('revfind', a('revfind'), 'thiscall', 1, 4,
         ret=inp.get('rf', 4))

    # mid: sret slot 0 -- rets_writes plants [v4] = LIST_SCRATCH
    # (through the sret pointer, stack lane, dropped symmetric); ours'
    # inline SetAt then stores its 0 byte into the dropped lane.
    stub('mid', a('mid'), 'thiscall', 2, 8,
         rets_writes=[[(0, [(LIST_SCRATCH, 4)])]])

    # find: exe raw 2 (scheduled stale 0), ours 1 -- inline_ok both.
    # ret 4 = the dot index on both sides.
    stub('find', a('find'), 'thiscall', 2 if orig else 1, 4,
         inline=True, ret=4)
    # setat: exe-only call (ours inlines the store) -- dropped.
    if orig:
        stub('setat', a('setat'), 'thiscall', 2, 8, inline=True)

    # never-delete loop: exe CRT strcmp vs ours CStringCompare (one
    # name, per-side addrs); args compare honestly, ret drives the
    # found-exit flip.
    stub('strcmp', a('strcmp'), 'cdecl', 2, 0, ret=inp.get('sc', -1))

    # temp = v1 + v2: exe callee pops 12 (sret shape), ours cdecl with
    # the caller cleaning 0xc -- thiscall/nargs 3 on both sides so the
    # raw lists align; arg_masks[0]=0 kills the ecx artifact.
    stub('str_concat', a('str_concat'), 'thiscall', 3,
         12 if orig else 0, masks=[0, None, None, None])

    # controls: alias resolve (nonzero = resolved), file open.
    stub('resolve', a('resolve'), 'thiscall', 2, 8,
         ret=inp.get('res', 1))
    stub('file_open', a('file_open'), 'thiscall', 3, 12,
         masks=[None, 0, None, None],      # v3.pch value is stub-dead
         ret=inp.get('open', 1))
    stub('file_close', a('file_close'), 'thiscall', 0, 0)

    # remove: exe stdcall wrapper (callee pops 4) vs ours static void
    # CFile::Remove (caller cleans 4); pch stub-dead -> mask.
    stub('remove', a('remove'), 'stdcall' if orig else 'cdecl', 1,
         4 if orig else 0, masks=[0], ret=1)
    return m
