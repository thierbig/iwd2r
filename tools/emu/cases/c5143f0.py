"""0x5143F0 CMessageStoreDemand::MarshalMessage(pData, dwSize).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);     (never fires here)
    *dwSize = RESREF_SIZE;                            (exe `mov [esi], 8`)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);         (exe `cmp [0x8ABE0C], 8`)
    memcpy((*pData)[0..7], m_store.GetResRef(), 8);   (exe two dword movs)
    UTIL_ASSERT(cnt == *dwSize);                      (exe `cmp [esi], 8`)

No game graph at all -- the exe body touches no globals beyond the
file-static STATICBUFFERSIZE copy at 0x8ABE0C (ours const-folds it,
src/CMessage.cpp:49 `static const DWORD STATICBUFFERSIZE = 0x4000`),
so the case plants that dword orig-side only and stubs nothing:
CResRef::GetResRef runs real on both sides (exe 0x78AA20 out of line,
ours ?GetResRef@CResRef@@QBEPBEXZ), returning &m_store[0] = this+0xC.

c513800 shape (arg_blocks ref/ref) minus every stub -- the first
Callees:None case of the family; if either image fires an assert the
run dies on the un-backed 0x780C00 call, which is the tripwire.

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageStoreDemand::MarshalMessage',
    'short': 'MessageStoreDemand::Marshal',
    'exe': 0x5143F0,
    'ours': 'CMessageStoreDemand::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreDemand',
    'this_size': 0x14,                      # vptr + base ids + m_store (CResRef 8)
    'members': ('m_targetId', 'm_sourceId', 'm_store'),
    'field_mapped': True,
    # exe image-static copy of STATICBUFFERSIZE (0x4000); ours folds to a literal
    'extra': {'sbs_orig': 0x8ABE0C},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    ppdata = blk_alloc(0x40)                 # [0] -> wire buffer at +8
    dwsize = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['m_store'], inp['resref'])            # 8 CResRef bytes
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    if side == 'orig':
        m.uc.mem_write(addrs['sbs_orig'], struct.pack('<I', 0x4000))
    return m


SETS = {
    # plain resref lands on the wire, *dwSize = 8
    'set1-default': dict(targetId=0x1234, resref=b'MYSTORE1'),
    # varied resref bytes + negative id
    'set2-resref-varied': dict(targetId=-2, resref=b'\xde\xad\xbe\xef\x01\x7f\x80\xff'),
    # extreme wire: 0x00 / 0xFF rows stay byte-exact through the dword movs
    'set3-extreme': dict(targetId=0x7FFFFFFF, resref=b'\x00\xff' * 4),
}
