"""0x4FD6A0 CMessageDropPath::MarshalMessage -- share the target, emit
pid + oid only (8-byte wire).

c4fd3e0's Marshal shape with no payload: the exe (listing
/tmp/t185/4FD6A0.txt) has the same NULL assert pair (0x4fd6c5, dead
under the fixture), GetShare do-while (call 0x4fd6f2 -> 0x599a50, id
m_targetId [this+4], SUCCESS/SHARED/DENIED cells 0x85186C/0x851870/
0x851871), non-SUCCESS -> *dwSize = 0 @0x4fd723 with no ReleaseShare;
on SUCCESS reads m_remotePlayerID [obj+0x62] / m_remoteObjectID
[obj+0x66] (0x4fd73c/0x4fd740), ReleaseShare 0x4fd75a -> 0x599e70,
*dwSize = 8 @0x4fd75f, STATICBUFFER assert `cmp [0x8abe0c],8`
(0x4fd766 -- planted 0x4000, ours is a compile-time constant), wire =
remotePlayerID @0x4fd78e then remoteObjectID @+4 into *pData.  The
exe's `cnt == *dwSize` tail assert of other marshals is absent here
(no trailing compare); our source carries a NOTE about the missing
trailing control -- deliberate, kept, and the wire simply ends at
cnt=8 on both sides.

Fixture: c4fd3e0 verbatim with this_size 0xC (CMessageDropPath adds no
members; m_sourceId is never read and rides along as a preseeded
member), an 8-byte wire, *dwSize = 8, and no allocation on either
side (*pData is the caller's buffer).  Exe `ret 8` -- callee pops both
stack args.
"""
import struct

CASE = {
    'name': 'CMessageDropPath::MarshalMessage',
    'short': 'CMessageDropPath::MarshalMessage',
    'exe': 0x4FD6A0,
    'ours': 'CMessageDropPath::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageDropPath',
    'this_size': 0xC,
    'members': ('m_targetId', 'm_sourceId'),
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
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0xC)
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

    # Message blob: vt dummy + the two base members.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['tid']))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['sid']))

    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 0))
    m.uc.mem_write(buf, b'\xef\xbe\xef\xbe' * 8)

    m.uc.mem_write(obj + pid_off, struct.pack('<I', inp['pid']))
    m.uc.mem_write(obj + oid_off, struct.pack('<I', inp['oid']))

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
    # Share hit on first try: buf = {pid, oid}, *dwSize = 8,
    # ReleaseShare.
    'plain': dict(W),
    'values-extreme': dict(W, tid=0xFFFFFFFF, sid=0, pid=0,
                           oid=0x7F7F7F7F),
    'share-miss': dict(W, gs='miss'),
    'share-retry': dict(W, gs='retry'),
    'share-denied': dict(W, gs='denied'),
}
