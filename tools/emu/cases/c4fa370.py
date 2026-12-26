"""0x4FA370 CMessageColorChange::MarshalMessage -- share the target
sprite and emit its 15-byte remote wire image (ids + 7 color bytes).

The exe MarshalMessage (listing /tmp/t183/4FA370.txt): NULL asserts on
pData/dwSize never fire (fixture plants both non-NULL); GetShare
do-while on SHARED/DENIED (id m_targetId [this+4], &out a caller
stack local, flags byte THREAD_ASYNCH [0x851873], timeout -1); on
SUCCESS reads the sprite's m_remotePlayerID [obj+0x62] and
m_remoteObjectID [obj+0x66] directly (no vcall), ReleaseShare,
*dwSize = 0xF, the STATICBUFFER assert (dword global 0x8ABE0C >= 0xF,
planted 0x4000 -- ours' STATICBUFFERSIZE is a compile-time constant in
CMessage.cpp), then stores pid, oid, and the 7 bytes at this+0xC as
dword+dword+word+byte; on any other status *dwSize = 0 with no buffer
writes and no ReleaseShare.  The trailing cnt == *dwSize assert is
dead (always 0xF == 0xF).  UtilAssert is NOT stubbed and cannot fire.

Fixture: the sprite blob is read-only scratch (IDs planted per side at
live PDB offsets for ours, 0x62/0x66 exe literals); m_colors is
written per side at its live PDB offset (exe 0xC); GetShare /
ReleaseShare ride the c405f60 chitin->game seam (receiver == game +
0x372C both sides); the wire buffer and *dwSize are compared blk
cells.  Exe `ret 8` -- callee pops both stack args.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageColorChange::MarshalMessage',
    'short': 'CMessageColorChange::MarshalMessage',
    'exe': 0x4FA370,
    'ours': 'CMessageColorChange::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageColorChange',
    'this_size': 0x14,
    'members': ('m_colors',),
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
    'sets': ['plain', 'ids-extreme', 'share-miss', 'share-retry',
             'share-denied'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x14)
    pdata_cell = blk_alloc(4)
    buf = blk_alloc(16)
    dwsize_cell = blk_alloc(4)
    sprite = blk_alloc(0x80)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'ref'),
                 ('dwSize', dwsize_cell, 4, 'ref')])

    off = ctx['off'][side]

    # Per-image layout seams (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).  c405a10 precedent.
    EXE_PID = 0x62          # CGameObject m_remotePlayerID
    EXE_OID = 0x66          # CGameObject m_remoteObjectID
    EXE_ARRAY_OFF = 0x372C  # CInfGame m_cObjectArray

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        import layout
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

    # Message blob = `this`: vt dummy, m_targetId +4, m_colors at its
    # live offset (0xC both images).
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.uc.mem_write(this + 0x4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + off['m_colors'], bytes(inp['colors']))

    # *pData = buf; *dwSize starts 0; wire buffer preseeded so a
    # one-sided store can not hide behind zeros.
    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 0))
    m.uc.mem_write(buf, struct.pack('<IIII', 0xBEEFBEEF, 0xBEEFBEEF,
                                    0xBEEFBEEF, 0xBEEFBEEF))

    # Sprite blob (read-only fixture data; nothing writes it at run).
    m.uc.mem_write(sprite + pid_off, struct.pack('<I', inp['pid']))
    m.uc.mem_write(sprite + oid_off, struct.pack('<I', inp['oid']))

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
          # ta byte: ours full ECX after a byte mov; &ppObj: caller-stack
          # slot differs, sprite delivered via writes (slot 2 = raw index 3)
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['gs'] == 'miss':
        gs['default'] = {'ret': 2}
    else:
        gs['default'] = {'writes': [(2, [sprite])], 'ret': 0}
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


W = dict(tid=0x1234, pid=0x51, oid=0x1002, gs='ok',
         colors=[0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77])

SETS = {
    # Share hit on first try: buf = {pid, oid, m_colors[0..6]},
    # *dwSize = 0xF, ReleaseShare.
    'plain': dict(W),
    # Wire payload value coverage (zero and extreme ids, saturated
    # colors).
    'ids-extreme': dict(W, tid=0xFFFFFFFF, pid=0, oid=0x7F7F7F7F,
                        colors=[0xFF] * 7),
    # GetShare returns a non-retry status (2): *dwSize = 0, buffer
    # keeps its preseed, no ReleaseShare.
    'share-miss': dict(W, gs='miss'),
    # SHARED twice then SUCCESS: two loop rounds, then the full path.
    'share-retry': dict(W, gs='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'share-denied': dict(W, gs='denied'),
}
