"""0x4371B0 CBaldurMessage::OnTimeSynchBroadcast(nMsgFrom, pData, dwSize)
-> BOOLEAN.

The client-side time-synch receiver (survey row 37; ours
src/CMessage.cpp:7232, evidence docs/evidence/4371B0.md) -- the
0x436610 shape plus real state writes:

    CLIENT gate (same as OnRestAnnounce): [chitin+0x1032] != 0 AND
        [chitin+0x1033] != 1, else FALSE -- both byte reads REAL both
        sides (c4352a0 rule).
    payload: nGameTime = dword [pData + SPEC_MSG_HEADER_LENGTH] and
        bForceSynch = pData[HDRLEN + 4] (exe 0x4371c8 mov
        eax,[0x85e670] / 0x4371d2 mov bl,[eax+ecx+4] / 0x4371da mov
        esi,[eax+ecx]); the image global is asserted == 3 live so
        ours' literal 3 is the same read.  Reads only.
    update gate: bForceSynch == 1 OR old < nGameTime - 5 OR
        nGameTime + 5 < old (exe 0x4371f3 loads the tolerance byte
        [0x84EC45], asserted == 5 live, vs ours' literal 5; unsigned
        compares 0x4371fe/0x437200 jb and 0x437204/0x437206 jbe).
        CTimerWorld::m_gameTime lives at [pGame + 0x1B78] (exe
        0x4371e8 lea ecx,[eax+0x1b78] / 0x437208 mov [ecx],esi) --
        the embedded m_worldTime subobject, first member m_gameTime.
    on update: m_gameTime = nGameTime, then
        CTimerWorld::CheckForTriggerEventPast() -- stubbed both sides
        (exe 0x54F080 / ours map), receiver compared FULL (the
        infgame+0x1B78 heap address).
    force only: CScreenWorld::m_deltaTime (exe 0x437214 [gbchitin+
        0x1c88] / 0x437221 mov [ecx+0x10da],esi) = nGameTime - OLD
        m_gameTime (edi holds the pre-update value even when the
        update path ran).
    return TRUE (bails FALSE).  nMsgFrom/dwSize never read either
    side.

infgame and world live in the emu HEAP (preseed_heap, region 'heap')
-- not blk_alloc 'other' -- so the m_gameTime and m_deltaTime writes
are kept and compared EXACTLY by the write-sequence compare: the
within set proves the skip (no write, no call, old value survives in
final state), the drift sets prove the update without a delta write,
the force set proves both writes with delta = nt - old.

GetObjectGame and GetWorldTimer are inlined on the exe (slot read at
0x4371e2, direct lea at 0x4371e8); ours calls its real one-liners
(ours-only inline_ok stubs, c436440 pattern).

No CString, no watched lanes.  Layout asserted against ours' PDB per
side (guards 0x1032/0x1033, m_pObjectGame 0x1C54, m_pEngineWorld
0x1C88, m_worldTime 0x1B78, m_gameTime 0x0, m_deltaTime 0x10DA); exe
constants frozen from the listing.

Expected verdicts: all six sets EQUAL -- no DIFF/ERROR tolerated.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost
OBJGAME_REL = 0x1C54     # CBaldurChitin::m_pObjectGame
WORLD_REL = 0x1C88       # CBaldurChitin::m_pEngineWorld
GTIMER_REL = 0x1B78      # CInfGame::m_worldTime (embedded CTimerWorld)
GAMETIME_REL = 0x0       # CTimerWorld::m_gameTime
DELTA_REL = 0x10DA       # CScreenWorld::m_deltaTime
HDRLEN = 0x85E670        # CNetwork::SPEC_MSG_HEADER_LENGTH (dword == 3)
TOL = 0x84EC45           # drift tolerance byte == 5

CASE = {
    'name': 'CBaldurMessage::OnTimeSynchBroadcast',
    'short': 'OnTimeSynchBroadcast',
    'exe': 0x4371B0,
    'ours': ('map', '?OnTimeSynchBroadcast@CBaldurMessage@@QAEEHPAEI@Z'),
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
        'cefp_ours': ('map', '?CheckForTriggerEventPast@CTimerWorld@@QAEXXZ'),
    },
}

CASE['extra']['cefp'] = 0x54F080    # CTimerWorld::CheckForTriggerEventPast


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
        ct = layout.our_offsets(pdb, 'CTimerWorld')
        sw = layout.our_offsets(pdb, 'CScreenWorld')
        net_rel = ch['cNetwork'][0]
        assert net_rel == NET_REL
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST
        assert bc['m_pObjectGame'][0] == OBJGAME_REL
        assert bc['m_pEngineWorld'][0] == WORLD_REL
        assert ig['m_worldTime'][0] == GTIMER_REL
        assert ct['m_gameTime'][0] == GAMETIME_REL
        assert sw['m_deltaTime'][0] == DELTA_REL

    BLK_PTR[0] = BLK_LO
    # ONE chitin blob for BOTH globals (CBaldurChitin IS-A CChitin,
    # c436b60/c436ef0 pattern); body spans the payload dword at +3 and
    # the force byte at +7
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

    # infgame + world live in the emu HEAP (region 'heap'), not blk_alloc
    # 'other' -- the m_gameTime / m_deltaTime writes must be kept and
    # compared exactly (the whole point of the within set)
    infgame = m.preseed_heap(0x1B80, b'\0' * 0x10, 0)
    world = m.preseed_heap(0x10E0, b'\0' * 0x10, 0)
    gtimer = infgame + GTIMER_REL

    # -- plants -------------------------------------------------------------
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['nmsgfrom']))
    m.set_arg('pData', 0, struct.pack('<I', body))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))
    m.uc.mem_write(body + 3, struct.pack('<I', inp['ntime']))
    m.uc.mem_write(body + 7, struct.pack('<B', inp['force']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(chitin + OBJGAME_REL, struct.pack('<I', infgame))
    m.uc.mem_write(chitin + WORLD_REL, struct.pack('<I', world))
    m.uc.mem_write(gtimer + GAMETIME_REL, struct.pack('<I', inp['oldtime']))
    # context: the exe derives the payload offsets from the HDRLEN image
    # global (0x4371c8) and the drift tolerance from the TOL byte (0x4371f5);
    # ours hardcodes 3 and 5 -- assert the mapped image really holds them
    if side == 'orig':
        assert m.uc.mem_read(HDRLEN, 4) == struct.pack('<I', 3)
        assert m.uc.mem_read(TOL, 1) == b'\x05'

    # -- stubs --------------------------------------------------------------
    # ours-only: the exe inlines both slot reads (0x4371e2, lea 0x4371e8),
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
    # CheckForTriggerEventPast(): receiver compared FULL (infgame+0x1B78);
    # called iff the update gate fires -- the within set proves absence
    m.add_stub({'name': 'CTimerWorld::CheckForTriggerEventPast',
                'kind': 'code', 'addr': a('cefp'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    return m


W = dict(open=1, host=0, nmsgfrom=1, dwsize=8, ntime=1000, oldtime=990,
         force=1)

SETS = {
    # session closed -> FALSE, nothing touched
    'closed': dict(W, open=0),
    # hosting -> FALSE (client-side receiver)
    'not-host': dict(W, host=1),
    # forced synch: update runs AND the delta is recorded (10 = 1000-990)
    'force': dict(W),
    # drift low: old < nt-5 -> update, NO delta write
    'drift-lo': dict(W, force=0, oldtime=500),
    # within tolerance: NO update, NO call, m_gameTime keeps 1002
    'within': dict(W, force=0, oldtime=1002),
    # drift high: old > nt+5 -> update, NO delta write
    'drift-hi': dict(W, force=0, oldtime=5000, ntime=2000),
}
