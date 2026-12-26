"""0x59B300 CGameRemoteObjectArray::Find(DWORD remotePlayerID,
LONG remoteObjectID, LONG& localObjectID) -> BOOL, differential emu.

Hash-bucket lookup, 74 bytes, NO calls (exe Callees: None, and ours'
body is straight-line too): bucket = (remoteObjectID >> 16) & 0x7fff,
bounds-check bucket < m_nArraySize as SIGNED shorts (exe 0x59b30f
cmp/sub chain, ours src/CGameRemoteObjectArray.cpp:236), walk the
bucket chain (entry->pNext at +0xC) comparing entry->remotePlayerID
and entry->remoteObjectID straight, and on a hit store
entry->localObjectID through the reference arg (the compared write of
the run) and return TRUE; otherwise return FALSE with the reference
cell untouched.

The bucket mask corner is pinned: remoteObjectID 0x80020000 indexes
bucket (0x8002 & 0x7fff) = 2 -- the AND, not the raw >> 16, decides
the slot -- so that set's planted entry carries remoteObjectID
0x80020000 itself (the compare is the full dword, the mask only
picks the bucket).

Fixture (per side, deterministic blk order): this 8 bytes (m_pArray
at +0, m_nArraySize at +4 -- exe frozen, ours from the build PDB via
layout), an 8-slot bucket pointer array, 0x10 list entries.  No
stubs; the only compared write is the localObjectID reference cell
(pre-planted 0x5A5A, but the run's store overwrites it on hit sets).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::Find',
    'short': 'Find(DWORD remotePlayerID, LONG remoteObjectID, '
             'LONG& localObjectID) -> BOOL',
    'exe': 0x59B300,
    'ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cg = layout.our_offsets(pdb, 'CGameRemoteObjectArray')
        arr_off = cg['m_pArray'][0]
        size_off = cg['m_nArraySize'][0]
    else:
        arr_off, size_off = 0, 4

    this = blk_alloc(8)
    buck = blk_alloc(4 * 8)     # bucket pointer array (8 slots)
    e0 = blk_alloc(0x10)
    e1 = blk_alloc(0x10)
    e2 = blk_alloc(0x10)
    cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('rpid', blk_alloc(4), 4, 'val'),
                 ('roid', blk_alloc(4), 4, 'val'),
                 ('loid', cell, 4, 'ref')])
    m.uc.mem_write(this + arr_off, pack('<I', buck))
    m.uc.mem_write(this + size_off, pack('<H', inp['size']))
    m.uc.mem_write(cell, pack('<I', 0x5A5A))

    if inp['plant'] == 'one':
        m.uc.mem_write(buck + inp['slot'] * 4, pack('<I', e0))
        m.uc.mem_write(e0, pack('<IIII', inp['e_rpid'], inp['e_roid'],
                                inp['e_loid'], 0))
    elif inp['plant'] == 'chain':
        m.uc.mem_write(buck + inp['slot'] * 4, pack('<I', e1))
        m.uc.mem_write(e1, pack('<IIII', 0x00010000, 0x00020000, 5, e2))
        m.uc.mem_write(e2, pack('<IIII', 0x00010002, 0x00020002, 6, 0))

    m.set_arg('rpid', 0, pack('<I', inp['rpid']))
    m.set_arg('roid', 0, pack('<I', inp['roid']))
    return m


W = dict(rpid=0x00010000, roid=0x00020000, size=3,
         plant='one', slot=2, e_rpid=0x00010000, e_roid=0x00020000,
         e_loid=5)

SETS = {
    # direct hit in bucket 2: localObjectID cell written, TRUE
    'find-hit': dict(W),
    # entry player mismatch: FALSE, reference cell untouched
    'find-miss-player': dict(W, rpid=0x00010001),
    # entry object mismatch: FALSE, reference cell untouched
    'find-miss-roid': dict(W, roid=0x00020001),
    # second chain node matches: the pNext walk runs, cell = 6
    'find-chain-second': dict(W, plant='chain', rpid=0x00010002,
                              roid=0x00020002),
    # bucket 4 >= m_nArraySize 3: bounds-check FALSE before any walk
    'find-bucket-oob': dict(W, roid=0x00040000, plant='none'),
    # roid 0x80020000: bucket is (0x8002 & 0x7fff) = 2, and the planted
    # entry must carry the FULL 0x80020000 to hit
    'find-bucket-signmask': dict(W, roid=0x80020000, e_roid=0x80020000,
                                 e_loid=9),
    # bucket == m_nArraySize - 1 boundary: last legal slot hits
    'find-bucket-edge': dict(W, slot=2, roid=0x00020000),
    # m_nArraySize 0: every bucket is out of bounds
    'find-size-zero': dict(W, size=0, plant='none'),
}
