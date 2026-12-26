"""0x4F7110 CMessageHandler::PostAsynchronousUpdate -- emu case.

Scope: the single-player seam only.  The exe body (CBaldurChitin::
AsynchronousUpdate calls it from 0x4237E8) is three stages: (1) exit
flag g_pChitin+0x1932 == 1 -> return (exe `cmp [eax+0x1932],1`
@0x4F7116..0x4F7121); (2) two hosting gates on the CChitin+0x1033
byte -- when hosting, the CGameSpy refresh + the joined-lobby engine
arm run (MP-only, ADR-0002: unreachable in single player); (3) the SP
tail `mov eax,[eax+0x1c54]; mov cl,[eax+0x1c42]; mov [esi+0x1c],cl`
@0x4F72E5 -- m_bLastArbitrationLockStatus = game->
m_multiplayerSettings.m_bArbitrationLockStatus, then the two shutdown
arms behind gchb+0x497C / gchb+0x488F (MP-only, ADR-0002).  The case
drives the exit flag and the SP tail; the hosting/shutdown bytes stay
0 on both sides so the MP arms stay dead symmetrically.  The recorded
OURS-SIDE GAP (our lobby arm lacks the m_pEngineMultiPlayer chain and
second disjunct -- evidence verdict defers it until
CScreenMultiPlayer/m_pEngineMultiPlayer exist) stays inside the dead
hosting arm, so it is not compared here.

Ours reaches the tail through out-of-line accessors the exe inlines
(exe reads [gchb+0x1c54] and folds game+0x1BB2+0x90 -> game+0x1C42
directly; ours calls GetObjectGame / GetMultiplayerSettings /
GetBaldurMessage / GetSessionHosting).  Those four are ours-side-only
inline_ok stubs (Task-162 escape hatch): the accessors are plain
member-return reads (ours: m_pObjectGame @0x1C54 per PDB,
&m_multiplayerSettings @0x1BB2 per the static_assert in
src/CInfGame.h:603 -- 0x1BB2+0x90 == exe's 0x1C42), so stubbing them
pins the same input byte without hiding anything the store compares.
GetSessionHosting stub rets 0 == the planted 0 hosting byte.  Global
plants (g_pChitin / g_pBaldurChitin) are not compared; reads of
planted globals are waived per doctrine.
"""
import struct
from pathlib import Path

EXE_EXIT, EXE_HOST, EXE_GAMEPTR, EXE_ARBIT = 0x1932, 0x1033, 0x1C54, 0x1C42
GCHB = 0x13000000             # CBaldurChitin blob: exempt 'other' region
#                             # (c42dcf0 precedent -- the 32KB blk pool
#                             # can't hold its +0x4980 shutdown-flag span)

CASE = {
    'name': 'CMessageHandler::PostAsynchronousUpdate',
    'short': 'CMessageHandler PostAsyncUpdate',
    'exe': 0x4F7110,
    'ours': ('map', '?PostAsynchronousUpdate@CMessageHandler@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageHandler',
    'this_size': 0x20,
    'members': ('m_bLastArbitrationLockStatus',),
    'field_mapped': False,
    'extra': {
        'gch_orig': 0x8CF6D8,
        'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gchb_orig': 0x8CF6DC,
        'gchb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gms_ours': ('map',
                     '?GetMultiplayerSettings@CInfGame@@QAEPAVCMultiplayerSettings@@XZ'),
        'gbm_ours': ('map',
                     '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
    },
    'vptr_norm': False,
    'returns': 'void',
}

SETS = {
    # exit flag set: return before any store (this+0x1C stays 0)
    'early-exit': dict(exit=1, arbit=0),
    # SP tail with arbitration lock clear
    'sp-arbit0': dict(exit=0, arbit=0),
    # SP tail with arbitration lock set (the lock byte is the only
    # SP-visible store -- flipping it drives the tail)
    'sp-arbit1': dict(exit=0, arbit=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    o = side == 'orig'

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    gch = blk_alloc(0x1940)     # CChitin: exit flag planted, hosting
    #                           # byte +0x1033 stays 0 (MP arms dead)
    game = blk_alloc(0x1C50)    # CInfGame: arbitration byte planted
    bm = blk_alloc(0x100)       # CBaldurMessage: all-zero -> shutdown
    #                           # arms (m_bMultiplayerSessionShutdown
    #                           # +0xF4, m_bPlayerShutdown +0x7) dead

    # no stack args (QAEXXZ)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # CBaldurChitin blob: game ptr planted at +0x1C54, shutdown flags
    # +0x497C / +0x488F stay 0; exempt other region (unwatched)
    m.uc.mem_map(GCHB, 0x5000)
    gchb = GCHB

    # field offsets: exe literals / live build-PDB offsets
    if o:
        ch_exit, bc_game, inf_ms, ms_arb = (EXE_EXIT, EXE_GAMEPTR,
                                            0x1BB2, 0x90)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch_exit = layout.our_offsets(pdb, 'CChitin')['field_1932'][0]
        bc_game = (layout.our_offsets(pdb, 'CBaldurChitin')
                   ['m_pObjectGame'][0])
        inf_ms = (layout.our_offsets(pdb, 'CInfGame')
                  ['m_multiplayerSettings'][0])
        ms_arb = (layout.our_offsets(pdb, 'CMultiplayerSettings')
                  ['m_bArbitrationLockStatus'][0])

    # exe reads [game+0x1C42] (its 0x1BB2+0x90 fold); ours reads
    # [ms_base + ms_arb] via the stubbed accessors -- same input byte
    ms = game + inf_ms
    m.uc.mem_write(gch + ch_exit, pack('<I', inp['exit']))
    m.uc.mem_write(gchb + bc_game, pack('<I', game))
    m.uc.mem_write((game + EXE_ARBIT) if o else (ms + ms_arb),
                   pack('<B', inp['arbit']))

    # plant the two globals
    m.uc.mem_write(addrs['gch_' + side], pack('<I', gch))
    m.uc.mem_write(addrs['gchb_' + side], pack('<I', gchb))

    if not o:
        # ours-only: exe inlines these plain reads; ours calls them
        def stub(name, addr, ret):
            m.add_stub({'name': name, 'addr': addr, 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'default': {'ret': ret},
                        'inline_ok': True})

        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 0)
        stub('CBaldurChitin::GetObjectGame', addrs['gog_ours'], game)
        stub('CInfGame::GetMultiplayerSettings', addrs['gms_ours'], ms)
        stub('CBaldurChitin::GetBaldurMessage', addrs['gbm_ours'], bm)
    return m
