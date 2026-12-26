"""0x436440 CBaldurMessage::OnRestRequestToServer(INT nMsgFrom,
BYTE* pData, DWORD dwSize) -> BOOLEAN.

The host-side rest-request receiver (survey row 28; ours
src/CMessage.cpp:6827, evidence docs/evidence/436440.md).  The
0x4352A0 shape (c4352a0) minus GetPlayerID, with a three-field payload:

    HOST gate (inverse of the client senders'): [chitin+0x1032] != 0
        AND [chitin+0x1033] != 0, else FALSE -- both byte reads REAL
        both sides (ours' accessors are the real out-of-line pure
        one-liners, no stubs, c4352a0 rule).
    nHP = dword [pData+3] (hardcoded 3 BOTH sides -- this handler
        never touches the SPEC_MSG_HEADER_LENGTH global, exe decompile
        shows the literal; no image lane), bRenting = pData[7],
        bMovie = pData[8].
    permission, all reads only (write ledger identical): exe inlines
        everything -- mode = [[bchitin+0x1c54]+0x43e2] (m_pObjectGame
        + GetGameSave embed + m_mode), dialog = [[bchitin+0x1c54]
        +0x1c58], hardpaused = [[bchitin+0x1c88]+0x146].  ours calls
        its REAL GetObjectGame (exe-only-inline, ours-only inline_ok
        stub returning the planted infgame) and reads m_gameSave /
        m_multiplayerSettings / m_bHardPaused as DIRECT members at
        ours' own offsets -- the documented struct-size divergence
        family (ours 0x4204+0x1b8 / 0x1bb4+0xa8 / 0x144 vs the exe's
        flat 0x43e2 / 0x1c58 / 0x146): each side plants and reads its
        own offsets into the same blocks, behavior compares, addresses
        legitimately differ.  ours' bchitin pointer slots and the
        guards DO match the exe (asserted live: 0x1c54/0x1c88/
        0x1032/0x1033).
    dispatch: !hardpaused && permitted -> StartRestMultiplayerHost(
        nHP, bRenting, bMovie) else SetPendingRest(same) -- stubbed
        both sides under the same names, every arg COMPARABLE (no
        masks): the pid-shaped dword and the two zero/one BOOLEANs
        push identically both sides, and which NAME the stream
        carries is the per-set proof.
    return TRUE (bails FALSE).  nMsgFrom/dwSize never read either
        side.

No CString, no watched lanes.  Layout asserted against ours' PDB per
side (c4352a0 lines 138-166 verbatim offsets); image constants: none.

Expected verdicts: all seven sets EQUAL or EQUAL(state) -- no
DIFF/ERROR tolerated.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: resolved live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost
OBJGAME_REL = 0x1C54     # CBaldurChitin::m_pObjectGame
WORLD_REL = 0x1C88       # CBaldurChitin::m_pEngineWorld
GSAVE_EMBED = 0x422C     # CInfGame::m_gameSave
GSAVE_MODE = 0x1B6       # CGameSave::m_mode (flat 0x43e2)
MPS_EMBED = 0x1BB2       # CInfGame::m_multiplayerSettings
MPS_DIALOG = 0xA6        # CMultiplayerSettings::m_bHostPermittedDialog
                         #   (flat 0x1c58)
HARDPAUSED = 0x146       # CScreenWorld::m_bHardPaused

CASE = {
    'name': 'CBaldurMessage::OnRestRequestToServer',
    'short': 'OnRestRequestToServer',
    'exe': 0x436440,
    'ours': ('map', '?OnRestRequestToServer@CBaldurMessage@@QAEEHPAEI@Z'),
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
        'spr_ours': ('map', '?SetPendingRest@CScreenWorld@@QAEXHEE@Z'),
        'srmh_ours': ('map',
                      '?StartRestMultiplayerHost@CScreenWorld@@QAEXHEE@Z'),
    },
}

CASE['extra']['spr'] = 0x6934F0     # CScreenWorld::SetPendingRest
CASE['extra']['srmh'] = 0x693520    # CScreenWorld::StartRestMultiplayerHost


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # layouts agree per side (asserted; drift loud).  the deeper engine
    # offsets DIVERGE per side -- c4352a0's documented struct-size
    # divergence family (only READS happen at these offsets).
    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        ch = layout.our_offsets(pdb, 'CChitin')
        net_rel = ch['cNetwork'][0]
        assert net_rel == NET_REL
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        ig = layout.our_offsets(pdb, 'CInfGame')
        gs = layout.our_offsets(pdb, 'CGameSave')
        mp = layout.our_offsets(pdb, 'CMultiplayerSettings')
        sw = layout.our_offsets(pdb, 'CScreenWorld')
        off = dict(objgame=bc['m_pObjectGame'][0],
                   world=bc['m_pEngineWorld'][0],
                   gsave=ig['m_gameSave'][0], mode=gs['m_mode'][0],
                   mps=ig['m_multiplayerSettings'][0],
                   dialog=mp['m_bHostPermittedDialog'][0],
                   hardpaused=sw['m_bHardPaused'][0])
    else:
        off = dict(objgame=OBJGAME_REL, world=WORLD_REL, gsave=GSAVE_EMBED,
                   mode=GSAVE_MODE, mps=MPS_EMBED, dialog=MPS_DIALOG,
                   hardpaused=HARDPAUSED)

    BLK_PTR[0] = BLK_LO
    # largest-first, right-sized to the highest offset each side really
    # touches: infgame covers the flat mode read on BOTH sides (exe
    # 0x43e2, ours gsave 0x4204 + m_mode 0x1b8 = 0x43bc) plus the dialog
    # byte (exe 0x1c58, ours 0x1bb4 + 0xa8 = 0x1c5c); chitin covers the
    # guards, bchitin the pointer slots; body spans +3/+7/+8
    infgame = blk_alloc(0x4400)
    bchitin = blk_alloc(0x1C90)
    chitin = blk_alloc(0x1040)
    world = blk_alloc(0x200)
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

    # -- plants -------------------------------------------------------------
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['nmsgfrom']))
    m.set_arg('pData', 0, struct.pack('<I', body))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))
    m.uc.mem_write(body + 3, struct.pack('<i', inp['nhp']))
    m.uc.mem_write(body + 7, struct.pack('<BB', inp['renting'], inp['movie']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbchitin'), struct.pack('<I', bchitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(bchitin + off['objgame'], struct.pack('<I', infgame))
    m.uc.mem_write(bchitin + off['world'], struct.pack('<I', world))
    # exe reads mode/dialog FLAT at infgame+0x43e2/+0x1c58; ours reads
    # them as members through the GetObjectGame-returned pointer -- each
    # side its own offsets into the same planted block (divergence note)
    m.uc.mem_write(infgame + off['gsave'] + off['mode'],
                   struct.pack('<I', inp['mode']))
    m.uc.mem_write(infgame + off['mps'] + off['dialog'],
                   struct.pack('<B', inp['dialog']))
    m.uc.mem_write(world + off['hardpaused'],
                   struct.pack('<B', inp['hardpaused']))

    # -- stubs --------------------------------------------------------------
    # ours-only: the exe inlines the m_pObjectGame slot read (0x43647f
    # decompile), ours calls its real one-liner -- ret the planted
    # infgame so EVERY call lands there ('default', not 'rets': no CSE
    # across the real call, an exhausted seq would return 0)
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': a('objgame'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0],
                    'default': {'ret': infgame}, 'inline_ok': True})
    # dispatch pair: which NAME the stream carries IS the per-set proof;
    # args (nHP dword, bRenting, bMovie) all comparable -- 0/1 BOOLEANs
    # zero-extend identically both sides
    m.add_stub({'name': 'CScreenWorld::SetPendingRest', 'kind': 'code',
                'addr': a('spr'), 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::StartRestMultiplayerHost',
                'kind': 'code', 'addr': a('srmh'), 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    return m


W = dict(open=1, host=1, nmsgfrom=1, dwsize=12, nhp=2, renting=1, movie=1,
         mode=0, dialog=0, hardpaused=0)

SETS = {
    # session closed -> FALSE, nothing else touched
    'closed': dict(W, open=0),
    # not hosting -> FALSE (this handler is host-side only)
    'not-host': dict(W, host=0),
    # permitted + not hard-paused -> StartRestMultiplayerHost, TRUE
    'start': dict(W),
    # save mode 386 -> SetPendingRest
    'mode-386': dict(W, mode=0x182),
    # save mode 1282 -> SetPendingRest
    'mode-1282': dict(W, mode=0x502),
    # host busy in a permitted dialog -> SetPendingRest
    'dialog': dict(W, dialog=1),
    # world hard-paused -> SetPendingRest
    'hardpaused': dict(W, hardpaused=1),
}
