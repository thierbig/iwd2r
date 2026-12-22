"""0x5144D0 CMessageStoreDemand::Run().

    if (g_pChitin->cNetwork.GetSessionHosting()) {     (exe reads [g_pChitin
        g_pBaldurChitin->GetObjectGame()                +0x1033] inline, no call)
            ->DemandServerStore(m_store, FALSE);       (exe call 0x5ADC90)

g_pChitin (0x8CF6D8 orig / map ?g_pChitin@@3PAVCChitin@@A ours) points at
a CChitin block; the exe's hosting flag sits at +0x1033, ours' at
cNetwork + m_bIsHost (0x6E1) -- planted per side.  Ours additionally gets
a single-side ?GetSessionHosting@CNetwork@@QAEEXZ stub with inline_ok: in
case our build keeps the call out of line; when both inline it, the stub
never fires and the planted bytes drive the compare (c513e60 GetArea
pattern).  DemandServerStore is stubbed both sides (map-verified
'?DemandServerStore@CInfGame@@QAEXABVCResRef@@H@Z'), receiver masked out;
the CResRef& arg is &m_store = this+0xC, the same absolute address both
sides, so it compares raw.  g_pBaldurChitin -> m_pObjectGame planted per
side (game_shift not needed: nothing dereferences the game block).

Returns 'void' -- `virtual void Run()` (src/CMessage.h).
"""

import struct
from pathlib import Path

HOSTING_FLAG_ORIG = 0x1033   # exe: CChitin + 0x1033 == &cNetwork.m_bIsHost

CASE = {
    'name': 'CMessageStoreDemand::Run',
    'short': 'MessageStoreDemand::Run',
    'exe': 0x5144D0,
    'ours': 'CMessageStoreDemand::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreDemand',
    'this_size': 0x14,                      # vptr + base ids + m_store (CResRef 8)
    'members': ('m_targetId', 'm_sourceId', 'm_store'),
    'field_mapped': True,
    'extra': {'gchitin_orig': 0x8CF6D8,
              'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'gbc_orig': 0x8CF6DC,
              'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'demand_orig': 0x5ADC90,
              'demand_ours': ('map',
                              '?DemandServerStore@CInfGame@@QAEXABVCResRef@@H@Z'),
              'hosting_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        cnetwork = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        cnetwork += layout.our_offsets(pdb, 'CNetwork')['m_bIsHost'][0]
    else:
        chitin_game, cnetwork = 0x1C54, 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    chitin = blk_alloc(0x1100)
    chitin2 = blk_alloc(0x1C58)
    game = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14, [])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['m_store'], inp['resref'])            # 8 CResRef bytes
    m.uc.mem_write(chitin + HOSTING_FLAG_ORIG, struct.pack('<B', inp['hosting']))
    m.uc.mem_write(chitin + cnetwork, struct.pack('<B', inp['hosting']))
    m.uc.mem_write(chitin2 + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbc_' + side], struct.pack('<I', chitin2))
    if inp['hosting']:
        m.add_stub({'name': 'CInfGame::DemandServerStore', 'kind': 'code',
                    'addr': addrs['demand_' + side], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                    'arg_masks': [0, None, None]})
    # ours-only, both host states: dropped from the compared call sequence
    # when ours inlines GetSessionHosting like the exe does
    if side == 'ours':
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['hosting_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': inp['hosting']}})
    return m


SETS = {
    # hosting: DemandServerStore(&m_store, FALSE) fires
    'set1-hosting': dict(targetId=0x1234, hosting=1, resref=b'MYSTORE1'),
    # not hosting: body is a no-op, DemandServerStore never called
    'set2-not-hosting': dict(targetId=0x1234, hosting=0, resref=b'MYSTORE1'),
    # hosting with varied resref/ids
    'set3-hosting-varied': dict(targetId=-2, hosting=1,
                                resref=b'\xde\xad\xbe\xef\x01\x7f\x80\xff'),
}
