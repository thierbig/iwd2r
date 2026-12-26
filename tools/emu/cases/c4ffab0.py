"""0x4FFAB0 CMessageExitDialogMode::UnmarshalMessage -- c4ff830's
Unmarshal (SPEC_MSG_HEADER_LENGTH skip, Find translation) plus two
extra wire byte lanes: m_bButtonPushed <- buf+8 (write to this+0xC)
and g_pBaldurChitin->m_pEngineWorld->field_1204 <- buf+9.  Wire
length 13 (3 header + pid + oid + 2 bytes), ret 8.

exe (disasm 0x4FFAB0): NULL assert cold 0x4ffacd -> 0x780c00 (line
0x2CF9); `mov esi,[0x85e670]` SPEC_MSG_HEADER_LENGTH 3 (native exe
0x85E670 == ours' cell, c4ff5d0 precedent); pid/oid reads at
[buf+3]/[buf+7], Find 0x59B300 on [0x8CF6DC]+0x1C54+0x375A
(CGameRemoteObjectArray) with the &localObjectID stack slot; hit ->
`mov [this+4],localObjectID` / miss -> INVALID_INDEX native
0x851878; `mov dl,[buf+8]; mov [this+0xC],dl` m_bButtonPushed
0x4ffb22; `mov dl,[buf+9]; mov [engine+0x1204],dl` field_1204
0x4ffb2e; trailing cnt==dwSize assert -> 0x780c00; ret 8.

Fixture: c4ff830 verbatim (separate game block, m_pObjectGame plant,
roa_pad receiver seam, Find write-through stack slot), plus the
CScreenWorld reached through the chitin m_pEngineWorld cell (exe
+0x1C88, ours live via PDB -- c4fe2e0 seam); the field_1204 cell is
preseeded per image at its own offset so the engine write lane lands
the same value (the buffer write then compares, not the cell).
Unmarshal args are `('pData',…,'val')/('dwSize',…,'val')` -- the
cells carry the planted buffer's address and dwSize's value (row 12
precedent).
"""
import struct

CASE = {
    'name': 'CMessageExitDialogMode::UnmarshalMessage',
    'short': 'header skip -> Find translation -> button/engine-world '
             'wire bytes -> ret TRUE',
    'exe': 0x4FFAB0,
    'ours': 'CMessageExitDialogMode::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageExitDialogMode',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_bButtonPushed'),
    'field_mapped': True,
    'extra': {
        'fd_orig': 0x59B300,
        'fd_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'strings': [],
    'returns': 'u32',
    'sets': ['plain', 'find-miss', 'values-extreme', 'find-extreme',
             'zero-wire'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x10)
    pdata_cell = blk_alloc(4)
    buf = blk_alloc(16)
    dwsize_cell = blk_alloc(4)
    game = blk_alloc(0x10)
    engine = blk_alloc(0x1210)          # fictive CScreenWorld (0x1204)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'val'),
                 ('dwSize', dwsize_cell, 4, 'val')])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB).
    EXE_ROA_IN_GAME = 0x375A  # CInfGame m_cRemoteObjectArray
    EXE_EW_IN_CHITIN = 0x1C88  # CBaldurChitin m_pEngineWorld
    EXE_F1204 = 0x1204  # CScreenWorld field_1204

    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        roa_off = (layout.our_offsets(pdb, 'CInfGame')
                   ['m_cRemoteObjectArray'][0])
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        roa_pad = EXE_ROA_IN_GAME - roa_off
        ew_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                        ['m_pEngineWorld'][0])
        f1204 = (layout.our_offsets(pdb, 'CScreenWorld')
                 ['field_1204'][0])
    else:
        game_in_chitin, roa_pad = 0x1C54, 0
        ew_in_chitin = EXE_EW_IN_CHITIN
        f1204 = EXE_F1204

    # Message blob: vt dummy + sentinel members (m_targetId gets
    # overwritten by the translation -- the recorded write is the
    # point; m_bButtonPushed is overwritten by the wire byte lane).
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEAD0BEE))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['sid']))
    m.set_this(off['m_bButtonPushed'], struct.pack('<B', 0x77))

    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 13))

    # Wire buffer (pData content): 3 header bytes, pid, oid, button
    # byte, engine-world byte.  cnt walks to 3+4+4+1+1 = 13 == dwSize.
    wire = (b'\x01\x02\x03'
            + struct.pack('<I', inp['pid'])
            + struct.pack('<I', inp['oid'])
            + struct.pack('<B', inp['bp'])
            + struct.pack('<B', inp['f1204']))
    assert len(wire) == 13
    m.uc.mem_write(buf, wire)

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + roa_pad))
    m.uc.mem_write(chitin + ew_in_chitin, struct.pack('<I', engine))
    m.uc.mem_write(engine + f1204, struct.pack('<B', 0x55))

    fd = {'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
          'addr': addrs['fd_' + side], 'conv': 'thiscall',
          'nargs': 3, 'pop': 12}
    if inp['find'] == 'miss':
        fd['default'] = {'ret': 0}
    else:
        fd['default'] = {'writes': [(2, [inp['fid']])], 'ret': 1}
    m.add_stub(fd)

    return m


W = dict(pid=0x51, oid=0x1002, fid=0x333, sid=0x5678, find='hit',
         bp=0x7, f1204=0x9)

SETS = {
    # Hit: m_targetId = fid from the Find write-through, button +
    # engine-world bytes from the wire.
    'plain': dict(W),
    # Miss: m_targetId = native INVALID_INDEX (0xFFFFFFFF both images).
    'find-miss': dict(W, find='miss'),
    # Extreme wire widths: pid/oid/button/engine byte raw lanes.
    'values-extreme': dict(W, pid=0xFFFFFFFF, oid=0x7FFFFFFF, bp=0xFF,
                           f1204=0xFF),
    # Hit with extreme localObjectID: m_targetId raw.
    'find-extreme': dict(W, fid=0xFFFFFFFF, oid=0xFFFFFFFF),
    # All-zero wire: pid 0, oid 0, bytes 0 -- Find still called.
    'zero-wire': dict(W, pid=0, oid=0, bp=0, f1204=0),
}
