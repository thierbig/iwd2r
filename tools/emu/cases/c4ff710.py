"""0x4FF710 CMessageStopEscapeArea::MarshalMessage -- share the
target, emit remotePlayerID + remoteObjectID (8-byte wire).

c4ff4b0's Marshal shape verbatim (CMessageStopEscapeArea is a bare
CMessage -- this_size 0xC, no payload members): the exe (disasm
0x4FF710) NULL assert pair (0x4ff737 -> UtilAssert 0x780c00, dead
under the fixture), GetShare do-while (call 0x4ff764 -> 0x599A50, id
m_targetId [this+4], receiver game+0x372C, retried on the SHARED/
DENIED cells 0x851870/0x851871, SUCCESS 0x85186C), miss ->
remoteObjectID = INVALID_INDEX (native read
`mov edi,[0x851878]` 0x4ff794) with remotePlayerID = 0 and NO
ReleaseShare; hit -> reads m_remoteObjectID [obj+0x66] and
m_remotePlayerID [obj+0x62], ReleaseShare 0x599E70, then
*dwSize = sizeof(PLAYER_ID) + sizeof(LONG) = 8, STATICBUFFER assert
against [0x8ABE0C] (`cmp [0x8abe0c],8` 0x4ff7d7; planted 0x4000 --
ours is a compile-time constant), wire = remotePlayerID @+0,
remoteObjectID @+4, trailing `cnt == *dwSize`
(`cmp [esi],8` 0x4ff804).  Exe-private line metadata for the cold
asserts (exe says 0x2B3F/11039-family ids where ours' evidence
reading cites 11247/11268/11288 -- assert stays cold either way,
c4fe100/c4ff4b0 precedent).  Ours (src/CMessage.cpp:25845) matches
structurally.  No source change.

Fixture: c4ff4b0 verbatim (c4fe100 Marshal shape with this_size
0xC, no entry/field_10 payload, a 16-byte wire and *dwSize = 8).
Status constants are NOT planted -- both images hold them natively
and they agree (SUCCESS 0 / SHARED 4 / DENIED 5 / THREAD_ASYNCH 0 at
exe .rdata 0x85186C/70/71/73 vs ours'
?SUCCESS@/?SHARED@/?DENIED@/?THREAD_ASYNCH@CGameObjectArray@@2EB
declared 0/4/5/0; c4fe2e0 native-read precedent).  Exe `ret 8` --
callee pops both stack args.
"""
import struct

CASE = {
    'name': 'CMessageStopEscapeArea::MarshalMessage',
    'short': 'CMessageStopEscapeArea::MarshalMessage',
    'exe': 0x4FF710,
    'ours': 'CMessageStopEscapeArea::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStopEscapeArea',
    'this_size': 0xC,
    'members': ('m_targetId', 'm_sourceId'),
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'strings': [],
    'field_mapped': True,
    'returns': 'void',
    'sets': ['plain', 'values-extreme', 'share-miss', 'share-retry',
             'share-denied'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0xC)
    pdata_cell = blk_alloc(4)
    buf = blk_alloc(16)
    dwsize_cell = blk_alloc(4)
    obj = blk_alloc(0x80)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'ref'),
                 ('dwSize', dwsize_cell, 4, 'ref')])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB).
    EXE_PID = 0x62          # CGameObject m_remotePlayerID
    EXE_OID = 0x66          # CGameObject m_remoteObjectID
    EXE_ARRAY_OFF = 0x372C  # CInfGame m_cObjectArray

    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        pid_off = go['m_remotePlayerID'][0]
        oid_off = go['m_remoteObjectID'][0]
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        pid_off, oid_off = EXE_PID, EXE_OID
        game_in_chitin, game_pad = 0x1C54, 0

    # Message blob: vt dummy + the two members the marshal reads.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['tid']))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['sid']))

    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 0))
    m.uc.mem_write(buf, b'\xef\xbe\xef\xbe' * 4)

    m.uc.mem_write(obj + pid_off, struct.pack('<I', inp['pid']))
    m.uc.mem_write(obj + oid_off, struct.pack('<I', inp['oid']))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    if side == 'orig':
        # STATICBUFFERSIZE global the exe's assert compares against;
        # ours folds it as a compile-time constant.
        m.uc.mem_write(0x8ABE0C, struct.pack('<I', 0x4000))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['gs'] == 'miss':
        gs['default'] = {'ret': 2}
    else:
        gs['default'] = {'writes': [(2, [obj])], 'ret': 0}
        if inp['gs'] == 'retry':
            gs['rets'] = [4, 4]
        elif inp['gs'] == 'denied':
            gs['rets'] = [4, 5]
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    return m


W = dict(tid=0x1234, sid=0x5678, pid=0x51, oid=0x1002, gs='ok')

SETS = {
    # Share hit on first try: buf = {remotePlayerID, remoteObjectID},
    # *dwSize = 8, ReleaseShare called.
    'plain': dict(W),
    # Extreme member values exercise every wire width.
    'values-extreme': dict(W, tid=0xFFFFFFFF, sid=0, pid=0x7F7F7F7F,
                           oid=0x7F7F7F7F),
    # Miss: remotePlayerID = 0, remoteObjectID = INVALID_INDEX
    # (native 0xFFFFFFFF both images), *dwSize = 8, NO ReleaseShare.
    'share-miss': dict(W, gs='miss'),
    # SHARED twice then SUCCESS: two loop rounds, then the wire.
    'share-retry': dict(W, gs='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'share-denied': dict(W, gs='denied'),
}
