"""0x4FCA10 CMessageDisplayTextRefSend::MarshalMessage(BYTE**, DWORD*).

    UTIL_ASSERT(pData && dwSize);                      (never fires; tag
                                                        0x2302 @0x4fcaf1 via
                                                        cmp [0x8abe0c],0x1d)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, -1); }
    while (rc == SHARED(4) || rc == DENIED(5));        (call 0x599a50
                                                        @0x4fca64; receiver
                                                        mov ecx,[edx+0x1c54]
                                                        + add ecx,0x372c
                                                        @0x4fcab2-0x4fcab8;
                                                        retry je 0x4fca2d
                                                        @0x4fca8a)
    if (rc == SUCCESS(0)) {
        remotePlayerID = pObject->[0x62]               (ebp @0x4fca9b)
        remoteObjectID = pObject->[0x66]               (ebx @0x4fca98)
        ReleaseShare(m_targetId, THREAD_ASYNCH, -1);   (0x599e70 @0x4fcabe,
                                                        success-only: the
                                                        miss path jumps
                                                        0x4fcacd past it)
    } else {                                           (@0x4fcac5)
        remotePlayerID = 0                             (xor ebp,ebp)
        remoteObjectID = [0x851878] = INVALID_INDEX    (ebx)
    }
    *dwSize = 0x1d;                                    (@0x4fcad1: 29 bytes
                                                        = 7 dwords + BOOLEAN)
    assert STATICBUFFERSIZE([0x8abe0c]) >= 0x1d        (jae; never fires)
    wire[0x00] = remotePlayerID                        ([ecx] = ebp)
    wire[0x04] = remoteObjectID                        ([ecx+4] = ebx)
    wire[0x08] = m_name          [esi+0xc]
    wire[0x0c] = m_text          [esi+0x10]
    wire[0x10] = m_nameColor     [esi+0x14]
    wire[0x14] = m_textColor     [esi+0x18]
    wire[0x18] = m_marker        [esi+0x1c]
    wire[0x1c] = (BYTE) m_moveToTop                    ([esi+0x20], byte
                                                        store @0x4fcb2f)
    assert *dwSize == 0x1d                             (tag 0x232b
                                                        @0x4fcb50; never
                                                        fires)
    ret 8                                              (stdcall tail; 2
                                                        stack args)

Evidence 4FCA10.md.  Same GetShare machinery as 4FBE00 (pObject delivered
through the masked ppObj stack slot, arg_masks index 3 == 0); unlike
4FBE00 the body ALWAYS writes the wire (miss path sends pid=0 /
oid=INVALID_INDEX), so the miss set's flip is observable in the compared
buffer bytes and in ReleaseShare's call record (present on hit, absent on
miss).  Scripted retry sets (rets DENIED/SHARED then SUCCESS) pass the
ppObj write through 'rets_writes' -- a scripted call bypasses 'default'
entirely, so the hit-path write must be restated per scripted call.
this is 0x24 on both sides (fields end at +0x21 incl. the BOOLEAN at
+0x20; +0x21..+0x23 padding fixture-zero both sides, ctor never runs).

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe constant; ours resolved live)
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER_ORIG = 0x62     # m_remotePlayerID (exe; ours resolved live)
POBJ_OBJECT_ORIG = 0x66     # m_remoteObjectID (exe; ours resolved live)

CASE = {
    'name': 'CMessageDisplayTextRefSend::MarshalMessage',
    'short': 'Send::MarshalMessage',
    'exe': 0x4FCA10,
    'ours': ('map',
             '?MarshalMessage@CMessageDisplayTextRefSend@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageDisplayTextRefSend',
    'this_size': 0x24,                      # fields end at +0x21 both sides
    'members': ('m_targetId', 'm_sourceId', 'm_name', 'm_text',
                'm_nameColor', 'm_textColor', 'm_marker', 'm_moveToTop'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        go = layout.our_offsets(pdb, 'CGameObject')
        pid_off = go['m_remotePlayerID'][0]
        oid_off = go['m_remoteObjectID'][0]
        game_shift = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = CHITIN_GAME_ORIG, GAME_ARRAY_ORIG
        pid_off, oid_off = POBJ_PLAYER_ORIG, POBJ_OBJECT_ORIG
        game_shift = 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    ppdata = blk_alloc(0x40)     # *ppData = buffer at ppdata+8 (29 bytes)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x2000)   # covers ours m_pObjectGame offset too
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)       # m_remote*ID near +0x62/+0x66 both layouts
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['tgt']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # unread
    m.set_this(off['m_name'], struct.pack('<I', inp['name']))
    m.set_this(off['m_text'], struct.pack('<I', inp['text']))
    m.set_this(off['m_nameColor'], struct.pack('<I', inp['ncolor']))
    m.set_this(off['m_textColor'], struct.pack('<I', inp['tcolor']))
    m.set_this(off['m_marker'], struct.pack('<I', inp['marker']))
    m.set_this(off['m_moveToTop'], struct.pack('<B', inp['mtt']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(ppdata + 8, b'\xEE' * 0x20)   # wire garbage: hits regs
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + pid_off, struct.pack('<i', inp['pid']))
    m.uc.mem_write(pobj + oid_off, struct.pack('<i', inp['oid']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, 0, None]}   # BYTE flag; ppObj slot
                                                      # address is per-image
    if inp.get('retry'):
        gs['rets'] = list(inp['retry'])     # e.g. [5, 0]: DENIED, SUCCESS
        # a scripted call bypasses 'default': restate the ppObj write per
        # scripted call, consumed in lockstep with 'rets'
        gs['rets_writes'] = [[(2, [pobj])]] * len(inp['retry'])
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # hit: remote ids on the wire + full display field set, m_moveToTop = 1
    'set1-hit': dict(tgt=0x1234, pid=0x11111111, oid=0x22222222,
                     name=0x2A0100, text=0x2A0200, ncolor=0x11, tcolor=0x22,
                     marker=0x33, mtt=1, hit=True, retry=()),
    # FLIP: SHARED exhausts retry -> miss path: wire pid=0, oid=-1, NO
    # ReleaseShare call record, *dwSize still 0x1d
    'set2-miss': dict(tgt=0x4002, pid=0xBEEF, oid=-700,
                      name=0x2A0101, text=0x2A0201, ncolor=0x44, tcolor=0x55,
                      marker=0x66, mtt=0, hit=False, retry=()),
    # DENIED once then SUCCESS (loop back to GetShare; scripted writes)
    'set3-retry-denied': dict(tgt=-2, pid=0x7FFFFFFF, oid=-0x80000000,
                              name=0x2A0102, text=0x2A0202, ncolor=0x77,
                              tcolor=0x88, marker=0x99, mtt=1,
                              hit=True, retry=(5, 0)),
    # SHARED once then SUCCESS (the other retry code)
    'set4-retry-shared': dict(tgt=-3, pid=-1, oid=0x40000000,
                              name=0x2A0103, text=0x2A0203, ncolor=0xAA,
                              tcolor=0xBB, marker=0xCC, mtt=0,
                              hit=True, retry=(4, 0)),
    # all-zero fields + m_moveToTop = 0: byte lane at wire+0x1c observes 0
    'set5-zero': dict(tgt=0, pid=0, oid=0, name=0, text=0, ncolor=0,
                      tcolor=0, marker=0, mtt=0, hit=True, retry=()),
}
