"""0x437390 CBaldurMessage::OnTimeChangeToServer(nMsgFrom, pData, dwSize)
-> BOOLEAN.

The HOST-side time-change receiver (survey row 38; ours
src/CMessage.cpp:7296, evidence docs/evidence/437390.md) -- the
0x4371B0 shape with the HOST arm of the gate and one stubbed call:

    HOST gate: [chitin+0x1032] != 0 AND [chitin+0x1033] != 0, else
        FALSE (exe 0x43739b test / 0x4373a5 test cl,cl -- note
        != FALSE, the mirror of the client receivers' != 1) -- both
        byte reads REAL both sides (c4352a0 rule).
    payload: gameTime = dword [pData + SPEC_MSG_HEADER_LENGTH].  The
        exe reads the offset through the image global [0x85E670]
        (0x4373a9, asserted == 3 live so ours' literal 3 is the same
        read); ours uses the literal.  Reads only.
    dispatch: GetObjectGame + GetWorldTimer inlined on the exe (slot
        read 0x4373bb, add 0x1b78 at 0x4373c2); ours calls its real
        one-liners (ours-only inline_ok stubs, c436440 pattern).
    call: CTimerWorld::AdvanceCurrentTime(gameTime) -- stubbed both
        sides (exe 0x54EDE0 / ours map), receiver = infgame+0x1B78
        (the embedded m_worldTime subobject) compared FULL, arg
        compared FULL (0 and 0x7FFFFFFF prove the full dword).
    return TRUE (bails FALSE).  nMsgFrom/dwSize never read either
    side; no memory writes either side.

No CString, no watched lanes.  Layout asserted against ours' PDB per
side (guards 0x1032/0x1033, m_pObjectGame 0x1C54, m_worldTime
0x1B78); exe constants frozen from the listing.

Expected verdicts: all five sets EQUAL -- no DIFF/ERROR tolerated.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost
OBJGAME_REL = 0x1C54     # CBaldurChitin::m_pObjectGame
GTIMER_REL = 0x1B78      # CInfGame::m_worldTime (embedded CTimerWorld)
HDRLEN = 0x85E670        # CNetwork::SPEC_MSG_HEADER_LENGTH (dword == 3)

CASE = {
    'name': 'CBaldurMessage::OnTimeChangeToServer',
    'short': 'OnTimeChangeToServer',
    'exe': 0x437390,
    'ours': ('map', '?OnTimeChangeToServer@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbchitin': 0x8CF6DC,
        'gbchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'objgame_ours': ('map',
                         '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'wtimer_ours': ('map', '?GetWorldTimer@CInfGame@@QAEPAVCTimerWorld@@XZ'),
        'act_ours': ('map', '?AdvanceCurrentTime@CTimerWorld@@QAEXI@Z'),
    },
}

CASE['extra']['act'] = 0x54EDE0    # CTimerWorld::AdvanceCurrentTime(ULONG)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        ch = layout.our_offsets(pdb, 'CChitin')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        ig = layout.our_offsets(pdb, 'CInfGame')
        net_rel = ch['cNetwork'][0]
        assert net_rel == NET_REL
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST
        assert bc['m_pObjectGame'][0] == OBJGAME_REL
        assert ig['m_worldTime'][0] == GTIMER_REL

    BLK_PTR[0] = BLK_LO
    # ONE chitin blob for BOTH globals (CBaldurChitin IS-A CChitin,
    # c436b60/c436ef0 pattern); body spans the payload dword at +3
    chitin = blk_alloc(0x1C90)
    body = blk_alloc(0x10)
    msgblk = blk_alloc(4)
    idblk = blk_alloc(4)
    dszblk = blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nMsgFrom', idblk, 4, 'val'),
                 ('pData', msgblk, 4, 'val'),
                 ('dwSize', dszblk, 4, 'val')])

    # the AdvanceCurrentTime receiver lives in the emu HEAP (c4371b0 rule)
    infgame = m.preseed_heap(0x1B80, b'\0' * 0x10, 0)
    gtimer = infgame + GTIMER_REL

    # -- plants -------------------------------------------------------------
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['nmsgfrom']))
    m.set_arg('pData', 0, struct.pack('<I', body))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))
    m.uc.mem_write(body + 3, struct.pack('<I', inp['gtime']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(chitin + OBJGAME_REL, struct.pack('<I', infgame))
    # context: the exe derives the payload offset from this image global
    # (0x4373a9); ours hardcodes the same value -- assert the mapped image
    # really holds 3 (c4361d0/c436b60 rule)
    if side == 'orig':
        assert m.uc.mem_read(HDRLEN, 4) == struct.pack('<I', 3)

    # -- stubs --------------------------------------------------------------
    # ours-only: the exe inlines both slot reads (0x4373bb, add 0x4373c2),
    # ours calls its real one-liners -- ret the planted targets so EVERY
    # call lands there ('default', not 'rets': no CSE across the real call)
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': a('objgame'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0],
                    'default': {'ret': infgame}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetWorldTimer', 'kind': 'code',
                    'addr': a('wtimer'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0],
                    'default': {'ret': gtimer}, 'inline_ok': True})
    # AdvanceCurrentTime(gameTime): receiver + arg compared FULL
    m.add_stub({'name': 'CTimerWorld::AdvanceCurrentTime', 'kind': 'code',
                'addr': a('act'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    return m


W = dict(open=1, host=1, nmsgfrom=1, dwsize=8, gtime=12345)

SETS = {
    # session closed -> FALSE, no call
    'closed': dict(W, open=0),
    # not host -> FALSE (host-side receiver)
    'not-host': dict(W, host=0),
    # plain time change
    'act-mid': dict(W),
    # zero: proves the arg is read, not a constant
    'act-0': dict(W, gtime=0),
    # high dword: proves the full 32-bit arg compare
    'act-big': dict(W, gtime=0x7FFFFFFF),
}
