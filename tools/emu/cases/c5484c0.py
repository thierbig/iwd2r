"""0x5484C0 CSearchBitmap::SnapshotInit(this, const BYTE* terrainTable,
BYTE* snapshotDynamicCost, BYTE sourceSide, BYTE snapshotPersonalSpace)
(thiscall, ret 0x10).

Null-checks both pointers (0x5484ED/0x5484F4 -> UtilAssert 0x780C00 with
__LINE__ 0x326; ours 0x7D2F02, undriven: no set passes NULL), stores
m_snapshotPersonalSpace +0xF3 / m_snapshotTerrainTable +0xC2 /
m_snapshotDynamicCost +0xBE / m_sourceSide +0xF2 (0x548533-0x548548 vs
ours 0x7D2E6D-0x7D2E8A), then CSingleLock(&m_critSect, FALSE) ->
Lock(INFINITE) -> memcpy(m_snapshotDynamicCost, m_pDynamicCost,
m_GridSquareDimensions.cx * m_GridSquareDimensions.cy) -> Unlock ->
~CSingleLock (exe 0x7E6CBB ctor / 0x7E6CE2 Lock / 0x7E6CF7 Unlock, called
twice; ours 0x7D2E60-0x7D2EEB with CSingleLock fully inlined and the
CSyncObject::Lock/Unlock dispatch at 0x7D2E98 / 0x7D2ED2 / 0x7D2EEB).

Compat divergence, stubbed away on both sides (inline_ok so neither lane
sees the lock traffic): the exe links MFC's CSingleLock (three direct
calls); ours' compat CSingleLock (compat/mfc_sync.h) inlines into
SnapshotInit and dispatches the lock through the CCriticalSection vptr,
whose Lock/Unlock land in std::recursive_mutex.  So the exe side stubs
MFC CSingleLock ctor/Lock/Unlock at 0x7E6CBB/0x7E6CE2/0x7E6CF7 and ours
stubs CCriticalSection::Lock/Unlock at their map symbols.  The vptr slot
+0xC6 is pre-planted with the SAME resolved value on both sides
(ours' ??_7CCriticalSection@@6B@): ours' inlined dispatch reads it to
reach the stubs, the exe's CSingleLock functions are stubbed so nothing
reads it, and the final states carry one equal dword at +0xC6.

memcpy: the exe inlines rep movs dwords + tail bytes (0x54856B-0x548582);
ours calls CRT _memcpy (0x7D2EC2) -> stubbed with action 'copy', which
performs and logs the copy.  Write granularity differs (one block write
vs dword/byte chunks), so the expected verdict is EQUAL(state).
"""

import struct

CASE = {
    'name': 'CSearchBitmap::SnapshotInit',
    'short': 'SearchBitmap::SnapshotInit',
    'exe': 0x5484C0,
    'ours': ('map', '?SnapshotInit@CSearchBitmap@@QAEXPBEPAEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': ('m_pDynamicCost', 'm_snapshotDynamicCost',
                'm_snapshotTerrainTable', 'm_critSect',
                'm_GridSquareDimensions', 'm_sourceSide',
                'm_snapshotPersonalSpace'),
    'field_mapped': True,
    'vptr_norm': False,
    'extra': {
        # exe: MFC's static CSingleLock (compat divergence, see above)
        'slo_ctor_orig': 0x7E6CBB,
        'slo_lock_orig': 0x7E6CE2,
        'slo_unlock_orig': 0x7E6CF7,
        # ours: the CSyncObject virtual targets the inlined dispatch reaches
        'csl_lock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
        'csl_unlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
        # ours: CRT memcpy (exe inlines rep movs)
        'memcpy_ours': ('map', '_memcpy'),
        # planted into BOTH sides' m_critSect so the states agree at +0xC6
        # and ours' dispatch resolves through its own vtable
        'vft_ours': ('map', '??_7CCriticalSection@@6B@'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    cx, cy = inp['cx'], inp['cy']
    this = blk_alloc(0xF4)
    table = blk_alloc(0x40)
    dst = blk_alloc(cx * cy)
    src = blk_alloc(cx * cy)
    side_arg = blk_alloc(4)
    psp_arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF4,
                [('terrainTable', table, 0x40, 'ref'),
                 ('snapshotDynamicCost', dst, cx * cy, 'ref'),
                 ('sourceSide', side_arg, 4, 'val'),
                 ('snapshotPersonalSpace', psp_arg, 4, 'val')])
    m.set_arg('terrainTable', 0, bytes((i * 11 + 9) & 0xFF for i in range(0x40)))
    fill = inp.get('fill')
    if fill is None:
        cells = bytes((i * 13 + 5) & 0xFF for i in range(cx * cy))
    else:
        cells = bytes([fill]) * (cx * cy)
    m.uc.mem_write(src, cells)
    m.set_arg('sourceSide', 0, struct.pack('<I', inp.get('side', 0)))
    m.set_arg('snapshotPersonalSpace', 0, struct.pack('<I', inp.get('psp', 0)))
    vft = addrs['vft_ours']
    m.set_this(off['m_critSect'], struct.pack('<I', vft))
    m.set_this(off['m_pDynamicCost'], struct.pack('<I', src))
    m.set_this(off['m_snapshotDynamicCost'], struct.pack('<I', dst))
    m.set_this(off['m_GridSquareDimensions'], struct.pack('<ii', cx, cy))
    if side == 'orig':
        m.add_stub({'name': 'CSingleLock::CSingleLock', 'kind': 'code',
                    'addr': addrs['slo_ctor_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 8, 'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                    'addr': addrs['slo_lock_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 4, 'ret': 'u32', 'inline_ok': True})
        m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                    'addr': addrs['slo_unlock_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 0, 'ret': 'u32', 'inline_ok': True})
    else:
        m.add_stub({'name': 'CCriticalSection::Lock', 'kind': 'code',
                    'addr': addrs['csl_lock_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 4, 'ret': 'u32', 'inline_ok': True})
        m.add_stub({'name': 'CCriticalSection::Unlock', 'kind': 'code',
                    'addr': addrs['csl_unlock_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 0, 'ret': 'u32', 'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'code',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    # 12 bytes: dword copies + a byte tail of 0
    'set1-base': dict(cx=4, cy=3),
    # byte stores of sourceSide/snapshotPersonalSpace at the extremes
    'set2-sides': dict(cx=4, cy=3, fill=0xFF, side=200, psp=255),
    # single byte
    'set3-single': dict(cx=1, cy=1, side=1, psp=1),
    # 14 bytes: dword copies + tail 2
    'set4-tail2': dict(cx=7, cy=2, side=3, psp=2),
    # 32 bytes: pure dword copies, tail 0
    'set5-dwords': dict(cx=8, cy=4, psp=5),
    # 15 bytes: tail 3, all-zero source
    'set6-tail3-zero': dict(cx=3, cy=5, fill=0x00, side=99, psp=7),
}
