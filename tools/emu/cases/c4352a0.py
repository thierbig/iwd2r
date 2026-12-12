"""0x4352A0 CBaldurMessage::OnMapWorldStartRequest(INT nMsgFrom,
BYTE* pByteMessage, DWORD dwSize) -> BOOLEAN.

The client-side map-world start request handler (port src/CMessage.cpp;
the send side 0x435360 SendMapWorldCancelRequestToServer lineage).
Listing 0x4352a0..0x43535f (raw-byte verified):

    `this` NEVER touched (ebp <- g_pChitin @0x4352a1 immediately);
    dwSize never read.  Standard ABI after push ebp: arg0 nMsgFrom
    @entry+4, arg1 pByteMessage @entry+8 (read as [esp+0xc] at
    0x4352c3), arg2 dwSize @entry+0x10 ([esp+0x14] would be it --
    never loaded).  ret 0xc on all three exits.
    if (!GetSessionOpen() [byte chitin+0x1032] || !GetSessionHosting()
        [byte chitin+0x1033]): return FALSE -- the HOST side gate
        (inverse of the client senders' gate).  Both reads REAL both
        sides (pure one-liners).
    nFacing = dword [pByteMessage + SPEC_MSG_HEADER_LENGTH]: the exe
        loads the header length from .data [0x85e670] (static const INT
        = 3, asserted live) and indexes pByteMessage with it; ours
        loads its own SPEC_MSG_HEADER_LENGTH global (watched, 4 bytes)
        -- ODR-used in both images, same value, same read shape.
    permission (all inlined exe-side, no calls): g_pBaldurChitin
        [0x8cf6dc] -> m_pObjectGame [+0x1c54]:
          mode = [infgame+0x43e2] (GetGameSave() embed +0x422c,
              CGameSave::m_mode +0x1b6); == 0x182 (386) or 0x502 (1282)
              -> bPermitted = FALSE
          byte [infgame+0x1c58] (GetMultiplayerSettings() embed +0x1bb2,
              CMultiplayerSettings::m_bHostPermittedDialog +0xa6) == 1
              -> bPermitted = FALSE
        ours calls the REAL out-of-line one-liners GetGameSave /
        GetMultiplayerSettings (registered ours-only, inline_ok) whose
        scripted rets are the embed pointers computed from ours' PDB.
        ours' deeper engine offsets DIVERGE from the exe's here
        (documented struct-size divergence family; ours' live PDB:
        m_gameSave 0x4204 / m_mode 0x1b8 / m_multiplayerSettings 0x1bb4
        / m_bHostPermittedDialog 0xa8 / m_bHardPaused 0x144 vs the
        exe's 0x422c / 0x1b6 / 0x1bb2 / 0xa6 / 0x146) -- the case
        plants and reads PER SIDE at each side's own offsets, so
        behavior compares while addresses legitimately differ.  Only
        READS happen at these offsets, so the write ledger stays
        identical.  ours' CBaldurChitin pointer slots and the chitin
        guards DO match the exe (asserted live: 0x1c54/0x1c88/
        0x1032/0x1033).
    pWorld = g_pBaldurChitin->m_pEngineWorld [+0x1c88].
    idController = GetPlayerID(nMsgFrom) (0x7a7220 / ours out-of-line)
        -- the ONLY call both sides make.
    if (byte [pWorld+0x146] (CScreenWorld::m_bHardPaused) == 1
        || !bPermitted): SetPendingMapWorld(idController,
        (SHORT)nFacing) (0x6933f0); else StartMapWorldMultiplayerHost
        (0x693410) -- this = pWorld both sides, args = the pid the
        GetPlayerID stub returned and the facing dword, all COMPARABLE
        (no masks; per-set proof together with which of the two arms
        the stream names).
    return TRUE (bails return FALSE).

No masks anywhere: every plant is a planted heap block identical on
both sides, every stub arg is either a per-set scalar or a block
address planted equal.  The exe inlines GetGameSave/GetMultiplayerSett-
ings where ours calls them (ours-only inline_ok, c4297c0 rule) -- the
pointer-indirection equivalence is pinned by the flat-offset asserts,
not by masking.

Layout (asserted against ours' PDB per side): chitin embed cNetwork
+0x952, guards +0x1032/+0x1033 (match the exe); CBaldurChitin
m_pObjectGame / m_pEngineWorld resolved live (exe 0x1c54/0x1c88);
CInfGame embeds, CGameSave::m_mode, CMultiplayerSettings::
m_bHostPermittedDialog and CScreenWorld::m_bHardPaused resolved live
per side (divergent -- see the permission paragraph).  Image constants
asserted live, never planted: exe [0x85e670] = 3.

Expected verdicts: all seven sets EQUAL or EQUAL(state).  No
DIFF/ERROR tolerated -- every byte of the packet body and every stub
arg is comparable by design.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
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
    'name': 'CBaldurMessage::OnMapWorldStartRequest',
    'short': 'OnMapWorldStartRequest',
    'exe': 0x4352A0,
    'ours': ('map', '?OnMapWorldStartRequest@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    # SPEC_MSG_HEADER_LENGTH (static const INT = 3): ODR-used by both
    # sides -- watched 4 bytes, asserted 3 live
    'image': [{'name': 'smhl', 'orig': 0x85E670,
               'ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
               'size': 4}],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbchitin': 0x8CF6DC,
        'gbchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gpid': 0x7A7220,
        'gpid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'spmw': 0x6933F0,
        'spmw_ours': ('map', '?SetPendingMapWorld@CScreenWorld@@QAEXIF@Z'),
        'smwmh': 0x693410,
        'smwmh_ours': ('map',
                       '?StartMapWorldMultiplayerHost@CScreenWorld@@'
                       'QAEXIF@Z'),
        # ours-only: see docstring (exe inlines both, c4297c0 rule)
        'gsave_ours': ('map', '?GetGameSave@CInfGame@@QAEPAVCGameSave@@XZ'),
        'gmps_ours': ('map',
                      '?GetMultiplayerSettings@CInfGame@@'
                      'QAEPAVCMultiplayerSettings@@XZ'),
        # exe-only: the header-length constant (asserted live)
        'smhl': 0x85E670,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # layouts agree per side (asserted; drift loud)
    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        ch = layout.our_offsets(pdb, 'CChitin')
        net_rel = ch['cNetwork'][0]
        assert net_rel == NET_REL
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST
        # ours' deeper engine layouts DIVERGE from the exe's (documented
        # struct-size divergence family; the src headers' /* XXXX */
        # comments record the exe's): each side plants and reads its own
        # block at its own offsets -- behavior compares, addresses don't.
        # Only READS happen at these offsets (no in-run writes), so the
        # write ledger stays identical.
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
    # touches (bump area caps at BLK_LO+0x8000): infgame must cover the
    # flat mode read on BOTH sides (exe 0x43e2, ours gsave 0x4204 +
    # m_mode 0x1b8 = 0x43bc) plus the dialog byte (exe 0x1c58, ours
    # 0x1bb4 + 0xa8 = 0x1c5c); chitin covers the guards 0x1032/0x1033,
    # bchitin the pointer slots 0x1c54/0x1c88
    infgame = blk_alloc(0x4400)
    bchitin = blk_alloc(0x1C90)
    chitin = blk_alloc(0x1040)
    world = blk_alloc(0x200)
    body = blk_alloc(8)          # nFacing dword sits at body+3
    idblk = blk_alloc(4)
    msgblk = blk_alloc(4)
    dszblk = blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nMsgFrom', idblk, 4, 'val'),
                 ('pMsg', msgblk, 4, 'val'),
                 ('dwSize', dszblk, 4, 'val')])

    # -- image constants (asserted, never planted) --------------------------
    if side == 'orig':
        assert struct.unpack('<I', m.uc.mem_read(a('smhl'), 4))[0] == 3

    # -- plants -------------------------------------------------------------
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['nmsgfrom']))
    m.set_arg('pMsg', 0, struct.pack('<I', body))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))
    m.uc.mem_write(body + 3, struct.pack('<I', inp['facing']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbchitin'), struct.pack('<I', bchitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(bchitin + off['objgame'], struct.pack('<I', infgame))
    m.uc.mem_write(bchitin + off['world'], struct.pack('<I', world))
    # exe reads mode/dialog FLAT at infgame+0x43e2/+0x1c58; ours reads
    # them through the stub-returned embed pointers -- each side its own
    # offsets into the same planted block (see the divergence note above)
    m.uc.mem_write(infgame + off['gsave'] + off['mode'],
                   struct.pack('<I', inp['mode']))
    m.uc.mem_write(infgame + off['mps'] + off['dialog'],
                   struct.pack('<B', inp['dialog']))
    m.uc.mem_write(world + off['hardpaused'],
                   struct.pack('<B', inp['hardpaused']))

    # -- stubs --------------------------------------------------------------
    # ours-only: exe inlines GetGameSave / GetMultiplayerSettings
    # (c4297c0 rule); the default ret IS the embed pointer so EVERY
    # call lands there -- the || chain calls GetGameSave twice when
    # mode != 386 (no CSE across the real out-of-line calls), and an
    # exhausted 'rets' seq would return 0 (machine.py line 531)
    if side == 'ours':
        m.add_stub({'name': 'CInfGame::GetGameSave', 'kind': 'code',
                    'addr': a('gsave'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0],
                    'default': {'ret': infgame + off['gsave']},
                    'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetMultiplayerSettings',
                    'kind': 'code', 'addr': a('gmps'), 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': infgame + off['mps']},
                    'inline_ok': True})
    # the pid is forwarded into the dispatch call's arg -- comparable
    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': a('gpid'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'rets': [inp['pid']]})
    # dispatch pair: which NAME the stream carries IS the per-set proof;
    # this = pWorld, args = pid + facing -- all comparable
    m.add_stub({'name': 'CScreenWorld::SetPendingMapWorld', 'kind': 'code',
                'addr': a('spmw'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::StartMapWorldMultiplayerHost',
                'kind': 'code', 'addr': a('smwmh'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    return m


W = dict(open=1, host=1, nmsgfrom=1, dwsize=7, facing=5, pid=0x2A, mode=0,
         dialog=0, hardpaused=0)

SETS = {
    # session closed -> FALSE, nothing else touched
    'closed': dict(W, open=0),
    # not hosting -> FALSE (this handler is host-side only)
    'not-host': dict(W, host=0),
    # permitted + not hard-paused -> StartMapWorldMultiplayerHost, TRUE
    'start': dict(W),
    # save mode 386 -> SetPendingMapWorld
    'mode-386': dict(W, mode=0x182),
    # save mode 1282 -> SetPendingMapWorld
    'mode-1282': dict(W, mode=0x502),
    # host busy in a permitted dialog -> SetPendingMapWorld
    'dialog': dict(W, dialog=1),
    # world hard-paused -> SetPendingMapWorld
    'hardpaused': dict(W, hardpaused=1),
}
