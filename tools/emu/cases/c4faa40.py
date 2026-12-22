"""0x4FAA40 CMessageColorUpdate::MarshalMessage -- share the target
object and emit pid + oid + the two applied-color list images.

The exe MarshalMessage (listing /tmp/t183/4FAA40.txt): NULL asserts on
pData/dwSize never fire (fixture plants both non-NULL); GetShare
do-while on SHARED/DENIED (id m_targetId [this+4], &out a caller stack
local, flags byte THREAD_ASYNCH [0x851873], timeout -1); on SUCCESS
reads m_remotePlayerID [obj+0x62] / m_remoteObjectID [obj+0x66]
directly, ReleaseShare, CColorRanges::Marshal 0x442E50 on this+0xC and
CColorEffects::Marshal 0x443050 on this+0x28, *dwSize = 0x10 + rangeSize
+ effectSize, STATICBUFFER assert vs dword global 0x8ABE0C (planted
0x4000 -- ours' STATICBUFFERSIZE is a compile-time constant), wire =
pid, oid, rangeSize, range bytes, effectSize, effect bytes, then both
Marshal buffers freed via operator delete 0x7FC984 when non-NULL; any
other share status: *dwSize = 0, no writes, no ReleaseShare.  The
trailing cnt == *dwSize assert holds by construction.  UtilAssert is
NOT stubbed and cannot fire.

Fixture: BOTH member lists planted EMPTY (head/tail/count/free/blocks
zero, c442e50 layout) so neither Marshal allocates (ours' Marshal:
*ppData = NULL, 0 when count is 0) -- the list image mechanics belong
to the CColorRanges/CColorEffects::Marshal units, already traced; the
ctor's copies are 0x4FA960's unit.  Operator new / operator delete are
stubbed on both sides as insurance (bump_new parity / no-op pop) --
ours frees via ??3@YAXPAXI@Z (scalar delete + size tag) vs the exe's
1-arg operator delete, and ours copies the two list images through the
CRT memcpy import (IAT stub, action 'copy') where the exe inlines rep
movsd/movsb -- an unbound IAT slot there derails into int3 padding
(0xc41f30), which is exactly what the first drafts hit.
Exe `ret 8` -- callee pops both stack args.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageColorUpdate::MarshalMessage',
    'short': 'CMessageColorUpdate::MarshalMessage',
    'exe': 0x4FAA40,
    'ours': 'CMessageColorUpdate::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageColorUpdate',
    'this_size': 0x44,
    'members': (),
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
        'new_orig': 0x7FC95B,           # ??2@YAPAXI@Z (scalar new)
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'del_orig': 0x7FC984,           # operator delete
        # ours: `delete buf` of the Marshal buffers lowered to
        # ??3@YAXPAXI@Z (scalar delete WITH size, MSVCRT:delete_scalar_size
        # -- the MarshalMessage call site pushes a 0x1 size tag).
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        # ours copies the two list images via the CRT memcpy import; the
        # exe inlines rep movsd/movsb (c4297c0 / c43b4e0 rule).
        'memcpy_ours': ('import', 'memcpy'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'void',
    'sets': ['plain', 'ids-extreme', 'share-miss', 'share-retry',
             'share-denied'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x44)
    pdata_cell = blk_alloc(4)
    buf = blk_alloc(32)
    dwsize_cell = blk_alloc(4)
    sprite = blk_alloc(0x80)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'ref'),
                 ('dwSize', dwsize_cell, 4, 'ref')])

    # Per-image layout seams (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).  c4fa370 precedent.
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

    # Message blob = `this`: vt dummy, m_targetId +4, two EMPTY
    # CTypedPtrLists at +0xC / +0x28 (fixed in both images; empty =
    # head/tail/count/m_pNodeFree/m_pBlocks zero, c442e50 layout).
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.uc.mem_write(this + 0x4, struct.pack('<I', inp['tid']))
    empty = struct.pack('<IIIII', 0, 0, 0, 0, 0)
    m.uc.mem_write(this + 0x0C, empty)
    m.uc.mem_write(this + 0x28, empty)

    # *pData = buf; *dwSize starts 0; wire buffer preseeded so a
    # one-sided store can not hide behind zeros.
    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 0))
    m.uc.mem_write(buf, struct.pack('<IIIIIIII', 0xBEEFBEEF, 0xBEEFBEEF,
                                    0xBEEFBEEF, 0xBEEFBEEF, 0xBEEFBEEF,
                                    0xBEEFBEEF, 0xBEEFBEEF, 0xBEEFBEEF))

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

    # Marshal-buffer allocation parity + no-op frees (both lists are
    # empty, so neither side should hit these; insurance only).
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'action': 'bump_new'})
    if side == 'ours':
        # ours: scalar delete with size tag (2nd arg = the 0x1 the call
        # site pushes); exe frees via 1-arg operator delete (above).
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 8,
                    'arg_masks': [None, None], 'default': {'ret': 0}})
        # ours copies the list images via the CRT memcpy import; the exe
        # inlines rep movsd/movsb (c4297c0 / c43b4e0 rule).
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'default': {'ret': 0}})

    return m


W = dict(tid=0x1234, pid=0x51, oid=0x1002, gs='ok')

SETS = {
    # Share hit on first try: buf = {pid, oid, 0, 0}, *dwSize = 0x10,
    # ReleaseShare, no buffer frees (both Marshal buffers NULL).
    'plain': dict(W),
    # Wire payload value coverage (zero and extreme ids).
    'ids-extreme': dict(W, tid=0xFFFFFFFF, pid=0, oid=0x7F7F7F7F),
    # GetShare returns a non-retry status (2): *dwSize = 0, buffer
    # keeps its preseed, no ReleaseShare.
    'share-miss': dict(W, gs='miss'),
    # SHARED twice then SUCCESS: two loop rounds, then the full path.
    'share-retry': dict(W, gs='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'share-denied': dict(W, gs='denied'),
}
