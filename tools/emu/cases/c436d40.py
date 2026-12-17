"""0x436D40 CBaldurMessage::OnReformPartyRequest(nMsgFrom, pData, dwSize)
-- the host-side reform-party gate (exe 0x436D40, ret 0xc; ours
src/CMessage.cpp:7005, evidence docs/evidence/436D40.md).  Pure gate
logic: session open AND hosting AND the sender holds LEADER permission
AND (save mode not in {0x182, 0x502}) AND (no host-permitted dialog
pending) AND (world not hard-paused) -> StartReformPartyMultiplayerHost,
otherwise SetPendingReformParty; FALSE on the first three failures,
TRUE otherwise.  Neither side writes a byte of state.

Shape, verified instruction-by-instruction on both listings
(/tmp/t97e/436d40.asm, /tmp/t97e/ours68b3b0.asm): guards
[g_pChitin]+0x1032 != 0 and [chitin]+0x1033 != 0 (shared bail tail
xor al,al / ret 0xc); game = [g_pBaldurChitin]+0x1c54 read INLINE by
the exe while ours CALLS GetObjectGame; GetPermission(&game->
m_multiplayerSettings, nMsgFrom, LEADER) -- receiver at exe game+0x1bb2
vs ours game+0x1bb4, LEADER loaded from image data (exe byte
[0x84c539], ours byte [0xc52a9b]); gate reads exe game+0x43e2 (mode
dword) / game+0x1c58 (m_bHostPermittedDialog byte) / world
[[chitin]+0x1c88]+0x146 (m_bHardPaused BYTE) vs ours game+0x43bc /
game+0x1c5c / world+0x144 (m_bHardPaused read as a DWORD -- ours' BOOL
member load, same predicate).  Arms: exe 0x436dcc SetPendingReformParty
0x6934a0 / 0x436dd7 StartReformPartyMultiplayerHost 0x6934b0; ours
0x68b45a SetPending (ILT -> 0x7bd5c0) / 0x68b44d Start (ILT ->
0x7bf420); mov al,1 / ret 0xc on both.

Stub plan -- identical stub NAME per side so the recorded call streams
compare:
  ours-only mechanical stubs, inline_ok (invisible in call lists,
  c43b080 CString-dance precedent): CNetwork::GetSessionOpen /
  CNetwork::GetSessionHosting / CBaldurChitin::GetObjectGame.  The exe
  reads the guard bytes and the game pointer INLINE (listing 0x436d45/
  0x436d57/0x436d62+0x1c54) while ours goes through the real CNetwork
  accessors and CBaldurChitin::GetObjectGame (ILT calls 0x40f06a/
  0x418dc2/0x40ca1d) -- a mechanism divergence, not a port diff; the
  stub rets are scripted from the SAME planted bytes that drive the
  exe's inline tests, so each guard's outcome is measured identically
  by the branch taken.  Ours-only extras are fine (run.py resolves each
  extra key independently; ours-side literals are banned and these are
  ('map', ...) specs).
  CMultiplayerSettings::GetPermission (exe 0x517fe0 / ours 0x6a9210):
  RECORDED -- the permission query observable.  arg0 masked (the
  member-offset receiver drifts game+0x1bb2 vs game+0x1bb4 and call
  streams compare RAW); args nMsgFrom and the LEADER byte still
  compare -- the LEADER source is image data on each side, so a value
  mismatch would DIFF here and that is the enum pin.  Ret scripted from
  inp['perm']: the bail-vs-gate outcome stays fully measured, and the
  real body (players-array walk) is out of scope both sides by
  symmetry.
  CScreenWorld::SetPendingReformParty / StartReformPartyMultiplayerHost
  (exe 0x6934a0/0x6934b0, ours 0x7bd5c0/0x7bf420): RECORDED, 0 args --
  THE arm observables; receivers are the same planted world blob on
  both sides, so they compare unmasked.  Bodies out of scope both
  sides.

Plants (c43b080 pattern): g_pChitin AND g_pBaldurChitin -> the same
chitin blob (0x2000, spans 0x1032/0x1033/0x1c54/0x1c88); session/host
bytes at 0x1032/0x1033 (SAME offsets both sides -- asserted live via
the CChitin::cNetwork + CNetwork fold); game pointer at chitin+0x1c54
and world pointer at chitin+0x1c88 (asserted equal to the exe literals
through ours' live PDB).  Game blob 0x5000: mode dword and dialog byte
DUAL-PLANTED at each side's own offsets (exe 0x43e2 / ours 0x43bc
nested m_gameSave.m_mode; exe 0x1c58 / ours 0x1c5c nested
m_multiplayerSettings.m_bHostPermittedDialog; ours' offsets from
layout.nested_offset, never literal).  World blob 0x200: m_bHardPaused
-- exe plants a BYTE at 0x146, ours a DWORD at 0x146 (its compiled
load is a dword test); per-side plants, no overlap on one run.

No CList node-pool traffic (no CString, no list ops on either side) --
the parked mfc_list rewrite is out of scope.

Expected verdict EQUAL(state,layout) on every set: neither side writes
any state (pure gate + stubbed callees), the call streams reduce to
[GetPermission, Start|SetPending] (or prefixes) with the mechanical
ours-only calls hidden, and the u8 return matches per set.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_CH_GAME = 0x1C54             # CBaldurChitin::m_pObjectGame
EXE_CH_WORLD = 0x1C88            # CBaldurChitin::m_pEngineWorld
EXE_LEADER = 0x84C539            # CGamePermission::LEADER image byte (== 6)
EXE_MPS = 0x1BB2                 # CInfGame::m_multiplayerSettings (receiver)
EXE_MODE = 0x43E2                # CInfGame::m_gameSave.m_mode (dword)
EXE_DIALOG = 0x1C58              # m_multiplayerSettings.m_bHostPermittedDialog
EXE_PAUSED = 0x146               # CScreenWorld::m_bHardPaused (exe reads BYTE)
EXE_PERM = 0x517FE0              # CMultiplayerSettings::GetPermission(H, H)
EXE_SETPENDING = 0x6934A0        # CScreenWorld::SetPendingReformParty
EXE_STARTHOST = 0x6934B0         # CScreenWorld::StartReformPartyMultiplayerHost

CASE = {
    'name': 'CBaldurMessage::OnReformPartyRequest',
    'short': 'host reform-party gate: session/host guards, LEADER '
             'permission query, save-mode / dialog / hard-paused checks, '
             'then Start or SetPending',
    'exe': 0x436D40,
    'ours': ('map', '?OnReformPartyRequest@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': EXE_G_BALDUR,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'perm_orig': EXE_PERM,
        'perm_ours': ('map', '?GetPermission@CMultiplayerSettings@@QAEEHH@Z'),
        'setp_orig': EXE_SETPENDING,
        'setp_ours': ('map', '?SetPendingReformParty@CScreenWorld@@QAEXXZ'),
        'starth_orig': EXE_STARTHOST,
        'starth_ours': ('map',
                        '?StartReformPartyMultiplayerHost@CScreenWorld'
                        '@@QAEXXZ'),
        # ours-only mechanical calls (exe does these inline; see stub plan)
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
    },
}

W = dict(session=1, host=1, perm=1, mode=0, dialog=0, paused=0, nmsg=2)
SETS = {
    'start-host':       dict(W),              # all gates pass -> Start arm
    'pending-mode-182': dict(W, mode=0x182),  # gameSave.m_mode == 0x182
    'pending-mode-502': dict(W, mode=0x502),  # ... == 0x502
    'pending-dialog':   dict(W, dialog=1),    # host-permitted dialog pending
    'pending-paused':   dict(W, paused=1),    # world hard-paused
    'perm-denied':      dict(W, perm=0),      # GetPermission -> 0 -> FALSE
    'session-closed':   dict(W, session=0),   # first guard -> FALSE
    'not-host':         dict(W, host=0),      # second guard -> FALSE
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)   # spans 0x1032/0x1033, 0x1c54, 0x1c88
    game = blk_alloc(0x5000)     # spans the mode dword 0x43e2 / 0x43bc
    world = blk_alloc(0x200)     # spans m_bHardPaused 0x146 (byte / dword)
    b_nmsg = blk_alloc(4)
    b_pdata = blk_alloc(4)       # never dereferenced by either side
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'),
                 ('pData', b_pdata, 4, 'val'),
                 ('dwSize', b_dws, 4, 'val')])
    m.set_arg('nMsgFrom', 0, pack('<I', inp['nmsg']))

    # ours-side offsets, all read live (never literal): the exe offsets
    # above are listing literals; ours' must fold to the same guard
    # bytes/pointers and are pinned where the compiled code reads them
    mode, dialog, paused = EXE_MODE, EXE_DIALOG, EXE_PAUSED
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel + net['m_bIsHost'][0] == EXE_NET_HOST
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert bc['m_pEngineWorld'][0] == EXE_CH_WORLD
        mode = layout.nested_offset(pdb, 'CInfGame', ('m_gameSave', 'm_mode'))
        assert mode == 0x43BC
        dialog = layout.nested_offset(
            pdb, 'CInfGame', ('m_multiplayerSettings', 'm_bHostPermittedDialog'))
        assert dialog == 0x1C5C
        mps = layout.our_offsets(pdb, 'CInfGame')['m_multiplayerSettings'][0]
        assert mps == 0x1BB4          # the masked GetPermission receiver
        paused = layout.our_offsets(pdb, 'CScreenWorld')['m_bHardPaused'][0]
        assert paused == 0x146        # exe's BYTE at 0x146 vs ours' DWORD

    # plants
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['session']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(chitin + EXE_CH_GAME, pack('<I', game))
    m.uc.mem_write(chitin + EXE_CH_WORLD, pack('<I', world))
    # gate state, dual-planted at each side's own offsets (c43b080's
    # master-pointer dual-plant pattern)
    m.uc.mem_write(game + EXE_MODE, pack('<I', inp['mode']))
    m.uc.mem_write(game + EXE_DIALOG, bytes([inp['dialog']]))
    m.uc.mem_write(world + EXE_PAUSED, bytes([inp['paused']]))
    if side == 'ours':
        m.uc.mem_write(game + mode, pack('<I', inp['mode']))
        m.uc.mem_write(game + dialog, bytes([inp['dialog']]))
        m.uc.mem_write(world + paused, pack('<I', inp['paused']))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only mechanical calls -- the exe runs these INLINE (byte
        # tests at 0x436d45/0x436d57, game load at 0x436d62+0x1c54) while
        # ours calls the real accessors through the ILT (0x40f06a/
        # 0x418dc2/0x40ca1d).  Mechanism divergence, not a port diff;
        # inline_ok keeps them out of the call streams and the scripted
        # rets come from the same planted bytes that drive the exe's
        # inline tests, so each guard's outcome is measured identically
        # by the branch taken.
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['session']}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'], 'thiscall',
             0, 0, default={'ret': game}, inline_ok=True)

    # THE permission query, recorded: receiver = &game->m_multiplayerSettings
    # (member-offset pointer, game+0x1bb2 vs game+0x1bb4) masked; the
    # (nMsgFrom, LEADER) args still compare -- LEADER is image data per
    # side, so a value mismatch DIFFs here (the enum pin).  Ret scripted;
    # the real body (players-array walk) is out of scope both sides.
    stub('CMultiplayerSettings::GetPermission', addrs['perm_' + side],
         'thiscall', 2, 8, arg_masks=[0, None, None],
         default={'ret': inp['perm']})
    # THE arm observables, recorded (0 args): receivers are the same
    # planted world blob both sides -- comparable unmasked.
    stub('CScreenWorld::SetPendingReformParty', addrs['setp_' + side],
         'thiscall', 0, 0, default={'ret': 0})
    stub('CScreenWorld::StartReformPartyMultiplayerHost',
         addrs['starth_' + side], 'thiscall', 0, 0, default={'ret': 0})
    return m
