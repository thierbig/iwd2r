"""0x792940 CChitin::FixReadonlyPermissions -- getcwd + six "\\suffix"
CStrings + six DoFixReadonlyPermissions(CString) by-value calls
(src/CChitin.cpp:859, "0x792940"; helper static at src/CChitin.h:41).

Vanilla 0x792940-0x792b4c: SEH frame; six CString locals inited inline
from the MFC empty-string pointer [0x8c1758]; `call 0x7e9bf7` = CRT
_getcwd(buf, 0x104) (pinned src/CResFile.cpp:78,:142; cdecl, caller
`add esp,8`), `test eax` gate -- fail jumps straight to the six dtors
(0x7fcc1a) past `add esp,4`.  Success: per path, operator=(LPCTSTR)
0x7fcd57 (cwd, pinned src/CLUAConsole.cpp:336) then operator+=(LPCTSTR)
0x7fcfaa (suffix literal), then a by-value CString argument block:
`push ecx` reserves the arg slot, `mov ecx,esp` aims the copy ctor
0x7fc98f at it, `push &local; call 0x7fc98f` copies the object into the
slot, and `call 0x792b50` reads that slot as its one cdecl argument
(the by-value CString object bytes = m_pchData; callee `ret`, caller
pops all six slots with ONE `add esp,4` at 0x792acc).  0x792b50 is
static cdecl `?DoFixReadonlyPermissions@CChitin@@SAXVCString@@@Z`
(ours map 0x49d830) -- CFileFind recursion, stubbed here.

Fixture: this row's compare is the wrapper's call stream and string
contents.  getcwd stubbed BOTH sides (exe kind 'code' at the direct
CRT target -- kind 'iat' at a .text target corrupts the bytes; ours
kind 'iat' at the ucrt dllimport slot ('map','__imp___getcwd')):
action plants the set's cwd into buf and returns buf, or 0 in the
fail set.  The four CString helpers are stubbed both sides with
matching semantics (exe MFC bumps nRefs at [ptr-0xC]; ours compat
CString carries its own header layout -- refcount lane absorbed,
same-semantic-name waiver family, Task 203/793540 precedent):
operator= and operator+= bump-alloc from a per-side pool and store the
fresh pointer into the object (arg_cstr content-compares the LPCSTR),
the copy ctor copies the raw object pointer (c793540 action), the
dtor zeroes the object.  DoFixReadonlyPermissions stubbed both sides
cdecl nargs 1 pop 0 with arg_cstr deref of the by-value object bytes
-- one deref, since the stack arg IS m_pchData.  Pool base identical
across sides (BLK_PTR[0]=BLK_LO at top of build()).  No ours-side
address literals (all ours targets map tuples; lint enforces).

Sets: defaults (full pass), getcwd-fail (NULL arm: only six dtors),
cwd-empty ("" content flows through assign/concat/DoFix).
"""

import struct

CASE = {
    'name': 'CChitin::FixReadonlyPermissions',
    'short': 'getcwd + six "\\suffix" CStrings + six DoFix by-value calls',
    'exe': 0x792940,
    'ours': ('map', '?FixReadonlyPermissions@CChitin@@SAXXZ'),
    'convention': 'cdecl',   # static member: exe epilogue plain `ret`, ours SAX
    'this_class': 'CChitin',
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'gcwd_orig': 0x7E9BF7,                                   # CRT _getcwd
        'opas_orig': 0x7FCD57,                                   # operator=(LPCTSTR)
        'opct_orig': 0x7FCFAA,                                   # operator+=(LPCTSTR)
        'ctor_orig': 0x7FC98F,                                   # copy ctor
        'dtor_orig': 0x7FCC1A,                                   # ~CString
        'dofix_orig': 0x792B50,                                  # static helper
        'gcwd_ours': ('map', '__imp___getcwd'),
        'opas_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'opct_ours': ('map', '??YCString@@QAEAAV0@PBD@Z'),
        'ctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'dofix_ours': ('map', '?DoFixReadonlyPermissions@CChitin@@SAXVCString@@@Z'),
    },
}

CWD = 'C:\\Program Files\\Black Isle\\Icewind Dale II'


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pool = blk_alloc(0x800)                # bump pool for CString contents
    cur = [0]
    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, [])

    def _pool_put(data):
        ptr = pool + cur[0]
        m.uc.mem_write(ptr, data + b'\0')
        cur[0] += (len(data) + 4) & ~3
        return ptr

    cwd = inp.get('cwd', CWD).encode()
    cwd_ok = inp.get('cwd_ok', True)

    def a_getcwd(mach, raw):
        if not cwd_ok:
            return 0, mach._rec_args({'nargs': 2, 'arg_masks': [None, None]}, raw)
        n = min(len(cwd), raw[1] - 1)
        mach.uc.mem_write(raw[0], cwd[:n] + b'\0')
        rec = mach._rec_args({'nargs': 2, 'arg_masks': [None, None]}, raw)
        return raw[0], rec

    def a_op_assign(mach, raw):
        obj, src = raw[0], raw[1]
        ptr = _pool_put(mach._cstr_at(src).encode())
        mach.uc.mem_write(obj, struct.pack('<I', ptr))
        mach._rec_write(obj, 4, ptr)
        rec = mach._rec_args({'nargs': 1, 'arg_masks': [None, None],
                              'arg_cstr': [False, True]}, raw)
        return obj, rec

    def a_op_concat(mach, raw):
        obj, suffix = raw[0], raw[1]
        old = mach._cstr_at(struct.unpack('<I', mach.uc.mem_read(obj, 4))[0])
        ptr = _pool_put((old + mach._cstr_at(suffix)).encode())
        mach.uc.mem_write(obj, struct.pack('<I', ptr))
        mach._rec_write(obj, 4, ptr)
        rec = mach._rec_args({'nargs': 1, 'arg_masks': [None, None],
                              'arg_cstr': [False, True]}, raw)
        return obj, rec

    def a_copy_ctor(mach, raw):
        dst, src = raw[0], raw[1]
        val = struct.unpack('<I', mach.uc.mem_read(src, 4))[0]
        mach.uc.mem_write(dst, struct.pack('<I', val))
        mach._rec_write(dst, 4, val)
        rec = mach._rec_args({'nargs': 1, 'arg_masks': [None, None]}, raw)
        return dst, rec

    def a_dtor(mach, raw):
        mach.uc.mem_write(raw[0], struct.pack('<I', 0))
        mach._rec_write(raw[0], 4, 0)
        rec = mach._rec_args({'nargs': 0, 'arg_masks': [None]}, raw)
        return 0, rec

    def a_dofix(mach, raw):
        rec = mach._rec_args({'nargs': 1, 'arg_masks': [None],
                              'arg_cstr': [True]}, raw)
        return 0, rec

    # (key, name, conv, nargs, pop, kind-if-exe, action, arg_cstr)
    api = [
        ('gcwd', '_getcwd', 'cdecl', 2, 0, 'code', a_getcwd, None),
        ('opas', 'CString::operator=(LPCTSTR)', 'thiscall', 1, 4, 'code',
         a_op_assign, [False, True]),
        ('opct', 'CString::operator+=(LPCTSTR)', 'thiscall', 1, 4, 'code',
         a_op_concat, [False, True]),
        ('ctor', 'CString::CString(const CString&)', 'thiscall', 1, 4, 'code',
         a_copy_ctor, None),
        ('dtor', '~CString', 'thiscall', 0, 0, 'code', a_dtor, None),
        ('dofix', 'DoFixReadonlyPermissions', 'cdecl', 1, 0, 'code',
         a_dofix, [True]),
    ]
    for key, name, conv, nargs, pop, kind, act, cstr in api:
        exe = side != 'ours'
        spec = {'name': name,
                'addr': addrs[key + ('_orig' if exe else '_ours')],
                'kind': kind if exe else ('iat' if key == 'gcwd' else 'code'),
                'conv': conv, 'nargs': nargs, 'pop': pop, 'action': act}
        if cstr:
            spec['arg_cstr'] = cstr
        m.add_stub(spec)
    return m


SETS = {
    'defaults': {},
    'getcwd-fail': {'cwd_ok': False},
    'cwd-empty': {'cwd': ''},
}
