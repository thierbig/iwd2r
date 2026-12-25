"""CDimm::WriteFile (exe 0x789090) - write a buffer into a file under the
current directory: BOOL thiscall(CString const& sDirName, CString const&
sFileName, LPVOID lpBuf, DWORD dwSize).  CFile cFile ctor @0x7890CF;
_getcwd(path[MAX_PATH], MAX_PATH) @0x7890E4 (je 0x789126 -> cleanup, xor
eax,eax, ret -- BEFORE operator+); sDirName + sFileName via 0x7FCDFD
@0x7890FC (MSVC reuses the dead sFileName param slot [ebp+0xc] as the
result temp; callee pops, no `add esp`); WriteSetUp(temp, &sResolved)
@0x78910C with `sete bl` @0x78911A; temp CString dtor @0x78911D runs on
BOTH arms; bl==0 -> 0x789126 cleanup path (CFile dtor, 2x CString dtor,
ret 0).  Success @0x789162: EnterCriticalSection(g_pChitin->field_344)
(IAT 0x8472CC; +0x344 literal @0x78916E); GetFileAttributesA @0x789178
(cmp -1 @0x78917E -> je skip; test al,1 @0x789183 -> je skip; and
al,0xfe @0x789187) -> SetFileAttributesA(path, attrs&~READONLY) IAT
0x8470FC; CFile::Open(sResolved, 0x9001, NULL) @0x7891A5 (je 0x7891F0 ->
straight to LeaveCS, bResult stays 0); happy: CFile::Write(lpBuf, dwSize)
@0x7891F3, CFile::Close @0x7891EB... (esi=1 @0x7891AE), LeaveCS IAT
0x8472C8 @0x7891FD, _chdir(saved path) @0x78920A, CFile dtor @0x789219,
CString dtors [ebp-0x14]/[ebp-0x18] @0x789225/0x789234, mov eax,esi ret
0x10 @0x78923C.  Exe epilogue has NO __security_check_cookie call (SEH
frame only); ours (src/CDimm.cpp:2877) ends with one (0x4BB9AB).
ours ?WriteFile@CDimm@@QAEHABVCString@@0PAXI@Z, same arm-for-arm shape:
_getcwd je 0x4BB975, WriteSetUp esi ret, EnterCS(+0x344) @0x4BB8DE,
GetFA wrapper ?GetFileAttributesA@@YAIPBD@Z, SetFA wrapper, Open 0x9001
@0x4BB92C, Write @0x4BB944, Close @0x4BB94F, LeaveCS @0x4BB95F, _chdir
via 0x41389F -> jmp ?iwd2r_chdir@@YAHPBD@Z (0x4BBF30 real body).

Fixture: this = CDimm blob (untouched; ecx passes through to the stubbed
WriteSetUp); four stack args as arg_blocks: sDirName/sFileName CString
refs (4-byte blobs, never dereferenced -- both sides' operator+ and
Open/GetFA/SetFA take the CString buffer pointer, which is garbage on
ours because its CString ctors are stubbed), lpBuf 0x40 blob, dwSize a
'val' block.  g_pChitin -> shared chitin blob 0x10048000, crit arg
compares as chitin+0x344 on both sides.

Waivers (all listing-verified):
1. Every callee stubbed at function level on both sides; the COMPARED
   sequence is _getcwd -> operator+ -> WriteSetUp -> EnterCS ->
   GetFileAttributesA -> [SetFileAttributesA] -> CFile::Open ->
   [CFile::Write -> CFile::Close] -> LeaveCS -> _chdir.
2. Ctor/dtor asymmetry: exe inlines both CString ctors (cookie-preinit
   [ebp-0x18]/[ebp-0x14] from [0x8C1758]) while ours calls
   ??0CString@@QAE@XZ twice; all CFile/CString ctors+dtors are
   inline_ok=True on both sides (dtor ORDER exe==ours on every arm,
   walked by hand; not machine-compared).
3. Internal frame pointers masked to 0: op+ result slot + args (exe
   pushes retbuf/sDirName/sFileName in a different slot order than ours
   -- same 3-arg call, callee-pops vs ours cdecl caller-pops),
   WriteSetUp's temp + out-CString, the CString buffer pointers into
   GetFA/SetFA/Open, path buffers into _getcwd/_chdir, cFile local into
   ctor/dtor/Write/Close ecx.  UNMASKED and therefore semantically
   compared: Open's flags 0x9001 + NULL, Write's lpBuf + dwSize,
   SetFA's attrs&~1 value, _getcwd's MAX_PATH, EnterCS/LeaveCS's
   chitin+0x344, every planted ret, the BOOL return.
4. Ours-only ??0CString@@QAE@XZ and @__security_check_cookie@4
   (keep_eax) inline_ok -- exe has no counterparts (c781E60 precedent).
5. Exe _getcwd/_chdir are static-CRT bodies (0x7E9BF7 first bytes
   566a0ce8 / 0x7E9D2A), ours are the ucrt imports (__imp__getcwd IAT
   slot kind='iat' / __imp___chdir behind the iwd2r_chdir wrapper).
6. A failed write: MFC throws, our CFile::Write does not, so ours asks
   CFile::WriteOk (ours-only, inline_ok).  The exe side's C++ unwind is
   modelled by the one register the catch at 0x7891C9 changes (esi = 0).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CDimm::WriteFile',
    'short': 'CDimm::WriteFile',
    'exe': 0x789090,
    'ours': ('map', '?WriteFile@CDimm@@QAEHABVCString@@0PAXI@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cfctor_orig': 0x7FD58A,   # CFile::CFile()
        'cfctor_ours': ('map', '??0CFile@@QAE@XZ'),
        'getcwd_orig': 0x7E9BF7,   # CRT _getcwd(char*, int), static CRT
        'getcwd_ours': ('map', '__imp__getcwd'),
        'opplus_orig': 0x7FCDFD,   # CString operator+(CString const&,
        'opplus_ours': ('map',     #   CString const&) -- callee pops
            '??H@YA?AVCString@@ABV0@0@Z'),
        'wsetup_orig': 0x789480,   # CDimm::WriteSetUp(CString const&,
        'wsetup_ours': ('map',     #   CString&)
            '?WriteSetUp@CDimm@@QAEHABVCString@@AAV2@@Z'),
        'strdtor_orig': 0x7FCC1A,  # CString::~CString
        'strdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ecs_orig': 0x8472CC,      # EnterCriticalSection IAT slot
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'getfa_orig': 0x8472F0,    # GetFileAttributesA IAT slot
        'getfa_ours': ('map', '?GetFileAttributesA@@YAIPBD@Z'),
        'setfa_orig': 0x8470FC,    # SetFileAttributesA IAT slot
        'setfa_ours': ('map', '?SetFileAttributesA@@YAHPBDI@Z'),
        'cfopen_orig': 0x7FD69C,   # CFile::Open(char*, UINT, void*)
        'cfopen_ours': ('map', '?Open@CFile@@UAEHPBDIPAX@Z'),
        'cfwrite_orig': 0x7FD7F3,  # CFile::Write(void const*, UINT)
        'cfwrite_ours': ('map', '?Write@CFile@@UAEXPBXI@Z'),
        'cfwriteok_ours': ('map', '?WriteOk@CFile@@QAEHXZ'),  # ours-only
        'cfclose_orig': 0x7FD8B7,  # CFile::Close()
        'cfclose_ours': ('map', '?Close@CFile@@UAEXXZ'),
        'lcs_orig': 0x8472C8,      # LeaveCriticalSection IAT slot
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'chdir_orig': 0x7E9D2A,    # CRT _chdir(char const*), static CRT
        'chdir_ours': ('map', '?iwd2r_chdir@@YAHPBD@Z'),
        'cfdtor_orig': 0x7FD5DF,   # CFile::~CFile
        'cfdtor_ours': ('map', '??1CFile@@UAE@XZ'),
        'strctor_ours': ('map', '??0CString@@QAE@XZ'),   # ours-only x2
        'secchk_ours': ('map', '@__security_check_cookie@4'),  # ours-only
    },
    'returns': 'u32',
}

# inp keys: cwd (_getcwd ret), wsetup (WriteSetUp ret), attrs
# (GetFileAttributesA ret, -1 = unavailable), open (CFile::Open ret),
# dwsize (Write byte count).  Defaults drive the full happy path.
SETS = {
    # readonly bit set: SetFileAttributesA strips it (attrs & 0xFE)
    'happy-readonly': dict(attrs=0x21, dwsize=0x40),
    # attrs present, not readonly: no SetFA
    'happy-clean': dict(attrs=0x20, dwsize=0x31),
    # GetFileAttributesA fails (-1): no SetFA, still writes
    'happy-noattrs': dict(attrs=0xFFFFFFFF, dwsize=0x20),
    # pure READONLY attribute byte: strip to 0x00
    'readonly-pure': dict(attrs=0x01, dwsize=0x40),
    # Open fails: no Write/Close, bResult stays FALSE, LeaveCS+_chdir run
    'open-fails': dict(attrs=0x21, open=0, dwsize=0x40),
    # WriteSetUp fails: return FALSE before the critical section
    'wsetup-fails': dict(wsetup=0),
    # _getcwd fails: return FALSE before operator+
    'cwd-fails': dict(cwd=0),
    # the disk is full: Write throws in the exe, WriteOk says no in ours;
    # Close, LeaveCS and _chdir still run and the BOOL is FALSE
    'write-fails': dict(attrs=0x20, dwsize=0x40, full=1),
    # Open fails with no readonly strip: same shape, no SetFA
    'open-fails-clean': dict(attrs=0x20, open=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESI

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sdir = blk_alloc(4)      # CString const& sDirName (never dereferenced)
    sfile = blk_alloc(4)     # CString const& sFileName (never dereferenced)
    lpbuf = blk_alloc(0x40)  # LPVOID lpBuf
    dwsize = blk_alloc(4)    # DWORD dwSize ('val')
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('sdir', sdir, 4, 'ref'), ('sfile', sfile, 4, 'ref'),
                 ('lpbuf', lpbuf, 0x40, 'ref'),
                 ('dwsize', dwsize, 4, 'val')])
    m.uc.mem_write(dwsize, pack('<I', inp.get('dwsize', 0x40)))

    if side == 'ours':
        import layout
        ci = layout.our_offsets(pdb, 'CChitin')
        # exe offset, listing-verified: +0x344 literal @0x78916E
        assert ci['field_344'][0] == 0x344
    chitin = 0x10048000       # pre-mapped band (c789710 pattern)
    m.uc.mem_write(a('gchitin'), pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'orig':
        stub('CFile::CFile', a('cfctor'), 'thiscall', 0, 0, rets=[0],
             inline_ok=True)
        stub('CRT::_getcwd', a('getcwd'), 'cdecl', 2, 0,
             rets=[inp.get('cwd', 1)], arg_masks=[0, None])
        stub('CString::operator+', a('opplus'), 'stdcall', 3, 12,
             rets=[0x20070000], arg_masks=[0, 0, 0])
        stub('CDimm::WriteSetUp', a('wsetup'), 'thiscall', 2, 8,
             rets=[inp.get('wsetup', 1)], arg_masks=[None, 0, 0])
        stub('CString::~CString', a('strdtor'), 'thiscall', 0, 0,
             rets=[0], inline_ok=True)
        stub('ecs', a('ecs'), 'stdcall', 1, 4, kind='iat', rets=[0])
        stub('GetFileAttributesA', a('getfa'), 'stdcall', 1, 4, kind='iat',
             rets=[inp.get('attrs', 0xFFFFFFFF)], arg_masks=[0])
        stub('SetFileAttributesA', a('setfa'), 'stdcall', 2, 8, kind='iat',
             rets=[1], arg_masks=[0, None])
        stub('CFile::Open', a('cfopen'), 'thiscall', 3, 12,
             rets=[inp.get('open', 1)], arg_masks=[0, 0, None, None])
        wspec = dict(name='CFile::Write', kind='code', addr=a('cfwrite'),
                     conv='thiscall', nargs=2, pop=8,
                     arg_masks=[0, None, None])

        def write(mach, raw):
            # The exe's Write throws on a full disk; its catch (0x7891C9)
            # ends with esi = 0 at 0x7891DE and falls into the Close the
            # normal path jumps to, so clearing esi here is that path.
            if inp.get('full'):
                mach.uc.reg_write(UC_X86_REG_ESI, 0)
            return 0, mach._rec_args(wspec, raw)

        wspec['action'] = write
        m.add_stub(wspec)
        stub('CFile::Close', a('cfclose'), 'thiscall', 0, 0, rets=[0],
             arg_masks=[0])
        stub('lcs', a('lcs'), 'stdcall', 1, 4, kind='iat', rets=[0])
        stub('CRT::_chdir', a('chdir'), 'cdecl', 1, 0, rets=[0],
             arg_masks=[0])
        stub('CFile::~CFile', a('cfdtor'), 'thiscall', 0, 0, rets=[0],
             inline_ok=True)
    else:
        stub('CString::CString', a('strctor'), 'thiscall', 0, 0, rets=[0],
             inline_ok=True)
        stub('CFile::CFile', a('cfctor'), 'thiscall', 0, 0, rets=[0],
             inline_ok=True)
        stub('CRT::_getcwd', a('getcwd'), 'cdecl', 2, 0, kind='iat',
             rets=[inp.get('cwd', 1)], arg_masks=[0, None])
        stub('CString::operator+', a('opplus'), 'cdecl', 3, 0,
             rets=[0x20070000], arg_masks=[0, 0, 0])
        stub('CDimm::WriteSetUp', a('wsetup'), 'thiscall', 2, 8,
             rets=[inp.get('wsetup', 1)], arg_masks=[None, 0, 0])
        stub('CString::~CString', a('strdtor'), 'thiscall', 0, 0,
             rets=[0], inline_ok=True)
        stub('ecs', a('ecs'), 'cdecl', 1, 0, rets=[0])
        stub('GetFileAttributesA', a('getfa'), 'cdecl', 1, 0,
             rets=[inp.get('attrs', 0xFFFFFFFF)], arg_masks=[0])
        stub('SetFileAttributesA', a('setfa'), 'cdecl', 2, 0, rets=[1],
             arg_masks=[0, None])
        stub('CFile::Open', a('cfopen'), 'thiscall', 3, 12,
             rets=[inp.get('open', 1)], arg_masks=[0, 0, None, None])
        stub('CFile::Write', a('cfwrite'), 'thiscall', 2, 8, rets=[0],
             arg_masks=[0, None, None])
        stub('CFile::WriteOk', a('cfwriteok'), 'thiscall', 0, 0,
             rets=[0 if inp.get('full') else 1], inline_ok=True)
        stub('CFile::Close', a('cfclose'), 'thiscall', 0, 0, rets=[0],
             arg_masks=[0])
        stub('lcs', a('lcs'), 'cdecl', 1, 0, rets=[0])
        stub('CRT::_chdir', a('chdir'), 'cdecl', 1, 0, rets=[0],
             arg_masks=[0])
        stub('CFile::~CFile', a('cfdtor'), 'thiscall', 0, 0, rets=[0],
             inline_ok=True)
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m
