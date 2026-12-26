"""0x4FD3E0 CMessageDoorStatus::MarshalMessage -- share the target door,
emit pid + oid + the four door-status payload bytes.

The exe (listing /tmp/t185/4FD3E0.txt): NULL asserts on pData/dwSize
never fire (fixture plants both non-NULL, 0x4fd405); GetShare do-while
on SHARED/DENIED (call 0x4fd432 -> 0x599A50, id m_targetId [this+4],
&ppObject a caller stack local, flags byte THREAD_ASYNCH [0x851873],
timeout -1) with SUCCESS 0x85186C / SHARED 0x851870 / DENIED 0x851871;
any other non-SUCCESS status: *dwSize = 0 (jne 0x4fd45d), no writes, no
ReleaseShare.  On SUCCESS reads m_remoteObjectID [obj+0x66] and
m_remotePlayerID [obj+0x62] directly, ReleaseShare 0x4fd49d ->
0x599E70, *dwSize = 0x11, STATICBUFFER assert `cmp [0x8abe0c],0x11`
(0x4fd4ac, assert 0x4fd4c6 -- planted 0x4000; ours' STATICBUFFERSIZE
is a compile-time constant), then the 17-byte wire into *pData:
remotePlayerID, remoteObjectID, m_bOpen byte [this+0x14], m_dwFlags
dword [this+0xC], m_trapActivated word [this+0x12], m_trapDetected
word [this+0x10]; the trailing cnt == *dwSize assert holds by
construction (0x4fd4ff cmp 0x11).  UtilAssert is NOT stubbed and
cannot fire.

Fixture: no allocation on either side -- *pData is the caller's buffer
(unlike CMessageColorUpdate::MarshalMessage, which per-image news a
list image; here both sides write the wire straight into *pData, so no
operator new/delete and no memcpy stub).  Exe `ret 8` -- callee pops
both stack args.  Member preseeds go through ctx['off'] per side
(field_mapped), never a pinned ours offset.
"""
import struct

CASE = {
    'name': 'CMessageDoorStatus::MarshalMessage',
    'short': 'CMessageDoorStatus::MarshalMessage',
    'exe': 0x4FD3E0,
    'ours': 'CMessageDoorStatus::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageDoorStatus',
    'this_size': 0x18,
    'members': ('m_targetId', 'm_dwFlags', 'm_trapDetected',
                'm_trapActivated', 'm_bOpen'),
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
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

    this = blk_alloc(0x18)
    pdata_cell = blk_alloc(4)
    buf = blk_alloc(32)
    dwsize_cell = blk_alloc(4)
    obj = blk_alloc(0x80)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'ref'),
                 ('dwSize', dwsize_cell, 4, 'ref')])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).  c4faa40 precedent.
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

    # Message blob = `this`: vt dummy + the five members (per side).
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['tid']))
    m.set_this(off['m_dwFlags'], struct.pack('<I', inp['flags']))
    m.set_this(off['m_trapDetected'], struct.pack('<H', inp['tdet']))
    m.set_this(off['m_trapActivated'], struct.pack('<H', inp['tact']))
    m.set_this(off['m_bOpen'], struct.pack('<B', inp['bopen']))

    # *pData = buf; *dwSize starts 0; wire buffer preseeded so a
    # one-sided store can not hide behind zeros.
    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 0))
    m.uc.mem_write(buf, b'\xef\xbe\xef\xbe' * 8)

    # Object blob (read-only fixture data; nothing writes it at run).
    m.uc.mem_write(obj + pid_off, struct.pack('<I', inp['pid']))
    m.uc.mem_write(obj + oid_off, struct.pack('<I', inp['oid']))

    # Globals seam (c405a10/c405f60); ours' constants map-resolved.
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
    else:
        suc, shr, den, ta = (addrs['suc_ours'], addrs['shr_ours'],
                             addrs['den_ours'], addrs['ta_ours'])
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))   # SUCCESS
    m.uc.mem_write(shr, bytes([4]))   # retry state 1
    m.uc.mem_write(den, bytes([5]))   # retry state 2
    m.uc.mem_write(ta, bytes([4]))    # THREAD_ASYNCH flag
    if side == 'orig':
        # Exe STATICBUFFER global (ours: compile-time constant).
        m.uc.mem_write(0x8ABE0C, struct.pack('<I', 0x4000))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: ours full ECX after a byte mov; &ppObject: caller-stack
          # slot differs, object delivered via writes (slot 2 = raw index 3)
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


W = dict(tid=0x1234, pid=0x51, oid=0x1002, bopen=1, flags=0x1F35,
         tdet=0x10, tact=0x99, gs='ok')

SETS = {
    # Share hit on first try: buf = {pid, oid, bOpen, flags, tAct, tDet},
    # *dwSize = 0x11, ReleaseShare.
    'plain': dict(W),
    # Wire payload value coverage (zero and saturated ids/flags).
    'values-extreme': dict(W, tid=0xFFFFFFFF, pid=0, oid=0x7F7F7F7F,
                           bopen=0xFF, flags=0xFFFFFFFF, tdet=0xFFFF,
                           tact=0xFFFF),
    # GetShare returns a non-retry status (2): *dwSize = 0, buffer
    # keeps its preseed, no ReleaseShare.
    'share-miss': dict(W, gs='miss'),
    # SHARED twice then SUCCESS: two loop rounds, then the full path.
    'share-retry': dict(W, gs='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'share-denied': dict(W, gs='denied'),
}
