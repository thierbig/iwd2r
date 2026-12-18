"""Emu case 0x5842C0 CLUAConsole::AddTextArg.

96-byte helper: CStringArray::SetAtGrow(field_24.GetSize(), sArg) then field_C++.
Both sides call the out-of-line CStringArray::SetAtGrow(int, const CString&)
(exe 0x7FBB6A = MFC array_s.cpp: SetSize 0x7FBA21 when nIndex >= m_nSize,
then CString::operator= 0x7FCD07 on the slot; ours compat/mfc_array.cpp,
out of line for the same reason since the CArray layout fix).  It is a
compared no-op stub on both sides, so its args (field_24, nIndex read from
m_nSize, &sArg) and position in the call stream are compared, and the whole
0x40 this-block -- field_24's {vptr @0x24, m_pData @0x28, m_nSize @0x2C,
m_nMaxSize @0x30} included -- is in the compared window.  The grow/assign
body itself is MFC library code (covered by tests/test_array_map.cpp, not
by this case).  Other compared observables: the param-teardown dtor call
and the field_C bump.
"""
import struct

CASE = {
    'name': 'c5842c0',
    'short': 'AddTextArg',
    'exe': 0x5842C0,
    'ours': 'CLUAConsole::AddTextArg',
    'convention': 'thiscall',
    'this_class': 'CLUAConsole',
    'this_size': 0x40,
    'members': ('field_C',),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'sag_orig': 0x7FBB6A,  # CStringArray::SetAtGrow (MFC array_s.cpp)
        'sag_ours': ('map', '?SetAtGrow@CStringArray@@QAEXHABVCString@@@Z'),
        'dtor_orig': 0x7FCC1A,  # CString::~CString (exe thunk)
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

SETS = {
    'set1-orc': dict(word=b'orc'),
    'set2-empty': dict(word=b''),
    'set3-long': dict(word=b'spider isle'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    scratch = blk_alloc(8)
    blob = blk_alloc(12 + 0x40 + 8)

    data = inp['word']
    # this-window: the full 0x40 block, field_24's CStringArray included.
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('sArg', blob + 12, 4, 'ref')])

    # CStringData blob: [ptr-12] = nRefs/len/alloc, chars, NUL, zero slack.
    m.uc.mem_write(blob, struct.pack('<iii', 1, len(data), 0x40)
                   + data + b'\0' * 0x48)
    # field_24 = CStringArray, now the exe's MFC shape on BOTH sides since
    # ours' CArray was laid out to match (compat/mfc_array.h): vptr @0x24,
    # m_pData @0x28, m_nSize @0x2C (a COUNT), m_nMaxSize @0x30.  Size 0,
    # capacity 1: both sides read m_nSize as SetAtGrow's nIndex.
    m.uc.mem_write(this + 0x28, struct.pack('<III', scratch, 0, 1))

    # Both sides call the real out-of-line CStringArray::SetAtGrow (exe
    # 0x7FBB6A; ours compat/mfc_array.cpp): compared no-op stub, args
    # compared (field_24, nIndex = m_nSize, &sArg).
    m.add_stub({'name': 'sag', 'kind': 'code', 'addr': addrs['sag_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': 0}})
    m.add_stub({'name': 'dtor', 'kind': 'code', 'addr': addrs['dtor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    return m
