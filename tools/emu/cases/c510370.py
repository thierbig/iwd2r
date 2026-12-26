"""0x510370 CMessageStoreRemoveItem::UnmarshalMessage emu case.

Wire decode (docs/evidence/510370.md): m_store/m_itemId = the two
8-byte resrefs at pData+3 and pData+0xB (CResRef::operator=(BYTE*)
runs natively on both sides, MakeUpper included), then field_1C/20/24
take the ZERO-EXTENDED BYTES at pData+0x13/0x17/0x1B (exe
0x5103C8/0x5103D5/0x5103DB mov cl/dl/al, byte ptr).  Returns TRUE;
closes on UTIL_ASSERT(pData != NULL) (noreturn, contents masked).
NOTE: both sides omit the trailing cnt guard.

Seams: SPEC_MSG_HEADER_LENGTH is a live static on BOTH sides here (exe
reloads [0x85E670], ours the CNetwork static) -- seeded 3/3.  ours'
MakeUpper memset branch (embedded NUL) binds the CRT memset import
(c50fdb0 rule).

Returns 'u32' (BOOL).  Sets: 'ok' (ascii payloads), 'byte-clamp'
(payload whose ints have nonzero upper bytes -- the case that caught
ours reading full dwords where the exe reads one byte).
"""

import struct

UTILASSERT = 0x780C00      # exe CUtil::UtilAssert
EXE_SPEC = 0x85E670        # exe CNetwork::SPEC_MSG_HEADER_LENGTH static

CASE = {
    'name': 'CMessageStoreRemoveItem::UnmarshalMessage',
    'short': 'StoreRemoveItem::Unmarshal',
    'exe': 0x510370,
    'ours': 'CMessageStoreRemoveItem::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreRemoveItem',
    'this_size': 0x28,
    'members': ('m_store', 'm_itemId', 'field_1C', 'field_20', 'field_24'),
    'field_mapped': True,
    'returns': 'u32',   # BOOL (TRUE on the only reachable path)
    'extra': {
        'assert_orig': UTILASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'spec_orig': EXE_SPEC,
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        # ours-only CRT seam (exe has its own static CRT)
        'mset_ours': ('import', 'memset'),
    },
}

SETS = {
    'ok': dict(payload=b'\x01\x02\x03STORE001ITEMID01'
                        b'\x2A\x00\x00\x00\x33\x00\x00\x00\x44\x00\x00\x00'),
    'byte-clamp': dict(payload=b'\xAA\xBB\xCCa b\tc d'   # hdr + resref 1
                               b'e f\x01\x02\x03'        # resref 2 (with NUL)
                               b'\x80\x7F\xFF\x01'       # int 1, upper kept
                               b'\x02\x03\x04\x05'
                               b'\x06\x07\x08\x09'),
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
    assert len(inp['payload']) >= 0x1C
    m.uc.mem_write(data, inp['payload'])

    off = ctx['off'][side]
    m.set_this(off['m_store'], b'\xEE' * 8)
    m.set_this(off['m_itemId'], b'\xEE' * 8)
    m.set_this(off['field_1C'], pack('<i', -1))
    m.set_this(off['field_20'], pack('<i', -1))
    m.set_this(off['field_24'], pack('<i', -1))

    # SPEC_MSG_HEADER_LENGTH is live on both sides here; seed 3/3
    m.uc.mem_write(addrs['spec_' + side], pack('<i', 3))
    if side == 'ours':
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
