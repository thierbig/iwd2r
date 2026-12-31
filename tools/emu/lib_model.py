"""Working models of the library helpers a case steps over: CString, CFile,
CFileFind, the Win32 find/delete calls, the CRT string compares, operator
new/delete and CUtil::Uncompress.

The exe's MFC/CRT bodies and our compat/ classes are different code with one
contract, so a case that drives file or string code stubs them on both sides.
Stubs that only return canned values leave the result unchecked: which path was
opened, what was read into which buffer.  These stubs do the work instead, on a
small file system held in Python, and record every effect by CONTENT
(`Open("T\\\\a.are", 0x9011)`), never by address.  Pure helpers (concatenation,
compares, construction) are not recorded: what they compute shows up in the
effects that use it, and the two sides are free to call them differently.

Strings: a CString is one pointer to its characters in both builds, with a
12-byte header {refs, length, alloc} in front.  The model always copies, like
compat/mfc_string.cpp; the exe shares buffers and unshares them on the first
write, which reads the same.

Use:

    CASE['extra'] = {**lib_model.extra('cstring', 'cfile'), ...}
    lib = lib_model.Lib(m, side, addrs, files={'T\\\\a': b'..'})
"""
import ctypes
import re
import struct
import zlib

ARENA_LO, ARENA_SZ = 0x13000000, 0x00100000
BIG_LO, BIG_SZ = 0x14000000, 0x00200000
FRAME_BLOCKS = 0x10000000 + 0x1000          # bottom of machine.py's stack

# exe vtable of CFile (stored by its constructor 0x7FD58A)
EXE_CFILE_VTBL = 0x85FADC

T, S, C = 'thiscall', 'stdcall', 'cdecl'

# name: (group, (exe address, convention, args), (our symbol, convention, args))
# args counts stack arguments, the sret slot included.  An exe address given as
# ('iat', slot) is an import cell; ('vt', offset) a slot of the CFile vtable.
HELPERS = {
    # --- CString ---
    's_ctor': ('cstring', None, ('??0CString@@QAE@XZ', T, 0)),
    's_ctor_lit': ('cstring', (0x7FCC88, T, 1), ('??0CString@@QAE@PBD@Z', T, 1)),
    's_ctor_copy': ('cstring', (0x7FC98F, T, 1), ('??0CString@@QAE@ABV0@@Z', T, 1)),
    's_dtor': ('cstring', (0x7FCC1A, T, 0), ('??1CString@@QAE@XZ', T, 0)),
    's_assign': ('cstring', (0x7FCD07, T, 1), ('??4CString@@QAEAAV0@ABV0@@Z', T, 1)),
    's_assign_lit': ('cstring', (0x7FCD57, T, 1), ('??4CString@@QAEAAV0@PBD@Z', T, 1)),
    's_append_lit': ('cstring', (0x7FCFAA, T, 1), ('??YCString@@QAEAAV0@PBD@Z', T, 1)),
    # exe really CALLS operator+=(CString const&) too (CBaldurChitin::GetPlayedMovies
    # 0x42671b/0x426787/0x4267e2); its body tails into ConcatInPlace 0x7FCF4B which
    # allocates, so it can never be left to run inline.
    's_append': ('cstring', (0x7FCFE6, T, 1), ('??YCString@@QAEAAV0@ABV0@@Z', T, 1)),
    's_plus': ('cstring', (0x7FCDFD, S, 3), ('??H@YA?AVCString@@ABV0@0@Z', C, 3)),
    's_plus_lit': ('cstring', (0x7FCE63, S, 3), ('??H@YA?AVCString@@ABV0@PBD@Z', C, 3)),
    's_plus_ch': ('cstring', (0x7FA83C, S, 3), ('??H@YA?AVCString@@ABV0@D@Z', C, 3)),
    's_lit_plus': ('cstring', (0x7FCED7, S, 3), ('??H@YA?AVCString@@PBDABV0@@Z', C, 3)),
    's_append_ch': ('cstring', (0x7FCFD1, T, 1), ('??YCString@@QAEAAV0@D@Z', T, 1)),
    's_trimright': ('cstring', (0x7FAEFB, T, 0), ('?TrimRight@CString@@QAEXXZ', T, 0)),
    's_trimleft': ('cstring', (0x7FAF47, T, 0), ('?TrimLeft@CString@@QAEXXZ', T, 0)),
    's_makelower': ('cstring', (0x7FD102, T, 0), ('?MakeLower@CString@@QAEXXZ', T, 0)),
    's_makeupper': ('cstring', (0x7FD0F0, T, 0), ('?MakeUpper@CString@@QAEXXZ', T, 0)),
    's_left': ('cstring', (0x7FAA72, T, 2), ('?Left@CString@@QBE?AV1@H@Z', T, 2)),
    's_right': ('cstring', (0x7FA9F6, T, 2), ('?Right@CString@@QBE?AV1@H@Z', T, 2)),
    's_find_ch': ('cstring', (0x7FD095, T, 1), ('?Find@CString@@QBEHD@Z', T, 1)),
    's_find': ('cstring', (0x7FAB62, T, 1), ('?Find@CString@@QBEHPBD@Z', T, 1)),
    's_rfind': ('cstring', (0x7FAB40, T, 1), ('?ReverseFind@CString@@QBEHD@Z', T, 1)),
    's_spanexcluding': ('cstring', (0x7FAB15, T, 2), ('?SpanExcluding@CString@@QBE?AV1@PBD@Z', T, 2)),
    's_getbuffer': ('cstring', (0x7FCFFE, T, 1), ('?GetBuffer@CString@@QAEPADH@Z', T, 1)),
    's_releasebuffer': ('cstring', (0x7FD04D, T, 1), ('?ReleaseBuffer@CString@@QAEXH@Z', T, 1)),
    's_setat': ('cstring', (0x7FD114, T, 2), None),
    's_format': ('cstring', (0x7FAEE8, C, 6), ('?FormatPrintf@CString@@AAAXPBDZZ', C, 6)),
    's_strcmp': ('cstring', (0x7E7A54, C, 2), ('?CStringCompare@@YAHPBD0@Z', C, 2)),
    's_compare': ('cstring', None, ('?Compare@CString@@QBEHPBD@Z', T, 1)),
    's_comparenocase': ('cstring', None, ('?CompareNoCase@CString@@QBEHPBD@Z', T, 1)),
    # --- CRT compares (0x7E8182 is _mbsicmp) ---
    'c_stricmp': ('crt', (0x7E8182, C, 2), None),
    'c_strnicmp': ('crt', (0x7EA8C0, C, 3), (('import', '_strnicmp'), C, 3)),
    'c_strncmp': ('crt', (0x7E9A30, C, 3), (('import', 'strncmp'), C, 3)),
    'c_strtol': ('crt_num', (0x7E7BCD, C, 3), (('import', 'strtol'), C, 3)),
    'c_sscanf': ('crt_num', (0x7E7B99, C, 8), (('map', '_sscanf'), C, 8)),
    'c_atol': ('crt_atol', (0x7E7B03, C, 1), ('?iwd2r_atol@@YAHPBD@Z', C, 1)),
    'c_atoi': ('crt_atol', (0x7E7B8E, C, 1), (('import', 'atoi'), C, 1)),
    'c_strncpy': ('crt_str', (0x7E83A0, C, 3), (('import', 'strncpy'), C, 3)),
    'c_vsnprintf': ('crt_fmt', (0x7E849E, C, 4), None),
    'c_vsnprintf#ours': ('crt_fmt', None, (('import', '__stdio_common_vsprintf'), C, 7)),
    # --- block moves: inlined by the exe, runtime imports in ours ---
    'c_memset': ('mem_ours', None, (('import', 'memset'), C, 3)),
    'c_memcpy': ('mem_ours', None, (('import', 'memcpy'), C, 3)),
    # --- CFile ---
    'f_ctor': ('cfile', (0x7FD58A, T, 0), ('??0CFile@@QAE@XZ', T, 0)),
    'f_dtor': ('cfile', (0x7FD5DF, T, 0), ('??1CFile@@UAE@XZ', T, 0)),
    'f_open': ('cfile', (0x7FD69C, T, 3), ('?Open@CFile@@UAEHPBDIPAX@Z', T, 3)),
    'f_read': ('cfile', (0x7FD7B9, T, 2), ('?Read@CFile@@UAEIPAXI@Z', T, 2)),
    'f_seek': ('cfile', (0x7FD83E, T, 2), ('?Seek@CFile@@UAEHHI@Z', T, 2)),
    'f_write': ('cfile', (0x7FD7F3, T, 2), ('?Write@CFile@@UAEXPBXI@Z', T, 2)),
    'f_close': ('cfile', (0x7FD8B7, T, 0), ('?Close@CFile@@UAEXXZ', T, 0)),
    'f_getlength': ('cfile', (0x7FD996, T, 0), ('?GetLength@CFile@@UBEIXZ', T, 0)),
    'f_getposition': ('cfile', (0x7FD86D, T, 0), ('?GetPosition@CFile@@UBEIXZ', T, 0)),
    'f_getstatus': ('cfile_static', (0x7FDDDF, S, 2),
                    ('?GetStatus@CFile@@SAHPBDAAUCFileStatus@@@Z', C, 2)),
    'f_remove': ('cfile_static', (0x7FD9C8, S, 1), ('?Remove@CFile@@SAXPBD@Z', C, 1)),
    # --- CFileFind: out of line in the exe, a header class in ours, so ours
    # runs its body for real down to the platform call, which records the same
    # `ff_find`. ---
    'ff_ctor': ('cfilefind', (0x7E6724, T, 0), None),
    'ff_dtor': ('cfilefind', (0x7E6761, T, 0), None),
    'ff_close': ('cfilefind', (0x7E679D, T, 0), None),
    'ff_find': ('cfilefind', (0x7E67E7, T, 2), None),
    'ff_find#ours': ('cfilefind', None, ('?FindFirstFileA@@YAPAXPBDPAUWIN32_FIND_DATAA@@@Z', C, 2)),
    'ff_close#ours': ('cfilefind', None, ('?FindClose@@YAHPAX@Z', C, 1)),
    # --- Win32 ---
    'w_findfirst': ('win32', (('iat', 0x8472E8), S, 2),
                    ('?FindFirstFileA@@YAPAXPBDPAUWIN32_FIND_DATAA@@@Z', C, 2)),
    'w_findnext': ('win32', (('iat', 0x847274), S, 2),
                   ('?FindNextFileA@@YAHPAXPAUWIN32_FIND_DATAA@@@Z', C, 2)),
    'w_findclose': ('win32', (('iat', 0x8472EC), S, 1), ('?FindClose@@YAHPAX@Z', C, 1)),
    'w_deletefile': ('win32', (('iat', 0x847280), S, 1), ('?DeleteFileA@@YAHPBD@Z', C, 1)),
    # --- memory ---
    'm_new': ('mem', (0x7FC95B, C, 1), ('??_U@YAPAXI@Z', C, 1)),
    'm_delete': ('mem', (0x7FC984, C, 1), ('??3@YAXPAXI@Z', C, 1)),
    # The exe has one operator delete; ours frees arrays with delete[].
    'm_delete#ours': ('mem', None, ('??_V@YAXPAX@Z', C, 1)),
    # --- engine helpers around files ---
    'e_uncompress': ('uncompress', (0x780B60, C, 4),
                     ('?Uncompress@CUtil@@SAHPAEPAIPBEI@Z', C, 4)),
    'e_resolve': ('alias', (0x781AC0, T, 2),
                  ('?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z', T, 2)),
}


def extra(*groups, without=()):
    """CASE['extra'] entries for the named helper groups."""
    out = {}
    for name, (group, orig, ours) in HELPERS.items():
        if group not in groups or name in without:
            continue
        if orig:
            addr = orig[0]
            out[name + '_orig'] = addr[1] if isinstance(addr, tuple) else addr
        if ours:
            sym = ours[0]
            out[name + '_ours'] = sym if isinstance(sym, tuple) else ('map', sym)
    return out


# --- the resource a CDimm function works on ---
RES_EXTRA = {
    'gchitin_orig': 0x8CF6D8,
    'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'vt_chitin_ours': ('map', '??_7CBaldurChitin@@6B@'),
    'vt_res_ours': ('map', '??_7CRes@@6B@'),
    'xlat_ours': ('map', '?TranslateType@CBaldurChitin@@UAEXHAAVCString@@@Z'),
    'size_ours': ('map', '?GetFixedResourceSize@CRes@@UAEHXZ'),
    'dataoff_ours': ('map', '?GetFixedResourceDataOffset@CRes@@UAEHXZ'),
    'dirlist_orig': 0x786290,
    'dirlist_ours': ('map', '?GetElementInDirectoryList@CDimm@@QAEHHAAVCString@@@Z'),
}


def plant_res(lib, pe, addrs, this, resref=b'AR1000\0\0', rtype=0x3F2, res_id=0xFFF00003,
              size=-1, dataoff=0, folder=b'override\\', ext=b'ARE', entry=True, data=0):
    """A CRes with its key table entry, and a g_pChitin that names types.

    The virtual calls go through a vtable built here on the exe side (slots
    from the listings) and through the class's own vtable on ours; the bodies
    the case scripts are stubbed on both.  GetResRef and GetType run for real
    on ours and are answered from the same entry on the exe side; an
    entry-less plant answers '' / 0xFFFF on both (exe 0x77E570, 0x77E5D0).
    Returns the address of the resource."""
    from pathlib import Path

    from machine import blk_alloc
    m, side = lib.m, lib.side
    pack = struct.pack
    res, key, chitin, vt = (blk_alloc(n) for n in (0x60, 0x20, 0x10, 0x60))
    off = {'m_pData': 8, 'm_pDimmKeyTableEntry': 0x10, 'm_nID': 0x4C}
    koff = {'resRef': 0, 'nResType': 0x12}
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {n: layout.our_offsets(pdb, 'CRes')[n][0] for n in off}
        koff = {n: layout.our_offsets(pdb, 'CDimmKeyTableEntry')[n][0] for n in koff}

    def xlat(_m, a):
        lib.put(a[2], ext)
        return 0, [hex(a[1] & 0xFFFF)]

    def dirlist(_m, a):
        rec = [a[0] == this, _signed(a[1])]
        if folder is None:
            return 0, rec
        lib.put(a[2], folder)
        return 1, rec

    def getresref(mach, a):
        # exe 0x77E570 CRes::GetResRef: entry resRef when valid, else
        # operator=("") (0x77E598, literal 0x8C5CF8) -> eight zero bytes.
        mach.uc.mem_write(a[1], resref if entry else b'\0' * 8)
        return a[1], None

    def vstub(name, slot, key_, nargs, action):
        spec = {'name': name, 'conv': T, 'nargs': nargs, 'pop': 4 * nargs, 'action': action}
        if side == 'orig':
            m.add_stub(dict(spec, kind='iat', addr=vt + slot))
        elif key_:
            m.add_stub(dict(spec, kind='code', addr=addrs[key_]))

    # one block serves both exe vtables: their slots do not overlap
    vstub('TranslateType', 0x4C, 'xlat_ours', 2, xlat)
    vstub('GetFixedResourceSize', 0x14, 'size_ours', 0, lambda _m, a: (size, None))
    vstub('GetFixedResourceDataOffset', 0x18, 'dataoff_ours', 0, lambda _m, a: (dataoff, None))
    vstub('GetResRef', 0x1C, None, 1, getresref)
    vstub('GetType', 0x20, None, 0,
          (lambda _m, a: (rtype, None)) if entry else (lambda _m, a: (0xFFFF, None)))
    m.add_stub({'name': 'GetElementInDirectoryList', 'kind': 'code',
                'addr': addrs['dirlist_' + side], 'conv': T, 'nargs': 2, 'pop': 8,
                'action': dirlist})
    m.uc.mem_write(chitin, pack('<I', vt if side == 'orig' else addrs['vt_chitin_ours']))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(res, pack('<I', vt if side == 'orig' else addrs['vt_res_ours']))
    m.uc.mem_write(res + off['m_pData'], pack('<I', data))
    m.uc.mem_write(res + off['m_nID'], pack('<I', res_id))
    m.uc.mem_write(res + off['m_pDimmKeyTableEntry'], pack('<I', key if entry else 0))
    m.uc.mem_write(key + koff['resRef'], resref)
    m.uc.mem_write(key + koff['nResType'], pack('<H', rtype))
    return res


def _signed(v):
    return ctypes.c_int32(v).value


def _text_at(m, ptr):
    """Bytes up to the NUL at a character pointer ('' for NULL)."""
    out = bytearray()
    while ptr:
        b = m.uc.mem_read(ptr + len(out), 1)[0]
        if not b:
            break
        out.append(b)
    return bytes(out)


# CAIObjectType (0x3C bytes) and CAIAction (0xD6), the exe's layout and, by
# the static_asserts in CAIAction.h, ours: (name, offset, format), 's' a CString.
AITYPE_FIELDS = (
    ('m_sName', 0x00, 's'), ('m_nEnemyAlly', 0x04, 'B'), ('m_nGeneral', 0x05, 'B'),
    ('m_nRace', 0x06, 'B'), ('m_nSubRace', 0x07, 'B'), ('m_nClass', 0x08, 'B'),
    ('m_nInstance', 0x0A, 'i'), ('m_SpecialCase', 0x0E, '5s'), ('m_nSpecific', 0x13, 'B'),
    ('m_nGender', 0x14, 'B'), ('m_nAlignment', 0x15, 'B'), ('m_nAvClass', 0x16, 'B'),
    ('m_nClassMask', 0x18, 'i'), ('m_nLocationType', 0x1C, 'i'), ('m_ptCenter', 0x20, '2i'),
    ('m_nRadius', 0x28, 'i'), ('m_rect', 0x2C, '4i'))
ACTION_FIELDS = (
    ('m_actionID', 0x00, 'h'), ('m_actorID', 0x02, AITYPE_FIELDS),
    ('m_acteeID', 0x3E, AITYPE_FIELDS), ('m_acteeID2', 0x7A, AITYPE_FIELDS),
    ('m_specificID', 0xB6, 'i'), ('m_specificID2', 0xBA, 'i'), ('m_specificID3', 0xBE, 'i'),
    ('m_string1', 0xC2, 's'), ('m_string2', 0xC6, 's'), ('m_dest', 0xCA, '2i'),
    ('m_internalFlags', 0xD2, 'I'))


def decode(m, blob, fields=ACTION_FIELDS, base=0, prefix=''):
    """The non-zero members of an object by name, padding left out and strings
    by content.  `blob` is the object's bytes: an argument passed by value
    (`struct.pack('<%dI' % n, *raw[1:1 + n])`) or a read of memory.  An object
    type without a location leaves its place members unset, so they are skipped."""
    out = []
    if fields is AITYPE_FIELDS and not struct.unpack_from('<i', blob, base + 0x1C)[0]:
        fields = fields[:-3]
    for name, off, fmt in fields:
        if isinstance(fmt, tuple):
            out += decode(m, blob, fmt, base + off, prefix + name + '.')
            continue
        if fmt == 's':
            val = _text_at(m, struct.unpack_from('<I', blob, base + off)[0])
        else:
            val = struct.unpack_from('<' + fmt, blob, base + off)
            val = val[0] if len(val) == 1 else val
        if any(val if isinstance(val, (bytes, tuple)) else (val,)):
            out.append(f'{prefix}{name}={val}')
    return out


class Lib:
    """The model bound to one machine.

    files    {path: bytes}; paths compare without case, as on Windows.
    dirs     {path} of directory entries a find reports.
    alias    {name: resolved name} for CAliasList::ResolveFileName.
    deny     paths that cannot be opened for writing.
    uncompress  scripted results, one per call (None runs the real inflate).
    """

    def __init__(self, m, side, addrs, files=None, dirs=(), alias=None, deny=(),
                 uncompress=()):
        self.m, self.side = m, side
        self.files = dict(files or {})
        self.dirs = list(dirs)
        self.alias = {k.lower(): v for k, v in (alias or {}).items()}
        self.deny = {d.lower() for d in deny}
        self.unc = list(uncompress)
        self.open_files = {}                 # CFile object address -> [path, pos, pre-open]
        self.finds = {}                      # find handle -> remaining entries
        self.blocks = {}                     # operator new block -> serial (or a case's name)
        self.sizes = {}                 # block address: bytes asked for
        self.quiet = set()                   # blocks whose delete is not recorded
        self.named = {}                      # cell -> tag, replacing its address in records
        m.uc.mem_map(ARENA_LO, ARENA_SZ)
        m.uc.mem_map(BIG_LO, BIG_SZ)
        self.big_top = BIG_LO
        self.top = ARENA_LO + 0x10
        self.empty = self.new_chars(b'')
        for name, (_group, orig, ours) in HELPERS.items():
            addr = addrs.get(f'{name}_{side}')
            if addr is None:
                continue
            spec, conv, nargs = orig if side == 'orig' else ours
            iat = isinstance(spec, tuple) and spec[0] in ('iat', 'import')
            m.add_stub({'name': name.split('#')[0], 'kind': 'iat' if iat else 'code', 'addr': addr,
                        'conv': conv, 'nargs': nargs, 'pop': 0 if conv == C else 4 * nargs,
                        'action': getattr(self, name.replace('#', '_'))})

    # -- strings -------------------------------------------------------------
    def big_block(self, size):
        """A zeroed block for an engine object too large for blk_alloc (the
        game, the main object); writes there are not part of the final state."""
        addr, self.big_top = self.big_top, self.big_top + ((size + 15) & ~15)
        assert self.big_top <= BIG_LO + BIG_SZ, 'big blocks exhausted'
        return addr

    def frame_block(self, size):
        """A zeroed block below the frame, where writes are not compared: for
        a result that a case decodes itself (Machine.at_end)."""
        self.frame_top = getattr(self, 'frame_top', FRAME_BLOCKS)
        addr, self.frame_top = self.frame_top, self.frame_top + ((size + 15) & ~15)
        self.m.uc.mem_write(addr, b'\0' * size)
        return addr

    def new_chars(self, text, alloc=None):
        """A character buffer with its header; returns the character pointer."""
        alloc = max(alloc or 0, len(text))
        base = (self.top + 7) & ~7
        self.top = base + 12 + alloc + 1
        assert self.top < ARENA_LO + ARENA_SZ, 'string arena exhausted'
        self.m.uc.mem_write(base, struct.pack('<3i', 1, len(text), alloc) + text + b'\0')
        return base + 12

    def u32(self, addr):
        return struct.unpack('<I', self.m.uc.mem_read(addr, 4))[0]

    def chars(self, ptr):
        """Bytes up to the NUL."""
        out = bytearray()
        while True:
            b = self.m.uc.mem_read(ptr + len(out), 1)[0]
            if not b:
                return bytes(out)
            out.append(b)

    def get(self, cell):
        """Text of the CString object at `cell` (its header gives the length)."""
        ptr = self.u32(cell)
        return bytes(self.m.uc.mem_read(ptr, self.u32(ptr - 8)))

    def name_cell(self, cell, tag):
        """Record stores into `cell` under a fixed tag instead of a per-side
        address: real image statics (m_sBuildNumber &co) live at different
        addresses on the two sides, and the address is not what's compared."""
        self.named[cell] = tag

    def put(self, cell, text, alloc=None):
        """Store text into the CString object at `cell`.  A store outside the
        frame is an output of the function under test and is recorded."""
        ptr = self.new_chars(text, alloc)
        self.m.uc.mem_write(cell, struct.pack('<I', ptr))
        region, off = self.m._region(cell)
        if region not in ('stack', 'other'):
            tag = self.named.get(cell)
            rec = ['static', tag, text] if tag else [region, off, text]
            self.m.calls.append(['CString store', rec, None, False])

    def s_ctor(self, m, a):
        m.uc.mem_write(a[0], struct.pack('<I', self.empty))
        return a[0], None

    def s_ctor_lit(self, m, a):
        self.put(a[0], self.chars(a[1]) if a[1] else b'')
        return a[0], None

    def s_ctor_copy(self, m, a):
        self.put(a[0], self.get(a[1]))
        return a[0], None

    def s_dtor(self, m, a):
        return 0, None

    s_assign = s_ctor_copy
    s_assign_lit = s_ctor_lit

    def s_append_lit(self, m, a):
        self.put(a[0], self.get(a[0]) + self.chars(a[1]))
        return a[0], None

    def s_append(self, m, a):
        self.put(a[0], self.get(a[0]) + self.get(a[1]))
        return a[0], None

    def s_plus(self, m, a):
        self.put(a[0], self.get(a[1]) + self.get(a[2]))
        return a[0], None

    def s_plus_lit(self, m, a):
        self.put(a[0], self.get(a[1]) + self.chars(a[2]))
        return a[0], None

    def s_plus_ch(self, m, a):
        self.put(a[0], self.get(a[1]) + bytes([a[2] & 0xFF]))
        return a[0], None

    def s_lit_plus(self, m, a):
        self.put(a[0], self.chars(a[1]) + self.get(a[2]))
        return a[0], None

    def s_append_ch(self, m, a):
        self.put(a[0], self.get(a[0]) + bytes([a[1] & 0xFF]))
        return a[0], None

    def s_trimright(self, m, a):
        self.put(a[0], self.get(a[0]).rstrip(b' \t\n\v\f\r'))
        return 0, None

    def s_trimleft(self, m, a):
        self.put(a[0], self.get(a[0]).lstrip(b' \t\n\v\f\r'))
        return 0, None

    def s_makelower(self, m, a):
        self.put(a[0], self.get(a[0]).lower())
        return 0, None

    def s_makeupper(self, m, a):
        self.put(a[0], self.get(a[0]).upper())
        return 0, None

    def s_left(self, m, a):
        self.put(a[1], self.get(a[0])[:max(_signed(a[2]), 0)])
        return a[1], None

    def s_right(self, m, a):
        text, n = self.get(a[0]), max(_signed(a[2]), 0)
        self.put(a[1], text[max(len(text) - n, 0):])
        return a[1], None

    def s_spanexcluding(self, m, a):
        text, stop = self.get(a[0]), self.chars(a[2])
        n = next((i for i, c in enumerate(text) if c in stop), len(text))
        self.put(a[1], text[:n])
        return a[1], None

    def s_find_ch(self, m, a):
        return self.get(a[0]).find(bytes([a[1] & 0xFF])), None

    def s_find(self, m, a):
        return self.get(a[0]).find(self.chars(a[1])), None

    def s_rfind(self, m, a):
        return self.get(a[0]).rfind(bytes([a[1] & 0xFF])), None

    def s_getbuffer(self, m, a):
        text = self.get(a[0])
        self.put(a[0], text, alloc=max(_signed(a[1]), len(text)))
        return self.u32(a[0]), None

    def s_releasebuffer(self, m, a):
        ptr, n = self.u32(a[0]), _signed(a[1])
        n = len(self.chars(ptr)) if n == -1 else n
        m.uc.mem_write(ptr - 8, struct.pack('<i', n))
        m.uc.mem_write(ptr + n, b'\0')
        return 0, None

    def s_setat(self, m, a):
        m.uc.mem_write(self.u32(a[0]) + a[1], bytes([a[2] & 0xFF]))
        return 0, None

    def s_format(self, m, a):
        args = a[2:]
        self.put(a[0], self._formatted(self.chars(a[1]), lambda: args.pop(0)))
        return 0, None

    def _formatted(self, fmt, arg):
        """%s and %d with an optional C width/zero-pad prefix (%03d) and a
        `%.*s` precision (precision first in the arg order); anything else is
        a case that needs more model."""
        out, i = b'', 0
        while i < len(fmt):
            if fmt[i:i + 1] != b'%':
                out += fmt[i:i + 1]
                i += 1
                continue
            j = i + 1
            while fmt[j:j + 1].isdigit():
                j += 1
            w_end = j
            prec = None
            if fmt[j:j + 1] == b'.':
                j += 1
                if fmt[j:j + 1] == b'*':
                    j += 1
                    prec = arg() & 0xFFFFFFFF
                else:
                    p0 = j
                    while fmt[j:j + 1].isdigit():
                        j += 1
                    prec = int(fmt[p0:j])
            kind = fmt[j:j + 1]
            width = fmt[i + 1:w_end]
            if kind == b's':
                text = self.chars(arg())
                if prec is not None:
                    text = text[:prec]
                out += (b'%' + width + b's') % text if width else text
            elif kind == b'd':
                if prec is not None:
                    raise ValueError(f'lib_model: format {fmt!r}')
                out += (b'%' + width + b'd') % _signed(arg())
            elif kind == b'c':
                # one character from an integer argument ("A" + i drive letters)
                out += bytes([arg() & 0xFF])
            else:
                raise ValueError(f'lib_model: format {fmt!r}')
            i = j + 1
        return out

    def c_vsnprintf(self, m, a):
        """_vsnprintf(buffer, size, format, va_list): up to `size` bytes, the
        ending zero only if it fits, -1 for a text that does not."""
        buf, size, fmt, va = a[:4]
        cells = iter(range(va, va + 0x100, 4))
        out = self._formatted(self.chars(fmt), lambda: self.u32(next(cells)))
        m.uc.mem_write(buf, (out + b'\0')[:size])
        return len(out) if len(out) <= size else 0xFFFFFFFF, [size]

    def c_vsnprintf_ours(self, m, a):
        # the runtime's one entry: (options, 64 bits), buffer, size, format, locale, va_list
        return self.c_vsnprintf(m, [a[2], a[3], a[4], a[6]])

    @staticmethod
    def _cmp(x, y):
        return (x > y) - (x < y)

    def s_strcmp(self, m, a):
        return self._cmp(self.chars(a[0]), self.chars(a[1])), None

    def s_compare(self, m, a):
        return self._cmp(self.get(a[0]), self.chars(a[1])), None

    def s_comparenocase(self, m, a):
        return self._cmp(self.get(a[0]).lower(), self.chars(a[1]).lower()), None

    def c_stricmp(self, m, a):
        return self._cmp(self.chars(a[0]).lower(), self.chars(a[1]).lower()), None

    def _upto(self, ptr, n):
        out = bytearray()
        while len(out) < n and (b := self.m.uc.mem_read(ptr + len(out), 1)[0]):
            out.append(b)
        return bytes(out)

    def c_strncmp(self, m, a):
        return self._cmp(self._upto(a[0], a[2]), self._upto(a[1], a[2])), None

    def c_strnicmp(self, m, a):
        return self._cmp(self._upto(a[0], a[2]).lower(), self._upto(a[1], a[2]).lower()), None

    def c_strtol(self, m, a):
        """Base 10, no end pointer; clamps like both runtimes."""
        assert not a[1] and a[2] == 10, 'lib_model: strtol'
        num = re.match(rb'[ \t-\r]*([+-]?\d+)', self.chars(a[0]))
        return min(max(int(num[1]) if num else 0, -1 << 31), (1 << 31) - 1), None

    def c_atol(self, m, a):
        num = re.match(rb'[ \t-\r]*([+-]?\d+)', self.chars(a[0]))
        return min(max(int(num[1]) if num else 0, -1 << 31), (1 << 31) - 1), None

    c_atoi = c_atol

    def c_sscanf(self, m, a):
        """%d and literal characters only."""
        text, fmt, out = self.chars(a[0]), self.chars(a[1]), a[2:]
        pos = count = i = 0
        while i < len(fmt):
            if fmt[i:i + 2] == b'%d':
                num = re.compile(rb'[ \t-\r]*([+-]?\d+)').match(text, pos)
                if not num:
                    return (count or (-1 if not text[pos:].strip() else 0)), None
                m.uc.mem_write(out[count], struct.pack('<I', int(num[1]) & 0xFFFFFFFF))
                count, pos, i = count + 1, num.end(), i + 2
            else:
                if text[pos:pos + 1] != fmt[i:i + 1]:
                    return count or (-1 if pos >= len(text) else 0), None
                pos, i = pos + 1, i + 1
        return count, None

    def _copy_in(self, dst, data):
        self.m.uc.mem_write(dst, data)
        if self.m._region(dst)[0] not in ('stack', 'other'):
            self.m._rec_write_bytes(dst, data)
        return dst, None

    def c_strncpy(self, m, a):
        return self._copy_in(a[0], self._upto(a[1], a[2]).ljust(a[2], b'\0'))

    def c_memset(self, m, a):
        return self._copy_in(a[0], bytes([a[1] & 0xFF]) * a[2])

    def c_memcpy(self, m, a):
        return self._copy_in(a[0], bytes(m.uc.mem_read(a[1], a[2])) if a[2] else b'')

    # -- files ---------------------------------------------------------------
    def key(self, path):
        """The stored spelling of `path`, or None when there is no such file."""
        text = path.decode('latin-1')
        return next((p for p in self.files if p.lower() == text.lower()), None)

    def f_ctor(self, m, a):
        vtbl = EXE_CFILE_VTBL if self.side == 'orig' else 0
        m.uc.mem_write(a[0], struct.pack('<IiII', vtbl, -1, 0, self.empty))
        return a[0], None

    def f_open(self, m, a):
        name, flags = self.chars(a[1]), a[2]
        rec = [name, hex(flags)]
        path = self.key(name)
        if flags & 0x1000:
            if name.decode('latin-1').lower() in self.deny:
                return 0, rec + ['fails']
            path = path or name.decode('latin-1')
            self.files[path] = b''
        if path is None:
            return 0, rec + ['fails']
        self.open_files[a[0]] = [path, 0]
        return 1, rec

    def f_close(self, m, a):
        f = self.open_files.pop(a[0], None)
        return 0, [f[0]] if f else None

    # A destructor closes an open file, so leaving without Close() is the same
    # effect as calling it.  Both sides record it as f_close.
    def f_dtor(self, m, a):
        f = self.open_files.pop(a[0], None)
        if f:
            m.calls.append(['f_close', [f[0]], None, False])
        return 0, None

    def f_read(self, m, a):
        f = self.open_files[a[0]]
        data = self.files[f[0]][f[1]:f[1] + a[2]]
        rec = [f[0], f'at {f[1]}', a[2], data]
        f[1] += len(data)
        self._copy_in(a[1], data)
        return len(data), rec

    def f_write(self, m, a):
        f = self.open_files[a[0]]
        data = bytes(m.uc.mem_read(a[1], a[2]))
        old = self.files[f[0]]
        self.files[f[0]] = old[:f[1]].ljust(f[1], b'\0') + data + old[f[1] + a[2]:]
        rec = [f[0], f'at {f[1]}', data]
        f[1] += a[2]
        return 0, rec

    def f_seek(self, m, a):
        f, off = self.open_files[a[0]], _signed(a[1])
        f[1] = {0: 0, 1: f[1], 2: len(self.files[f[0]])}[a[2]] + off
        return f[1], [f[0], off, a[2]]

    def f_getlength(self, m, a):
        return len(self.files[self.open_files[a[0]][0]]), None

    def f_getposition(self, m, a):
        return self.open_files[a[0]][1], None

    def f_getstatus(self, m, a):
        name = self.chars(a[0])
        return int(self.key(name) is not None), [name]

    def f_remove(self, m, a):
        name = self.chars(a[0])
        self.files.pop(self.key(name), None)
        return 0, [name]

    # -- finds ---------------------------------------------------------------
    def _matches(self, pattern):
        """Entries of the pattern's directory; `*.*` or an exact name."""
        head, _sep, tail = pattern.decode('latin-1').rpartition('\\')
        out = []
        for path, attr in ([(d, 0x10) for d in self.dirs] + [(p, 0x20) for p in self.files]):
            h, _s, name = path.rpartition('\\')
            if h.lower() == head.lower() and tail.lower() in ('*.*', name.lower()):
                out.append((name.encode('latin-1'), attr))
        return out

    def _fill(self, buf, entry):
        name, attr = entry
        self.m.uc.mem_write(buf, struct.pack('<I', attr) + b'\0' * 0x13C)
        self.m.uc.mem_write(buf + 0x2C, name)

    def w_findfirst(self, m, a):
        pattern = self.chars(a[0])
        entries = self._matches(pattern)
        if not entries:
            return 0xFFFFFFFF, [pattern, 'none']
        handle = 0x700 + len(self.finds)
        self.finds[handle] = entries[1:]
        self._fill(a[1], entries[0])
        return handle, [pattern]

    def w_findnext(self, m, a):
        rest = self.finds[a[0]]
        if not rest:
            return 0, [a[0]]
        self._fill(a[1], rest.pop(0))
        return 1, [a[0]]

    def w_findclose(self, m, a):
        return 1, [a[0]]

    def w_deletefile(self, m, a):
        name = self.chars(a[0])
        path = self.key(name)
        self.files.pop(path, None)
        return int(path is not None), [name]

    def ff_ctor(self, m, a):
        return a[0], None

    def ff_dtor(self, m, a):
        return 0, None

    # Closing only drops the search handle: FindFile and the destructor do it
    # too, so an extra Close() is not an effect.
    ff_close = ff_dtor

    def ff_find(self, m, a):
        name = self.chars(a[1])
        return int(bool(self._matches(name))), [name]

    def ff_find_ours(self, m, a):
        name = self.chars(a[0])
        entries = self._matches(name)
        if not entries:
            return 0xFFFFFFFF, [name]
        self._fill(a[1], entries[0])
        return 0x700, [name]

    ff_close_ours = ff_dtor

    # -- memory --------------------------------------------------------------
    def m_new(self, m, a):
        ptr = m._bump(a[0])
        self.blocks[ptr] = len(self.blocks)
        self.sizes[ptr] = a[0]
        return ptr, [a[0]]

    def m_delete(self, m, a):
        return 0, None if a[0] in self.quiet else [self.blocks.get(a[0], hex(a[0]))]

    m_delete_ours = m_delete

    # -- engine --------------------------------------------------------------
    def e_uncompress(self, m, a):
        dst, plen, src, n = a
        room = self.u32(plen)
        rec = [self.blocks.get(dst, hex(dst)), room, self.blocks.get(src, hex(src)), n]
        ret = self.unc.pop(0) if self.unc else None
        if ret:
            return ret, rec
        try:
            out = zlib.decompress(bytes(m.uc.mem_read(src, n)))
        except zlib.error:
            return -3, rec
        if ret is None and len(out) > room:
            return -5, rec
        m.uc.mem_write(dst, out)
        m.uc.mem_write(plen, struct.pack('<I', len(out)))
        return 0, rec

    def e_resolve(self, m, a):
        name = self.get(a[1])
        out = self.alias.get(name.decode('latin-1').lower())
        if out is None:
            return 0, [name]
        self.put(a[2], out.encode('latin-1'))
        return 1, [name]
