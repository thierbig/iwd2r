"""Differential emu case: CDimmKeyTable::RescanDirectoryNumberAndName
(exe 0x78B780).

Both sides walk a directory with FindFirstFileA/FindNextFileA and
AddKey every regular file: sPattern = sDirName + "*.*" (CString
concat), per hit the cFileName base up to the LAST dot (min(dot,8)
chars) becomes the CResRef, the extension goes through
CChitin::TranslateType (virtual through g_pChitin) for the key type,
and the directory number is encoded as (~nDirNumber) << 20.
Directory entries (dwFileAttributes & 0x10) skip the scan
(exe 0x78b815..0x78b81f), TranslateType == 0 skips AddKey.

Fixture: every CString primitive is stubbed with synthetic
materialization -- no real CString allocation on either side.  The exe
builds sPattern as temp1 + operator= + dtor (two objects) while ours
NRVOs operator+ into the sPattern slot (one object); real bump-alloc
runs would diverge on bump offsets.  The concat stub writes the
planted sPattern buffer through the sret slot (ret 'arg0'); the exe's
operator= is an init_cstr stub planting the same buffer through ECX;
both dtors are inline_ok no-actions (nothing to free).  TranslateType
is a fake-vtable iat stub: the body does
mov eax,[g_pChitin]; mov edi,[eax+SLOT]; call edi -- exe SLOT +0x48,
ours +0x4C, each side's own vtable layout, each valid for its own
vtable.  AddKey is stubbed on both sides and its resref dwords are
the observable for the strlen/dot-scan/clamp logic (the extension
start pointer itself is a STACK* on both sides, so the dot position
is pinned through the resref length only).  The Find* stubs are
COMPARED and return WIN32_FIND_DATAA blobs through the fd out-param
with cFileName at fd+0x2C, the corrected layout.

Fixed finding (compat/win_types.h): ours' WIN32_FIND_DATAA lacked
dwReserved0/dwReserved1 (sizeof 312 vs the real 320), putting
cFileName at fd+0x24 -- against the real FindFirstFileA ours scanned
the two reserved dwords as the filename, pos stayed 0, the extension
was empty and every AddKey was skipped.  The header now matches the
exe/OS layout; this case is the regression pin.
"""

import struct

CASE = {
    'name': 'CDimmKeyTable::RescanDirectoryNumberAndName',
    'short': 'KeyTable::RescanDirNumberAndName',
    'exe': 0x78B780,
    'ours': 'CDimmKeyTable::RescanDirectoryNumberAndName',
    'convention': 'thiscall',
    'this_class': 'CDimmKeyTable',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'extra': {
        # exe calls Find* through its IAT (stdcall, callee pops); ours
        # calls the platform/fs.cpp cdecl shims (caller pops).
        'fff': 0x8472E8,   # exe IAT FindFirstFileA
        'fff_ours': ('map', '?FindFirstFileA@@YAPAXPBDPAUWIN32_FIND_DATAA@@@Z'),
        'fnf': 0x847274,   # exe IAT FindNextFileA
        'fnf_ours': ('map', '?FindNextFileA@@YAHPAXPAUWIN32_FIND_DATAA@@@Z'),
        'fcls': 0x8472EC,  # exe IAT FindClose
        'fcls_ours': ('map', '?FindClose@@YAHPAX@Z'),
        'addk': 0x78AEF0,  # exe CDimmKeyTable::AddKey
        'addk_ours': ('map', '?AddKey@CDimmKeyTable@@QAEHVCResRef@@GI@Z'),
        'concat': 0x7FCE63,  # exe CString concat helper (sret, cdecl 3)
        'concat_ours': ('map', '??H@YA?AVCString@@ABV0@PBD@Z'),
        'opas': 0x7FCD07,  # exe CString::operator=(const CString&)
        'ctorbd': 0x7FCC88,  # exe CString::CString(const char*)
        'ctorbd_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dtor': 0x7FCC1A,  # exe CString::~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'gchitin': 0x8CF6D8,  # exe g_pChitin
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'memcpy_ours': ('import', 'memcpy'),
    },
    'returns': 'void',
}

HND = 0x1234


def _dwords(name):
    b = name.encode() + b'\0'
    b += b'\0' * (-len(b) % 4)
    return list(struct.unpack('<%dI' % (len(b) // 4), b))


def _blob(name, attrs):
    # WIN32_FIND_DATAA dwords: +0x00 attributes, +0x04..+0x28 the times,
    # sizes and reserved dwords (all zero), +0x2C cFileName.
    return [attrs] + [0] * 10 + _dwords(name)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    orig = side == 'orig'
    files = inp['files']

    # Identical allocation order both sides: the key-table this, the
    # caller's sDirName CString object + buffer, the sPattern buffer the
    # concat stubs materialize, the fake CChitin + its vtable.
    this = blk_alloc(0x24)   # zeroed; only the AddKey stub observes it
    ncell = blk_alloc(4)     # n DWORD, pushed by value
    dir_obj = blk_alloc(4)
    dir_buf = blk_alloc(16)
    spat = blk_alloc(24)
    fake = blk_alloc(0x100)
    vt = fake + 0x10
    slot = vt + (0x48 if orig else 0x4C)  # each side's TranslateType slot

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('n', ncell, 4, 'val'), ('dir', dir_obj, 4, 'ref')])
    uc = m.uc
    uc.mem_write(ncell, struct.pack('<I', inp['n']))
    uc.mem_write(dir_obj, struct.pack('<I', dir_buf))
    uc.mem_write(dir_buf, b'DATA\\0766\0')
    uc.mem_write(spat, b'DATA\\0766\\*.*\0')
    uc.mem_write(a('gchitin'), struct.pack('<I', fake))
    uc.mem_write(fake, struct.pack('<I', vt))  # fake CChitin's vtable ptr

    # TranslateType: fake-vtable iat stub, scripted key type per file.
    m.add_stub({'name': 'CChitin::TranslateType', 'kind': 'iat',
                'addr': slot, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None], 'rets': list(inp['tt'])})

    # Find* -- COMPARED (call/ret/arg lane is the observable for the
    # directory walk).  FindClose only fires at loop end (exe 0x78b8fd);
    # the FindFirstFileA miss path (exe 0x78b80d je 0x78b905) skips it.
    # exe IAT stdcall (callee pops) vs ours' cdecl platform shims
    # (caller pops) -- same record shape, different 'pop'.
    find_conv = 'stdcall' if orig else 'cdecl'
    find_kind = 'iat' if orig else 'code'   # ours' shims are real .text fns
    fffa = {'name': 'FindFirstFileA', 'kind': find_kind, 'addr': a('fff'),
            'conv': find_conv, 'nargs': 2, 'pop': 8 if orig else 0,
            'arg_masks': [None, None],
            'rets': [HND] if files else [0xFFFFFFFF]}
    if files:
        fffa['rets_writes'] = [[(1, _blob(*files[0]))]]
    m.add_stub(fffa)

    fnf = {'name': 'FindNextFileA', 'kind': find_kind, 'addr': a('fnf'),
           'conv': find_conv, 'nargs': 2, 'pop': 8 if orig else 0,
           'arg_masks': [None, None]}
    if files:
        fnf['rets'] = [1] * (len(files) - 1) + [0]
        fnf['rets_writes'] = [[(1, _blob(*f))] for f in files[1:]] + [[]]
    m.add_stub(fnf)

    m.add_stub({'name': 'FindClose', 'kind': find_kind, 'addr': a('fcls'),
                'conv': find_conv, 'nargs': 1, 'pop': 4 if orig else 0,
                'arg_masks': [None], 'rets': [1]})

    # CString primitives -- synthetic on both sides (see module docstring).
    m.add_stub({'name': 'CString::operator+(s, "*.*")', 'kind': 'code',
                'addr': a('concat'), 'conv': 'cdecl', 'nargs': 3,
                'pop': 12, 'arg_masks': [None, None, 0],
                'ret': 'arg0', 'rets_writes': [[(0, [spat])]]})
    m.add_stub({'name': 'CString::CString(const char*)', 'kind': 'code',
                'addr': a('ctorbd'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None], 'ret': 'ecx'})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'inline_ok': True, 'default': {'ret': 0}})
    if orig:
        # exe-only: sPattern = temp1 (operator= plants the same buffer
        # through ECX; the store drops from the write-seq like the inline
        # ctor's own store would).
        m.add_stub({'name': 'CString::operator=(const CString&)',
                    'kind': 'code', 'addr': a('opas'), 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'action': 'init_cstr', 'val': spat})
    else:
        # ours' /GS epilogue check; the exe body only loads the cookie
        # (no security-check call -- grep of the listing).
        m.add_stub({'name': 'secchk', 'kind': 'code', 'addr': a('secchk'),
                    'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'keep_eax': True,
                    'default': {'ret': 0}})
        # ours builds the 8-byte resref with real memcpy (IAT thunk
        # 0x4bcd00 -> jmp [VCRUNTIME140!memcpy], callee-cleanup impossible:
        # `add esp,0xc` at 0x4bcd05 = cdecl); the exe inlines rep
        # movsd/movsb at 0x78b8a8-0x78b8b3 -- inline_ok, stack-local dest.
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': a('memcpy'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'arg_masks': [None, None, None], 'inline_ok': True,
                    'action': 'copy'})

    # AddKey -- COMPARED: the key observable (resref dwords, type, dir
    # encoding).  Stubs the real body on both sides.
    m.add_stub({'name': 'CDimmKeyTable::AddKey', 'kind': 'code',
                'addr': a('addk'), 'conv': 'thiscall', 'nargs': 4,
                'pop': 16, 'arg_masks': [None, None, None, None]})
    return m


SETS = {
    # FindFirstFileA miss: no walk, no close, no keys.
    'no-files': {'n': 3, 'files': (), 'tt': ()},
    # one regular file: AddKey("MONSTER", type 5, dir (~1)<<20).
    'single': {'n': 1, 'files': (('MONSTER.BMP', 0x20),), 'tt': (5,)},
    # directory entries (attr & 0x10) skip the scan; the file still keys.
    'dir-skip': {'n': 2,
                 'files': (('DIRFILE.BMP', 0x10), ('SOUND.WAV', 0x20)),
                 'tt': (13,)},
    # TranslateType == 0 files skip AddKey.
    'type0-skip': {'n': 7, 'files': (('SOUND.WAV', 0x20),), 'tt': (0,)},
    # multi-dot name: the dot-scan finds the LAST dot; resref "AB.C".
    'dotted': {'n': 0, 'files': (('AB.C.BMP', 0x20),), 'tt': (5,)},
    # three files, middle one type 0: two AddKeys, the walk continues.
    'multi3': {'n': 4,
               'files': (('AR1000.ARE', 0x20), ('X.WAV', 0x20),
                         ('MONSTER.BMP', 0x20)),
               'tt': (2, 0, 5)},
}
