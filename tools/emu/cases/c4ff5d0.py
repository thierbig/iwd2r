"""0x4FF5D0 CMessageEscapeArea::UnmarshalMessage -- read the 8-byte
wire back, translate (remotePlayerID, remoteObjectID) through the
remote object array into a local sprite id.

c4ff4b0's inverse with a Find translation step.  Ours
(src/CMessage.cpp:23118): cnt = CNetwork::SPEC_MSG_HEADER_LENGTH (=3,
ours CNetwork.cpp:77), remotePlayerID = *(PLAYER_ID*)(pData+3),
remoteObjectID = *(LONG*)(pData+7), cnt ends 11; then
g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(pid,
oid, &localObjectID) == TRUE -> m_targetId = localObjectID, else
m_targetId = INVALID_INDEX.  Exe (disasm 0x4FF5D0) matches
structurally: NULL assert (0x2b81 = 11137, ours cites 11137 -- same),
SPEC_MSG_HEADER_LENGTH read NATIVELY from [0x85e670] (both images
hold 3, no plant), wire reads [esi+edi] / [esi+edi+4], Find call
0x59B300 on receiver game+0x375A (exe's embedded
m_cRemoteObjectArray; ours' GetRemoteObjectArray() is inline ->
same lea shape), localObjectID = &stack slot reusing the consumed
pData arg, hit `mov eax,[esp+0x10]` -> [this+4], miss native
INVALID_INDEX [0x851878] -> [this+4], trailing cnt==dwSize assert
(0x2b98 = 11160, ours cites 11160 -- same), `mov eax,1; ret 8`.

Fixture: Find stub writes the local id THROUGH the stack-slot
pointer ('writes': [(2, [fid])], machine writes-through mechanic,
c4fe2e0 GD precedent); hit/miss rets 1/0.  Receiver seam: exe pad 0,
ours roa_pad = 0x375A - live m_cRemoteObjectArray offset (pad trick,
c4f9590/c4fe2e0 precedent).  m_targetId preseeded to a sentinel so
the recorded this-write lane carries the translation result.
"""
import struct

CASE = {
    'name': 'CMessageEscapeArea::UnmarshalMessage',
    'short': 'CMessageEscapeArea::UnmarshalMessage',
    'exe': 0x4FF5D0,
    'ours': 'CMessageEscapeArea::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageEscapeArea',
    'this_size': 0xC,
    'members': ('m_targetId', 'm_sourceId'),
    'extra': {
        'fd_orig': 0x59B300,
        'fd_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'strings': [],
    'field_mapped': True,
    'returns': 'u32',
    'sets': ['plain', 'find-miss', 'values-extreme', 'find-extreme',
             'zero-wire'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0xC)
    pdata_cell = blk_alloc(4)
    buf = blk_alloc(16)
    dwsize_cell = blk_alloc(4)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'val'),
                 ('dwSize', dwsize_cell, 4, 'val')])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB).
    EXE_ROA_IN_GAME = 0x375A  # CInfGame m_cRemoteObjectArray

    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        roa_off = (layout.our_offsets(pdb, 'CInfGame')
                   ['m_cRemoteObjectArray'][0])
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        roa_pad = EXE_ROA_IN_GAME - roa_off
    else:
        game_in_chitin, roa_pad = 0x1C54, 0

    # Message blob: vt dummy + sentinel members (m_targetId gets
    # overwritten by the translation -- the recorded write is the
    # point); wire payload at pData+3/+7 per SPEC_MSG_HEADER_LENGTH.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEAD0BEE))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['sid']))

    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 11))
    m.uc.mem_write(buf, b'\x11' * 16)
    m.uc.mem_write(buf + 3, struct.pack('<I', inp['pid']))
    m.uc.mem_write(buf + 7, struct.pack('<I', inp['oid']))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + roa_pad))

    fd = {'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
          'addr': addrs['fd_' + side], 'conv': 'thiscall',
          'nargs': 3, 'pop': 12}
    if inp['find'] == 'miss':
        fd['default'] = {'ret': 0}
    else:
        fd['default'] = {'writes': [(2, [inp['fid']])], 'ret': 1}
    m.add_stub(fd)

    return m


W = dict(pid=0x51, oid=0x1002, fid=0x333, sid=0x5678, find='hit')

SETS = {
    # Hit: m_targetId = fid from the Find write-through.
    'plain': dict(W),
    # Miss: m_targetId = native INVALID_INDEX (0xFFFFFFFF both images).
    'find-miss': dict(W, find='miss'),
    # Extreme wire values and a max positive LONG local id.
    'values-extreme': dict(W, pid=0x7F7F7F7F, oid=0x7F7F7F7F,
                           fid=0x7FFFFFFF),
    # Local id 0xFFFFFFFF round-trips through the write-through lane.
    'find-extreme': dict(W, fid=0xFFFFFFFF),
    # Zero wire: Find still decides, wire bytes stay pinned.
    'zero-wire': dict(W, pid=0, oid=0, fid=1),
}
