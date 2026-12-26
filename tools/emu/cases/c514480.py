"""0x514480 CMessageStoreDemand::UnmarshalMessage(pData, dwSize).

    UTIL_ASSERT(pData != NULL);                       (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;           (exe `mov eax,[0x85E670]`)
    m_store = pData + cnt;                            (exe call 0x78AC50)
    return TRUE;                                      (no dwSize guard, both sides
                                                       -- ours' NOTE stays)

No game graph, no case stubs on the compare path: the CResRef assign runs
real on both sides (exe 0x78AC50, ours ??4CResRef@@QAE?AV0@PAE@Z 0x6f2980)
copying the 8 wire bytes from pData+cnt into m_store at this+0xC.  The
assign ends in MakeUpper, whose zero-fill tail calls CRT memset -- bound
ours-side as a plain iat 'fill' stub so the unbound import slot isn't
followed into image-tail garbage.  SPEC_MSG_HEADER_LENGTH
is a class static with an out-of-class definition, so both images may
emit/read it: planted per side (orig 0x85E670, ours via map symbol
'?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'); if either build const-folds
the read the extra is simply unused.

c513DE0 shape (UnmarshalMessage) minus the Find seam -- the m_store
assignment is the whole body.  A missing trailing-guard is a DELIBERATE
match: the exe has no `dwSize` check either (whole disasm read), so
ours' `// NOTE: Missing trailing guard.` is faithful, not a bug.

Returns 'BOOL' -- nonzero on success; both sides return 1.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageStoreDemand::UnmarshalMessage',
    'short': 'MessageStoreDemand::Unmarshal',
    'exe': 0x514480,
    'ours': 'CMessageStoreDemand::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreDemand',
    'this_size': 0x14,                      # vptr + base ids + m_store (CResRef 8)
    'members': ('m_targetId', 'm_sourceId', 'm_store'),
    'field_mapped': True,
    'extra': {'hdr_orig': 0x85E670,
              'hdr_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
              'mset_ours': ('import', 'memset')},   # MakeUpper zero-fill tail
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    pdata = blk_alloc(0x20)                  # 3 header bytes + 8 wire bytes
    dwsize = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pdata, 0x20, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['m_store'], b'\xcc' * 8)              # sentinel pre-state
    wire = b'\x01\x02\x03' + inp['resref'] + b'\x00' * 8
    m.uc.mem_write(pdata, wire)
    m.uc.mem_write(dwsize, struct.pack('<I', 0x20))
    m.uc.mem_write(addrs['hdr_' + side], struct.pack('<i', 3))
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['mset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True, 'default': {'ret': 0}})
    return m


SETS = {
    # plain resref lands in m_store, return TRUE
    'set1-default': dict(targetId=0x1234, resref=b'MYSTORE1'),
    # varied bytes + negative id
    'set2-resref-varied': dict(targetId=-2, resref=b'\xde\xad\xbe\xef\x01\x7f\x80\xff'),
    # 0x00/0xFF rows stay byte-exact through the assign
    'set3-extreme': dict(targetId=0x7FFFFFFF, resref=b'\x00\xff' * 4),
}
