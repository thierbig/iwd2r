"""0x50FE30 CMessageStoreAddItem::MarshalMessage emu case.

Wire codec without the object dance (docs/evidence/50FE30.md):
*dwSize = RESREF_SIZE + sizeof(CCreatureFileItem) = 0x1C, then the
m_store resref (8 bytes via CResRef::GetResRef, runs natively on both
sides) and the m_item blob (0x14 bytes) are copied to the wire; closes
on UTIL_ASSERT(cnt == *dwSize).  NULL and STATICBUFFERSIZE asserts are
the noreturn tripwire.

Seams: the exe reloads CNetwork::STATICBUFFERSIZE from the dword
global 0x8ABE0C (ours: compile-time constant, planted orig-side only,
c4f9fd0 rule); UtilAssert contents masked (c50ff30 rule).  field_mapped
plants m_store/m_item via layout.our_offsets; both sides' inputs are
identical, so the comparison watches the wire bytes and *dwSize.

Returns 'void'.  Sets: 'ok'/'ok-alt' (two payload shapes, incl. a
resref with embedded 0x20s and maxed item words).
"""

import struct
from pathlib import Path

from layout import our_offsets

UTILASSERT = 0x780C00      # exe CUtil::UtilAssert
STATICBUFFER = 0x8ABE0C    # exe CNetwork::STATICBUFFERSIZE dword global

CASE = {
    'name': 'CMessageStoreAddItem::MarshalMessage',
    'short': 'StoreAddItem::Marshal',
    'exe': 0x50FE30,
    'ours': 'CMessageStoreAddItem::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreAddItem',
    'this_size': 0x28,
    'members': ('m_store', 'm_item'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'assert_orig': UTILASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

# the full wire payload the case expects both sides to emit
SETS = {
    'ok': dict(
        store=b'STORE001',
        item=bytes(range(0x10, 0x24))),
    'ok-alt': dict(
        store=b'A B\tCDEF',
        item=b'\xFF' * 4 + b'\x00\x01\x7F\x80' + b'\x55\xAA' * 6),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x20)                   # wire buffer, 0xBEEF preseed
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, pack('<I', buf))
    m.set_arg('dwSize', 0, pack('<I', 0xDEADBEEF))
    m.uc.mem_write(buf, b'\xEF\xBE' * 16)

    off = ctx['off'][side]
    assert len(inp['store']) == 8 and len(inp['item']) == 0x14
    m.set_this(off['m_store'], inp['store'])
    m.set_this(off['m_item'], inp['item'])

    if side == 'orig':
        # exe reloads STATICBUFFERSIZE from its dword global (ours:
        # compile-time constant in CMessage.cpp, c4f9fd0 rule)
        m.uc.mem_write(STATICBUFFER, pack('<I', 0x4000))

    # UtilAssert(line, file, expr, extra): contents differ between the
    # sides' strings/lines; the row's semantics are the termination.
    # cdecl: callee pops nothing, the callers clean their own pushes
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'noreturn': True, 'default': {'ret': 0}})
    return m
