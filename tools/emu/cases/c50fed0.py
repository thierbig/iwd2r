"""0x50FED0 CMessageStoreAddItem::UnmarshalMessage emu case.

Wire decode (docs/evidence/50FDB0.md): m_store = the 8-byte resref at
pData+SPEC_MSG_HEADER_LENGTH (exe inlines the literal 3; ours reloads
the CNetwork::SPEC_MSG_HEADER_LENGTH static, seeded 3 on both sides).
CResRef::operator= runs natively on both sides.  Returns TRUE; closes
on UTIL_ASSERT(pData != NULL) (noreturn tripwire, contents masked).
NOTE: both sides omit the trailing cnt guard.

field_mapped plants m_store (preseeded 0xEE so the copy is visible);
inputs are identical, so the comparison watches this+0xC..0x13 and the
BOOL return.

Returns 'BOOL'.  Sets: 'ok'/'ok-alt' (two payload resrefs).
"""

import struct
from pathlib import Path

from layout import our_offsets

UTILASSERT = 0x780C00      # exe CUtil::UtilAssert

CASE = {
    'name': 'CMessageStoreAddItem::UnmarshalMessage',
    'short': 'StoreAddItem::Unmarshal',
    'exe': 0x50FED0,
    'ours': 'CMessageStoreAddItem::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreAddItem',
    'this_size': 0x28,
    'members': ('m_store', 'm_item'),
    'field_mapped': True,
    'returns': 'u32',   # BOOL (TRUE on the only reachable path)
    'extra': {
        'assert_orig': UTILASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        # ours reads the static (exe inlines the literal 3); seeded below
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        # ours' MakeUpper memset branch (embedded NUL) calls the CRT import
        'mset_ours': ('import', 'memset'),
    },
}

SETS = {
    'ok': dict(payload=b'\x01\x02\x03STORE001' + bytes(range(0x30, 0x44))),
    'ok-alt': dict(payload=b'\xAA\xBB\xCC\x00\x7F\x80\xFF\x01ABCDEF\x2B'
                        + b'\xDE\xAD\xBE\xEF\x55\xAA\x01\x80\x7F\xFF'
                          b'\x12\x34\x56\x78\x9A\xBC\xDE\xF0'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    data = blk_alloc(0x40)                  # wire payload
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pData', data, 0x40, 'ref')])
    m.uc.mem_write(data, inp['payload'])

    off = ctx['off'][side]
    m.set_this(off['m_store'], b'\xEE' * 8)
    m.set_this(off['m_item'], b'\xEE' * 0x14)

    if side == 'ours':
        # ours reloads CNetwork::SPEC_MSG_HEADER_LENGTH (exe inlines 3)
        m.uc.mem_write(addrs['spec_ours'], pack('<i', 3))
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['mset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True, 'default': {'ret': 0}})

    # UtilAssert(line, file, expr, extra): contents differ between the
    # sides' strings/lines; the row's semantics are the termination.
    # cdecl: callee pops nothing, the callers clean their own pushes
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'noreturn': True, 'default': {'ret': 0}})
    return m
