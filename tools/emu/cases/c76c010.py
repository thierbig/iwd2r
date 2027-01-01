"""0x76C010 CSpawnVar::CSpawnVar(CMemINIValue* pValue).

The spawn-variable constructor (368 bytes, thiscall, ret 4; this = CSpawnVar
= two CString cells mScope +0 and mLabel +4 in both builds, 8 bytes, no
vtable; src/CSpawn.cpp:1773). The exe body:

  - asserts pValue != NULL (UtilAssert 0x780C00 at 0x76C06C, noreturn);
  - CString Buffer = pValue->GetValue()  (copy ctor 0x7FC98F from pValue+8);
  - ScopeSeq = Buffer.Find(ScopeStr)     (0x7FAB62, ScopeStr = "::",
    0x8FA838 -> 0x8FA7xx; the search is a substring Find, not FindOneOf);
  - if ScopeSeq <= 0: mScope = "GLOBAL" (operator=(LPCTSTR) 0x7FCD57),
    mLabel = Buffer (operator=(const CString&) 0x7FCD07);
  - else assert (ScopeSeq + ScopeStr.GetLength()) < (Buffer.GetLength() - 1)
    (UtilAssert at 0x76C0D0); then mScope = Buffer.Left(ScopeSeq) (0x7FAA72)
    and mLabel = Buffer.Mid(ScopeSeq + ScopeStr.GetLength()) (0x7FA93D);
  - GetGlobalVariable(mScope, mLabel, 0) (0x4686C0, result unused).

Fixture: pValue is a 12-byte CMemINIValue {vptr +0, mName cell +4, mValue
cell +8}; its mValue cell points at a BLK blob holding the value text with
a valid CStringData header {nRefs=-1, len, len}. The ScopeStr static CString
object is planted with the same "::" blob on both sides (its init thunk
never ran in emu). The CString library calls are stubbed on both sides
under the same names with memory-level actions that keep the 4-byte
m_pchData representation honest (copy shares the source pointer; assign
copies the pointer; Left/Mid allocate a deterministic BLK blob and return
the sret cell in eax; operator=(LPCTSTR) copies the literal's bytes into a
deterministic blob). Writes to `this` (the two members) and the returned
mScope/mLabel contents are therefore compared directly. The exe's inline
default construction stores the value of 0x8C1758 (the afxEmptyString
pointer); it is planted as 0 and ours' member-init writes (out-of-line or
inlined EmptyData, an own-image pointer) are zeroed by vptr_norm, so both
sides' initial stores are the same 0/0 pair.

Not driven: a NULL pValue is the assert arm only (terminated at UtilAssert
on both sides with masked arguments); no other assert arm exists. Sets cover
the no-scope arm ("a:b" single colon, "", leading "::"), the split arm
("a::bcd", "scope::label"), the empty scope at index 0, the short-string
assert ("a::" and "::x"? see SETS) and the NULL assert.
"""

CASE = {
    'name': 'CSpawnVar::CSpawnVar',
    'short': 'SpawnVarCtor',
    'exe': 0x76C010,
    'ours': ('map', '??0CSpawnVar@@QAE@PAVCMemINIValue@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'scope_orig': 0x8FA838,
        'scope_ours': ('map', '?ScopeStr@@3VCString@@B'),
        'empty_orig': 0x8C1758,
        'ctor_copy_orig': 0x7FC98F,
        'ctor_copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ctor_default_ours': ('map', '??0CString@@QAE@XZ'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'find_orig': 0x7FAB62,
        'find_ours': ('map', '?Find@CString@@QBEHPBD@Z'),
        'left_orig': 0x7FAA72,
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'mid_orig': 0x7FA93D,
        'mid_ours': ('map', '?Mid@CString@@QBE?AV1@H@Z'),
        'assign_orig': 0x7FCD07,
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'assign_lit_orig': 0x7FCD57,
        'assign_lit_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gv_orig': 0x4686C0,
        'gv_ours': ('map', '?GetGlobalVariable@CGameAIBase@@SAPAVCVariable@@ABVCString@@0H@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    pval = blk_alloc(12)
    argcell = blk_alloc(4)
    arena = blk_alloc(0x2000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('pValue', argcell, 4, 'val')])
    cursor = [arena]

    def blob(text):
        at = (cursor[0] + 3) & ~3
        body = text + b'\0'
        m.uc.mem_write(at, p('<iii', -1, len(text), len(text)) + body)
        cursor[0] = at + 12 + len(body)
        return at + 12

    def text_at(char_ptr):
        if char_ptr == 0:
            return b''
        n = struct.unpack('<i', m.uc.mem_read(char_ptr - 8, 4))[0]
        return bytes(m.uc.mem_read(char_ptr, n))

    def cell_text(cell):
        return text_at(struct.unpack('<I', m.uc.mem_read(cell, 4))[0])

    def cstr(ptr):
        out = bytearray()
        while True:
            b = m.uc.mem_read(ptr + len(out), 1)[0]
            if b == 0:
                return bytes(out)
            out.append(b)

    def u32(addr):
        return struct.unpack('<I', m.uc.mem_read(addr, 4))[0]

    def put_cell(cell, val):
        m.uc.mem_write(cell, p('<I', val))
        m._rec_write(cell, 4, val)

    # Static ScopeStr and the exe's afxEmptyString pointer value.
    m.uc.mem_write(addrs['scope_' + side], p('<I', blob(b'::')))
    if side == 'orig':
        m.uc.mem_write(addrs['empty_orig'], p('<I', 0))

    if inp.get('null'):
        m.uc.mem_write(argcell, p('<I', 0))
    else:
        value = inp.get('value', '').encode('latin-1')
        valptr = blob(value)
        m.uc.mem_write(pval + 8, p('<I', valptr))
        m.uc.mem_write(pval + 4, p('<I', 0))
        m.uc.mem_write(argcell, p('<I', pval))

    # ---- CString model stubs (same names both sides; inline_ok by rec None) ----
    def stub(name, key, nargs, action, **kw):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key + '_' + side],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                    'action': action, **kw})

    def copy_ctor(_m, raw):
        put_cell(raw[0], u32(raw[1]))
        return raw[0], None

    def dtor(_m, raw):
        return 0, None

    def find(_m, raw):
        return cell_text(raw[0]).find(cstr(raw[1])), None

    def left(_m, raw):
        n = struct.unpack('<i', p('<I', raw[2]))[0]
        text = cell_text(raw[0])
        put_cell(raw[1], blob(text[:max(n, 0)]))
        return raw[1], None

    def mid(_m, raw):
        n = struct.unpack('<i', p('<I', raw[2]))[0]
        text = cell_text(raw[0])
        start = max(n, 0)
        put_cell(raw[1], blob(text[start:] if start < len(text) else b''))
        return raw[1], None

    def assign_copy(_m, raw):
        put_cell(raw[0], u32(raw[1]))
        return raw[0], None

    def assign_lit(_m, raw):
        put_cell(raw[0], blob(cstr(raw[1])))
        return raw[0], None

    def default_ctor(_m, raw):
        put_cell(raw[0], 0)
        return raw[0], None

    stub('CString::CString(copy)', 'ctor_copy', 1, copy_ctor)
    stub('CString::~CString', 'dtor', 0, dtor)
    stub('CString::Find', 'find', 1, find)
    stub('CString::Left', 'left', 2, left)
    stub('CString::Mid', 'mid', 2, mid)
    stub('CString::operator=', 'assign', 1, assign_copy)
    stub('CString::operator=(char const*)', 'assign_lit', 1, assign_lit)
    if side == 'ours':
        # Only ours can call its out-of-line default ctor for the two
        # members; the exe inlines those stores (see docstring).
        stub('CString::CString()', 'ctor_default', 0, default_ctor)

    # Compared non-inline stubs: the constructor tail's GetGlobalVariable and
    # the two assert sites.
    m.add_stub({'name': 'CGameAIBase::GetGlobalVariable', 'kind': 'code',
                'addr': addrs['gv_' + side], 'conv': 'cdecl', 'nargs': 3,
                'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl', 'nargs': 4,
                'pop': 0, 'noreturn': True, 'arg_masks': [0, 0, 0, 0],
                'default': {'ret': 0}})
    return m


SETS = {
    # no scope: single colon, Find("::") == -1 -> GLOBAL + whole value
    'single-colon': {'value': 'a:b'},
    # empty value: Find == -1 -> GLOBAL + ""
    'empty-value': {'value': ''},
    # leading "::" is index 0, not > 0 -> the no-scope arm keeps the whole text
    'leading-colons': {'value': '::abc'},
    # split arm: Find == 1, length check 3 < 5-1 passes -> mScope "a", mLabel "bcd"
    'split': {'value': 'a::bcd'},
    # longer scope and label
    'split-long': {'value': 'scope::label'},
    # several "::": Find returns the first, Mid takes everything after it
    'split-twice': {'value': 'one::two::three'},
    # short tail: Find == 1, 1+2 < 3-1 (2) fails -> the length assert
    'short-assert': {'value': 'a::'},
    # NULL pValue -> the pointer assert (UtilAssert at 0x76C06C)
    'null-value': {'null': True},
}
