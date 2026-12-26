"""0x59B350 CGameRemoteObjectArray::ChangeControl(PLAYER_ID
oldRemotePlayerID, LONG oldRemoteObjectID, PLAYER_ID newRemotePlayerID,
LONG newRemoteObjectID, BOOLEAN bLocalControl) -> BOOL, differential emu.

376 bytes: CSingleLock on m_critSect (same critsect seam as c59b1c0:
fake per-side vtable at this+cs_off -- exe slots +0x0C/+0x14, ours
+4/+8 -- shared STUB_PAGE Lock/Unlock vstubs, exe CSingleLock helpers
0x7E6CBB/0x7E6CE2/0x7E6CF7 run NATIVE unstubbed).  Bucket lookup
(oldRemoteObjectID >> 16) & 0x7fff, signed-short bounds vs
m_nArraySize (+4), chain walk (pNext +0xC) matching
remotePlayerID/remoteObjectID.  On a hit: Add(iVar4, iVar5,
entry->localObjectID, 1) whose return IS the function return -- where
bLocalControl==1 rewrites the first two args to
(m_idLocalPlayer, entry->localObjectID) (exe 0x59b3xx via
DAT_008cf6d8+0x104c); when the hosting byte [chitin+0x1033]==1 it
takes the lock EXPLICITLY, operator new(0x16)s a control-change node
(stubbed paired, planted blk returned both sides -- size arg masked,
c5855b0 precedent), fills it (old/new ids + bLocalControl, pNext 0),
appends to the m_pControlsChanged list under m_nControlsChanged,
unlocks.  Return: Add's return on hit, FALSE on miss or out-of-range
bucket.

Ours' node ctor (declared default, src/CGameRemoteObjectArray.h:15)
runs natively on the ours side; every field is overwritten after it,
so final node bytes are ctor-value-independent.

Sets: local/remote hit (the two Add arg shapes), host-off (no node),
player/oid miss, out-of-range bucket, chain walk through a non-matching
first entry, append onto a pre-existing one-node list (tail path),
and addret=0 pinning Add-return propagation.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::ChangeControl',
    'short': 'ChangeControl(PLAYER_ID, LONG, PLAYER_ID, LONG, '
             'BOOLEAN) -> BOOL',
    'exe': 0x59B350,
    'ours': ('map', '?ChangeControl@CGameRemoteObjectArray@@QAEHIHIHE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 0x86,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'add_orig': 0x59AEF0,
        'add_ours': ('map', '?Add@CGameRemoteObjectArray@@QAEHIHHE@Z'),
        'nw_orig': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
    },
}

VT_LOCK = 0x800    # shared CSingleLock::Lock vstub (STUB_PAGE + this)
VT_UNLOCK = 0x810  # shared CSingleLock::Unlock vstub

W = dict(opid=0x00020001, ooid=0x00030002, npid=0x00040001,
         noid=0x00050002, blc=1, hosting=1, idlp=0x00010000,
         eloid=0x00030003, addret=1)

SETS = {
    'local-hit':    dict(W),
    'remote-hit':   dict(W, blc=0),
    'host-off':     dict(W, hosting=0),
    'miss-player':  dict(W, opid=0x00020009, miss=1),
    'miss-oid':     dict(W, ooid=0x00030009, miss=1),
    'out-of-range': dict(W, ooid=0x00090002),
    'chain-two':    dict(W, first_other=1),
    'append-tail':  dict(W, append=1),
    'addret-0':     dict(W, addret=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cg = layout.our_offsets(pdb, 'CGameRemoteObjectArray')
        arr_off = cg['m_pArray'][0]
        size_off = cg['m_nArraySize'][0]
        ncc_off = cg['m_nControlsChanged'][0]
        pcc_off = cg['m_pControlsChanged'][0]
        pcct_off = cg['m_pControlsChangedTail'][0]
        cs_off = cg['m_critSect'][0]
    else:
        arr_off, size_off = 0, 4
        ncc_off, pcc_off, pcct_off = 6, 8, 0xC
        cs_off = 0x66

    this = blk_alloc(0x86)
    vtbl = blk_alloc(0x10)
    buck = blk_alloc(4 * 8)
    e0 = blk_alloc(0x10)
    e1 = blk_alloc(0x10)
    node = blk_alloc(0x16)
    prev = blk_alloc(0x16)
    chitin = blk_alloc(0x1100)
    ra = blk_alloc(4)
    rb = blk_alloc(4)
    rc = blk_alloc(4)
    rd = blk_alloc(4)
    re = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x86,
                [('opid', ra, 4, 'val'), ('ooid', rb, 4, 'val'),
                 ('npid', rc, 4, 'val'), ('noid', rd, 4, 'val'),
                 ('blc', re, 4, 'val')])

    m.uc.mem_write(ra, pack('<I', inp['opid']))
    m.uc.mem_write(rb, pack('<I', inp['ooid']))
    m.uc.mem_write(rc, pack('<I', inp['npid']))
    m.uc.mem_write(rd, pack('<I', inp['noid']))
    m.uc.mem_write(re, bytes([inp['blc']]))

    m.uc.mem_write(this + arr_off, pack('<I', buck))
    m.uc.mem_write(this + size_off, pack('<H', 8))
    m.uc.mem_write(this + cs_off, pack('<I', vtbl))
    if side == 'orig':
        m.uc.mem_write(vtbl + 0x0C, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(vtbl + 0x14, pack('<I', STUB_PAGE + VT_UNLOCK))
    else:
        m.uc.mem_write(vtbl + 0x04, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(vtbl + 0x08, pack('<I', STUB_PAGE + VT_UNLOCK))

    # bucket 3 chain: [e0] or [e0 -> e1] (first_other) matching on e0/e1
    bucket = e0
    if inp.get('first_other'):
        e0rpid, e0roid = 0x00020009, inp['ooid']
        e1rpid = inp['opid']
        head = pack('<IIII', e0rpid, e0roid, 0x00000011, e1)
        tail = pack('<IIII', e1rpid, inp['ooid'], inp['eloid'], 0)
        m.uc.mem_write(e0, head)
        m.uc.mem_write(e1, tail)
    else:
        # miss sets: entry keeps the W-default ids while the ARGS carry
        # the changed value, so the compare genuinely fails
        if inp.get('miss'):
            rpid, roid = 0x00020001, 0x00030002
        else:
            rpid, roid = inp['opid'], inp['ooid']
        m.uc.mem_write(e0, pack('<IIII', rpid, roid, inp['eloid'], 0))
        e1 = None
    m.uc.mem_write(buck + 3 * 4, pack('<I', bucket))

    if inp.get('append'):
        # pre-existing one-node control-change list: append must touch
        # only prev->pNext (0x10), m_nControlsChanged and the tail
        m.uc.mem_write(prev,
                       pack('<IIIIIB', 0x00020002, 0x00030003, 0x00040004,
                            0x00050005, 0, 0x7F) + b'\0')
        m.uc.mem_write(this + ncc_off, pack('<H', 2))
        m.uc.mem_write(this + pcc_off, pack('<I', prev))
        m.uc.mem_write(this + pcct_off, pack('<I', prev))

    # CChitin blob: GetSessionHosting byte + m_idLocalPlayer (0x952+0x6E1/0x6FA)
    m.uc.mem_write(chitin + 0x1033, bytes([inp['hosting']]))
    m.uc.mem_write(chitin + 0x104C, pack('<I', inp['idlp']))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))

    # Add: verified callee (c59aef0); its 5 args and its RETURN are the
    # compared events (ChangeControl returns Add's return verbatim).
    m.add_stub({'name': 'Add', 'addr': addrs['add_' + side],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'default': {'ret': inp['addret']}})

    # operator new: fixed planted node both sides (c5855b0 precedent);
    # size arg masked -- the 0x16 allocation size is not under test.
    m.add_stub({'name': 'operator new', 'addr': addrs['nw_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': node}})

    # CSingleLock vstubs (c405e00/c59b1c0 seam): exe slots +0xC/+0x14,
    # ours +4/+8; exe CSingleLock wrappers run native unstubbed.
    m.add_stub({'name': 'CSingleLock_Lock', 'addr': STUB_PAGE + VT_LOCK,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'CSingleLock_Unlock', 'addr': STUB_PAGE + VT_UNLOCK,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 1}})

    if side == 'ours':
        m.add_watch({'name': 'CNetwork::GetSessionHosting',
                     'addr': addrs['gsh_ours'],
                     'conv': 'thiscall', 'nargs': 0,
                     'inline_ok': True})

    return m
