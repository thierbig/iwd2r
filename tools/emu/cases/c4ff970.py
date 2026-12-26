"""0x4FF970 CMessageExitDialogMode::MarshalMessage -- c4ff710's Marshal
plus two wire byte lanes: m_bButtonPushed (this+0xC) and the engine
world cell g_pBaldurChitin->m_pEngineWorld->field_1204, and *dwSize is
10 (4+4+1+1).

exe (disasm 0x4FF970): NULL assert pair cold 0x4ff997 -> 0x780c00
(line 0x2CA2); GetShare 0x599A50 at 0x4ff9c4 with THREAD_ASYNCH from
the native 0x851873 cell, retried while the return equals the SHARED
(0x851870) / DENIED (0x851871) cells; hit: pid/oid from
game+0x62/+0x66 then ReleaseShare 0x599E70 on game+0x372C; miss:
`mov ebp,[0x851878]`/`xor ebx,ebx` 0x4ffA25; `mov [dwSize],0xa`
0x4ffa31; STATICBUFFER `cmp [0x8abe0c],0xa` 0x4ffa37 (exe reads the
static -- planted 0x4000 orig-side; ours folds its compile-time
constant, c4ff4b0 precedent); wire `mov [buf],ebx` pid / `mov
[buf+4],ebp` oid / `mov [buf+8],cl` <- [this+0xC] m_bButtonPushed
0x4ffa67 / `mov [buf+9],dl` <- [engine+0x1204] field_1204 0x4ffa84;
trailing `cmp [dwSize_cell],0xa` 0x4ffa87 -> 0x780c00.

Constants are NOT planted -- both images hold them natively and they
agree: 0x851870/0x851871/0x851878 = SHARED 4 / DENIED 5 /
INVALID_INDEX ffffffff, ours' ?SHARED@/?DENIED@/?INVALID_INDEX@
CGameObjectArray cells (c4ff4b0 precedent).

Fixture: c4ff710 verbatim, plus the CScreenWorld object reached
through the chitin m_pEngineWorld cell (exe +0x1C88, ours live via
PDB -- c4fe2e0 seam).  Ours' field_1204 is offset-pinned to the exe's
0x1204 by the CScreenWorld static_asserts, so both images read the
same preseeded byte (layout assert guards ours-side only).  Marshal
args are `('pData',…,'ref')/('dwSize',…,'ref')` -- out-params, the
callee reads/writes through the cells (row 11 precedent).
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageExitDialogMode::MarshalMessage',
    'short': 'GetShare loop -> pid/oid/byte/button wire (10) -> '
             'field_1204 wire byte',
    'exe': 0x4FF970,
    'ours': 'CMessageExitDialogMode::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageExitDialogMode',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_bButtonPushed'),
    'field_mapped': True,
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map',
                    '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject'
                    '@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'strings': [],
    'returns': 'void',
    'sets': ['plain', 'values-extreme', 'share-miss', 'share-retry',
             'share-denied'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x10)
    obj = blk_alloc(0x80)               # game object (pid/oid)
    pdata_cell = blk_alloc(4)           # *ppData cursor cell -> buf
    buf = blk_alloc(0x20)               # wire buffer (cell content)
    dwsize_cell = blk_alloc(4)          # dwSize out-cell
    engine = blk_alloc(0x1210)          # fictive CScreenWorld (0x1204)
    chitin = blk_alloc(0x1D00)          # covers exe m_pEngineWorld 0x1C88

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'ref'),
                 ('dwSize', dwsize_cell, 4, 'ref')])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).  c4f9590 precedent.
    EXE_PID = 0x62                      # CGameObject m_remotePlayerID
    EXE_OID = 0x66                      # CGameObject m_remoteObjectID
    EXE_EW_IN_CHITIN = 0x1C88           # CBaldurChitin m_pEngineWorld
    EXE_F1204 = 0x1204                  # CScreenWorld field_1204
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        pid_off = go['m_remotePlayerID'][0]
        oid_off = go['m_remoteObjectID'][0]
        ew_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                        ['m_pEngineWorld'][0])
        f1204 = (layout.our_offsets(pdb, 'CScreenWorld')
                 ['field_1204'][0])
    else:
        pid_off, oid_off = EXE_PID, EXE_OID
        ew_in_chitin = EXE_EW_IN_CHITIN
        f1204 = EXE_F1204

    # Message blob = `this`: vt dummy, m_targetId +4, m_sourceId +8,
    # m_bButtonPushed +0xC (byte).
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['tid']))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['sid']))
    m.set_this(off['m_bButtonPushed'], struct.pack('<B', inp['bp']))

    # Marshal out-seam (c4ff710): *ppData is the running cursor, so
    # the cell must hold the wire buffer's address; dwSize starts at
    # its input count (callee fills it).
    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 0))
    m.uc.mem_write(buf, b'\xef\xbe\xef\xbe' * 8)

    # Fake game object: pid/oid at per-image offsets (exe 0x62/0x66,
    # ours live).
    m.uc.mem_write(obj + pid_off, struct.pack('<I', inp['pid']))
    m.uc.mem_write(obj + oid_off, struct.pack('<I', inp['oid']))

    # Chitin seams: [chitin cell] = chitin object; m_pEngineWorld ->
    # the CScreenWorld (field_1204 preseeded at each image's own
    # offset below, so the wire byte compares via the buffer, not the
    # cell).
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + ew_in_chitin, struct.pack('<I', engine))

    # Engine world byte the exe folds into the wire (both sides read
    # the same preseeded cell).
    m.uc.mem_write(engine + f1204, struct.pack('<B', inp['f1204']))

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


W = dict(tid=0x1234, sid=0x5678, pid=0x51, oid=0x1002, gs='ok', bp=0x7,
         f1204=0x9)

SETS = {
    # Share hit on first try: wire = pid | oid | m_bButtonPushed |
    # field_1204, *dwSize = 10, ReleaseShare called.
    'plain': dict(W),
    # Extreme widths: pid/oid/bp/f1204 full raw lanes.
    'values-extreme': dict(W, tid=0xFFFFFFFF, oid=0xFFFFFFFF, bp=0xFF,
                           f1204=0xFF),
    # GetShare returns the miss status (2): wire pid 0, oid
    # INVALID_INDEX (native 0x851878), no release, button/field bytes
    # still marshalled.
    'share-miss': dict(W, gs='miss'),
    # SHARED twice then SUCCESS: two loop rounds, then the full path.
    'share-retry': dict(W, gs='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'share-denied': dict(W, gs='denied'),
}
