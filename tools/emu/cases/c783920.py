"""CDimm::CreateKeyTable (exe 0x783920) - BOOL thiscall(): loads
KEY\\key.ini into the CDimmKeyTable at this+0x24C.  GetKeyFileName
vcall through [g_pChitin] vtable slot +0xA4 feeds CFile::Open; ret 0
-> bInit(0x24C)=0, common tail (2x CString dtor, CFile dtor, ret 0).
Header Read (0x18) into stack; bad magic / bad version / zero counts
all hit the same tail.  Success: __ftol(nKeys/-0.85) then
BuildNewTable(0x400-ftol) - ret != 1 -> bInit=0, NO DestroyTable,
ret 0.  FT malloc(iStack_10-iStack_14 = 0x30) -> +0x250; NULL ->
bInit=0 + 0x254=0, DestroyTable, ret 0.  Seek(ftOff) + Read(FT,
0x30), adjust loop entry+4 -= ftOff stride 0xC over nResFiles;
m_nResFiles(0xE2) = kt+0x254.  PP malloc(nResFiles*4) -> +0xEC; NULL
-> free(FT), 0xE2=0, 0x254=0, bInit=0, DestroyTable, ret 0.  Per dir
entry: operator_new(0x3A) + exe-inlined CResFile init (vtable store,
zeros, CFile_Construct, nIndex=+0x10), pp[i]=obj.  Seek(keyOff),
per key: Read(stack, 0xE), CResRef::operator= (REAL, un-stubbed),
AddKey(by-value CResRef, nType WORD, nID).  Dir loop: GetDir(0)
prime, body GetDir(i) ret==1 -> Rescan(i), dtor, i++, GetDir(i) loop
back; exit -> bInit=1, Close, CString("") + RefreshStatus, ret 1.
ours ?CreateKeyTable@CDimm@@QAEHXZ src/CDimm.cpp:341, arm-for-arm.

Fixture: this = CDimm blob in the COMPARED blk band (kt fields
0x24C..0x264 observed in final state); g_pChitin cell planted both
sides -> chitin band, vtable plant at chitin+0x1000 slot 0xA4 -> per
side GetKeyFileName stub (exe lands on a synthetic blk page: the exe
target is a vcall, ours the real map address).  All file I/O stubbed
on BOTH sides (exe real addresses / ours map+import symbols); the
header, file table and key entries are planted THROUGH the Read
rets_writes mechanism (slot 0 = buf), so the traced code parses
per-side identical bytes from its own stack/heap.  FT/PP/new blocks
are preseed_heap bands (tracked in final state: the FT adjust loop's
-0x2C and pp[i]=obj writes are real stores).  CResRef::operator=
runs REAL on both sides so AddKey's by-value CResRef args carry the
planted key bytes and the copy is exercised.  __ftol is exe-only
(ours converts inline): inline_ok with a computed ret so
BuildNewTable's arg (0x400-ftol, raw-compared) still proves the
-divsd/ftol value per set.

Waivers:
1. CFile ctor/dtor, CString ctor/dtor and ours' CString default ctor
   + CResFile ctor: inline_ok on both sides (exe calls CFile_Construct
   nResFiles+1 times via its inlined CResFile init vs ours 1; ours
   default-ctors + dtors loop CStrings the exe builds inline from its
   EMPTY_PCH literal).  They write nothing observable; the exe's
   inline literal/vtable stores are normalized by CASE vptr_norm.
2. operator new size masked (exe sizeof(CResFile)=0x3A per the
   decompile; ours' padded size may differ); malloc/free size/ptr
   args raw-compared (0x30, 8, FT).
3. Open buffer arg masked (per-side stack WIN32 find data); filename
   (GetKeyFileName ret), flags and receiver raw.  Read buf masked
   (planted through rets_writes instead); length raw.
4. GetDir/Rescan/RefreshStatus CString& args masked (per-side stack);
   dir index and receivers raw.  RefreshStatus receiver is the
   unplanted g_pResCache cell: 0 == 0 both sides.
"""
import struct

CASE = {
    'name': 'CDimm::CreateKeyTable',
    'short': 'CDimm::CreateKeyTable',
    'exe': 0x783920,
    'ours': ('map', '?CreateKeyTable@CDimm@@QAEHXZ'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getkeyfile_ours': ('map', '?GetKeyFileName@CChitin@@UAEPBDXZ'),
        'open_orig': 0x7FD69C,   # CFile::Open(thiscall 3)
        'open_ours': ('map', '?Open@CFile@@UAEHPBDIPAX@Z'),
        'read_orig': 0x7FD7B9,   # CFile::Read(thiscall 2)
        'read_ours': ('map', '?Read@CFile@@UAEIPAXI@Z'),
        'seek_orig': 0x7FD83E,   # CFile::Seek(thiscall 2)
        'seek_ours': ('map', '?Seek@CFile@@UAEHHI@Z'),
        'close_orig': 0x7FD8B7,  # CFile::Close(thiscall 0)
        'close_ours': ('map', '?Close@CFile@@UAEXXZ'),
        'cfilector_orig': 0x7FD58A,  # CFile::CFile
        'cfilector_ours': ('map', '??0CFile@@QAE@XZ'),
        'cfiledtor_orig': 0x7FD5DF,  # CFile::~CFile
        'cfiledtor_ours': ('map', '??1CFile@@UAE@XZ'),
        'bnt_orig': 0x78B0C0,    # CDimmKeyTable::BuildNewTable(int)
        'bnt_ours': ('map', '?BuildNewTable@CDimmKeyTable@@QAEHH@Z'),
        'dtab_orig': 0x78B190,   # CDimmKeyTable::DestroyTable()
        'dtab_ours': ('map', '?DestroyTable@CDimmKeyTable@@QAEXPAVCDimm@@@Z'),
        'addkey_orig': 0x78AEF0,  # CDimmKeyTable::AddKey(CResRef,G,I)
        'addkey_ours': ('map', '?AddKey@CDimmKeyTable@@QAEHVCResRef@@GI@Z'),
        'getdir_orig': 0x786290,  # CDimm::GetElementInDirectoryList
        'getdir_ours': ('map',
                        '?GetElementInDirectoryList@CDimm@@QAEHHAAVCString@@@Z'),
        'rescan_orig': 0x78B780,  # CDimmKeyTable::RescanDirectory..
        'rescan_ours': ('map',
                        '?RescanDirectoryNumberAndName@CDimmKeyTable@@'
                        'QAEXHABVCString@@@Z'),
        'refresh_orig': 0x78D090,  # CResCache::RefreshStatus(CString&)
        'refresh_ours': ('map', '?RefreshStatus@CResCache@@QAEHABVCString@@@Z'),
        'malloc_orig': 0x7E9772,   # _malloc thunk (cdecl 1)
        'malloc_ours': ('import', 'malloc'),
        'free_orig': 0x7E9689,     # _free thunk (cdecl 1)
        'free_ours': ('import', 'free'),
        'new_orig': 0x7FC95B,      # operator new (cdecl 1)
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'csctor_orig': 0x7FCC88,   # CString_Construct thiscall 1
        'csctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'csdtor_orig': 0x7FCC1A,   # CString_Destruct thiscall 0
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'csdef_ours': ('map', '??0CString@@QAE@XZ'),
        'resfilector_ours': ('map', '??0CResFile@@QAE@XZ'),
        'ftol_orig': 0x7E812C,     # __ftol (exe only)
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'u32',
}

# fail_at drives how far the run gets: 'open' (Open ret 0), 'magic' /
# 'version' / 'counts' (header checks), 'bnt' (BuildNewTable ret 0),
# 'ft' (FT malloc ret 0), 'pp' (PP malloc ret 0).  No fail_at = full
# success path.  hdr spells the exact 0x18 header the Read stub
# plants; keys = the (nType, nID) pairs planted as 0xE-byte entries.
SETS = {
    # full success, 3 dirs each holding the file (Rescan after each),
    # loop ends on GetDir(3)=0; bInit=1, Close, RefreshStatus
    'ok': dict(dirs=[1, 1, 1, 1, 1, 1, 0]),
    # inner GetDir fails twice -> Rescan NEVER called, loop exits
    'ok-flip': dict(dirs=[1, 0, 1, 0]),
    # nKeys=1: ftol=-1 -> BuildNewTable(0x401), one AddKey, 3 Reads
    'one-key': dict(nk=1, dirs=[1, 1, 1, 1, 0], keys=[(1, 0x100)]),
    # Open fails: bInit=0, no Reads, common tail
    'open-fail': dict(fail_at='open'),
    # header dword0 != 'KEY ' -> common tail
    'bad-magic': dict(fail_at='magic',
                      hdr=[0x2059454A, 0x20203156, 2, 3, 0x2C, 0x5C]),
    # header dword1 != 'V1 ' -> common tail
    'bad-version': dict(fail_at='version',
                        hdr=[0x2059454B, 0x20203157, 2, 3, 0x2C, 0x5C]),
    # nResFiles=0 and nKeys=0 -> common tail
    'zero-counts': dict(fail_at='counts', nr=0, nk=0),
    # BuildNewTable returns 0: bInit=0, NO DestroyTable, ret 0
    'bnt-fail': dict(fail_at='bnt', bnt=0),
    # FT malloc returns NULL: bInit=0, 0x254=0, DestroyTable, ret 0
    'ft-null': dict(fail_at='ft'),
    # PP malloc returns NULL: free(FT), zeros, DestroyTable, ret 0
    'pp-null': dict(fail_at='pp'),
}

RR_DW = [0x11223344, 0x55667788]   # CResRef body planted per key entry


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    page = blk_alloc(0x100)    # synthetic exe landing page (vtable slot)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    chitin = blk_alloc(0x1100)
    vt = chitin + 0x1000
    tgt = a('getkeyfile') if side == 'ours' else page
    m.uc.mem_write(a('gchitin'), pack('<I', chitin))
    m.uc.mem_write(chitin, pack('<I', vt))
    m.uc.mem_write(vt + 0xA4, pack('<I', tgt))

    ft = m.preseed_heap(0x30, bytes(0x30), 0)
    pp = m.preseed_heap(8, bytes(8), 0)
    new0 = m.preseed_heap(0x40, bytes(0x40), 0)
    new1 = m.preseed_heap(0x40, bytes(0x40), 0)

    nr, nk = inp.get('nr', 2), inp.get('nk', 3)
    fto = int(nk / -0.85)               # __ftol result: -3 for 3, -1 for 1
    hdr = inp.get('hdr') or [0x2059454B, 0x20203156, nr, nk, 0x2C, 0x5C]
    keys = inp.get('keys', [(1, 0x100), (2, 0x200), (0x8002, 0x300)])
    fa = inp.get('fail_at')

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # --- per-set scripted rets ---
    kw_open = {'rets': [0 if fa == 'open' else 1]}
    reads = []
    if fa != 'open':
        reads.append((0x18, [(0, hdr)]))
    if fa in ('pp', None):
        # Two 12-byte entries, then two bounded, NUL-terminated names.
        names = struct.unpack('<6I', b'data\\a.bif\0\0data\\b.bif\0\0')
        reads.append((0x30, [(0, [0, 0x44, 11, 0, 0x50, 11, *names])]))
        if fa is None:
            reads += [(0xE, [(0, RR_DW + [(t, 2), i])]) for t, i in keys]
    kw_read = {'rets': [r for r, _ in reads],
               'rets_writes': [w for _, w in reads]} if reads else {}
    kw_bnt = ({'rets': [inp.get('bnt', 1)]}
              if fa in ('bnt', 'ft', 'pp', None) else {})
    kw_dirs = ({'rets': list(inp['dirs'])} if fa is None else {})
    if fa in ('ft', 'pp', None):
        kw_malloc = {'rets': [0 if fa == 'ft' else ft,
                              0 if fa == 'pp' else pp]}
    else:
        kw_malloc = {}
    kw_new = ({'rets': [new0, new1]} if fa is None and nr else {})
    # ours' CResFile ctor returns the object its caller stores (MSVC ctor
    # -> eax); mirror the operator new rets so pp[i] gets the planted block
    kw_res = ({'rets': [new0, new1]} if fa is None and nr else {})

    # --- compared calls: the file I/O and table build ---
    stub('CFile::Open', a('open'), 'thiscall', 3, 12,
         arg_masks=[None, None, None, 0], **kw_open)
    stub('CFile::Read', a('read'), 'thiscall', 2, 8,
         arg_masks=[None, 0, None], default={'ret': 0}, **kw_read)
    stub('CFile::Seek', a('seek'), 'thiscall', 2, 8,
         arg_masks=[None, None, None], default={'ret': 0})
    stub('CFile::Close', a('close'), 'thiscall', 0, 0,
         arg_masks=[None], default={'ret': 0})
    stub('GetKeyFileName', tgt, 'thiscall', 0, 0,
         arg_masks=[None], default={'ret': 0x20000000})
    stub('BuildNewTable', a('bnt'), 'thiscall', 1, 4,
         arg_masks=[None, None], default={'ret': 0}, **kw_bnt)
    # both sides: 1 stack arg, callee pops 4 (exe pushes the kt `this`;
    # ours pushes the owning CDimm* -> arg1 ignored, kt receiver compared)
    stub('DestroyTable', a('dtab'), 'thiscall', 1, 4,
         arg_masks=[None, 0], default={'ret': 0})
    stub('AddKey', a('addkey'), 'thiscall', 4, 16,
         arg_masks=[None, None, None, 0xFFFF, None], default={'ret': 0})
    stub('GetElementInDirectoryList', a('getdir'), 'thiscall', 2, 8,
         arg_masks=[None, None, 0], default={'ret': 0}, **kw_dirs)
    stub('RescanDirectoryNumberAndName', a('rescan'), 'thiscall', 2, 8,
         arg_masks=[None, None, 0], default={'ret': 0})
    stub('CResCache::RefreshStatus', a('refresh'), 'thiscall', 1, 4,
         arg_masks=[None, 0], default={'ret': 0})
    stub('_malloc', a('malloc'), 'cdecl', 1, 0,
         kind='iat' if side == 'ours' else 'code',
         arg_masks=[0xFFFFFFFF], default={'ret': 0}, **kw_malloc)
    stub('_free', a('free'), 'cdecl', 1, 0,
         kind='iat' if side == 'ours' else 'code',
         arg_masks=[None], default={'ret': 0})
    stub('operator new', a('new'), 'cdecl', 1, 0,
         arg_masks=[0], default={'ret': 0}, **kw_new)

    # --- shape differs: inline_ok, write nothing observable ---
    stub('CFile ctor', a('cfilector'), 'thiscall', 0, 0,
         inline_ok=True, default={'ret': 0})
    stub('CFile dtor', a('cfiledtor'), 'thiscall', 0, 0,
         inline_ok=True, default={'ret': 0})
    stub('CString ctor', a('csctor'), 'thiscall', 1, 4,
         inline_ok=True, default={'ret': 0})
    stub('CString dtor', a('csdtor'), 'thiscall', 0, 0,
         inline_ok=True, default={'ret': 0})
    stub('__ftol', addrs['ftol_orig'], 'cdecl', 0, 0,
         inline_ok=True, default={'ret': fto})
    if side == 'ours':
        stub('CString default ctor', a('csdef'), 'thiscall', 0, 0,
             inline_ok=True, default={'ret': 0})
        stub('CResFile ctor', a('resfilector'), 'thiscall', 0, 0,
             inline_ok=True, default={'ret': 0}, **kw_res)
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m
