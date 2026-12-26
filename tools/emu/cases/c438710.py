"""0x438710 CBaldurMessage::sub_438710, emulated against our port of the
same method (src/CMessage.cpp CBaldurMessage::sub_438710).

Shape (exe 0x438710..0x438bf0, listing e8a.txt): the LeaveAreaName
permission message.  Without a network connection ([g_pChitin]+0x1032,
0x438743) the pending flag [this+0xDD] is cleared and the answer is 0.
On the host ([g_pChitin]+0x1033 == 1, 0x438763): a paused world
([g_pBaldurChitin]+0x1C88 -> +0x13E, 0x43877C), a dialog/cutscene save
mode ([g_pBaldurChitin]+0x1C54 -> dword [game+0x43E2] == 0x182 or 0x502,
0x438797..0x4387AB) or a host-permitted dialog (byte [game+0x1C58] == 1,
0x4387AD) each clear the pending flag and answer 0.  Otherwise the copy
ctor 0x7FC98F builds the CString local (push ecx / mov ecx,esp at
0x4387C2 -- the pushed slot IS the local object), CInfGame::sub_5C4AD0
runs the area transition (0x4387E4), the pending flag is cleared and the
answer is 1.  Every deny exit converges on the 0x4389EB tail (empty-local
dtor + arg-slot dtor + xor al,al); the epilogue is ret 0xC at 0x438BD0.

Our port matches gate for gate; this case pins all five driven exits.

Waivers, all listing-verified:
1.  Gate accessors: the exe inlines the game/world derefs
    ([g_pBaldurChitin]+0x1C54 / +0x1C88 at 0x438770 / 0x438791 -- the
    real CBaldurChitin::GetObjectGame 0x40CB10 is the two-instruction
    pure getter `mov eax,[ecx+0x1c54]; ret` and runs UNSUBBED over the
    seeded baldur block) and folds GetGameSave()/GetMultiplayerSettings()
    into direct CInfGame reads (dword [game+0x43E2] at 0x438797, byte
    [game+0x1C58] at 0x4387AD); ours calls GetObjectGame, GetGameSave
    and GetMultiplayerSettings -- ours-only inline_ok=True stubs whose
    returns plant the same game/gamesave/multiplayer blocks the exe
    reads inline.
2.  CString/CRT seams, orig-only inline_ok: InterlockedIncrement
    0x847138 / InterlockedDecrement 0x847140 (plain rets, no recorded
    writes, so the seeded header survives every set; the decrement never
    lands <= 0, so FreeData and operator delete never run), operator
    delete 0x7FC984 (ret 0 insurance), lstrlenA 0x84713C and the CRT
    locale-lock pair Enter/LeaveCriticalSection 0x8472CC / 0x8472C8
    (insurance for the 0x7FCD57 Assign-divert of the copy ctor -- never
    entered here because the seed nRefs=1 keeps 0x7FC98F on the share
    arm).
3.  Ours CRT seams inline_ok, all cdecl pop 0 (every caller cleans its
    own stack: NewBuffer `add esp,4`, Assign-helper `add esp,0x14`):
    ('import','malloc') rets the spare stack-region address MALLOC_RET
    (NewBuffer writes its CStringData header + terminator there, nothing
    compares it), ('import','free') (compat CString::Release frees any
    non-shared header -- ret 0, no writes) and ('import','memcpy')
    insurance.  The binding is mandatory: ours' compat copy ctor ALWAYS
    deep copies (no EmptyData share arm at 0x9006a0), so an unbound
    malloc IAT slot executes garbage and the emulated CPU runs away.
4.  CString staging: the by-value CString object lives at ESP0-0x800,
    inside the dropped 'stack' region -- the exe's ctor/dtor slot stores
    and ours' compat m_pchData writes never reach the compare; only the
    staged m_pchData value (the same data pointer both sides) is shared.
    The ctor traffic itself differs by runtime -- the exe's VC6 ctor
    0x7FC98F takes the share arm (nRefs++ via the stubbed
    InterlockedIncrement), ours deep copies into MALLOC_RET -- but all
    of it lands in dropped/ignored regions, so neither side records it.
    Header seeded VC6-layout {nRefs=1, nDataLength=5, nAllocLength=16}
    with "area1".
5.  Per-side offsets: the exe's frozen listing literals (CChitin+0x952
    network block, conn/host at +0x1032/+0x1033, world/game pointers at
    CBaldurChitin+0x1C88/+0x1C54, CScreenWorld m_bPaused +0x13E, mode
    dword +0x43E2, permitted byte +0x1C58, pending flag this+0xDD) vs
    ours' PDB-derived offsets (CChitin.cNetwork nested, CNetwork
    m_bConnectionEstablished/m_bIsHost, CBaldurChitin
    m_pEngineWorld/m_pObjectGame, CScreenWorld m_bPaused, CGameSave
    m_mode, CMultiplayerSettings m_bHostPermittedDialog, CBaldurMessage
    m_bLeaveAreaNameRequestPending -- the exe's +0xDD is the same
    BOOLEAN byte ours stores, compat win_types.h uint8_t; parity pinned
    by the header static_asserts).
6.  sub_5C4AD0 arg 3 (the CString local's stack slot address) is masked
    0 -- the caller-side slot address differs by frame shape; the
    receiver (game), nCharacterId and nTriggerId compare for real, and
    the call itself is the only compared event of the success set.

Undriven: the client arm 0x43881C..0x438BC5 (host != TRUE sends the host
a MSG_TYPE_LEAVEAREANAME permit request and answers 2) -- iwd2r has no
client (docs/adr/0002-single-player-only.md), ours answers 0 there by
the documented NOTE, so no set drives host=0.
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (e8a.txt)
EXE_NET = 0x952        # CChitin -> embedded CNetwork
EXE_NET_CONN = 0x6E0   # CNetwork m_bConnectionEstablished (byte)
EXE_NET_HOST = 0x6E1   # CNetwork m_bIsHost (byte)
EXE_WORLD_PTR = 0x1C88 # CBaldurChitin m_pEngineWorld
EXE_GAME_PTR = 0x1C54  # CBaldurChitin m_pObjectGame
EXE_PAUSED = 0x13E     # CScreenWorld m_bPaused
EXE_MODE = 0x43E2      # CInfGame, save-mode dword read inline
EXE_PERMITTED = 0x1C58 # CInfGame, m_bHostPermittedDialog byte inline
EXE_THIS_PENDING = 0xDD

# spare malloc ret for ours' compat CString deep copy: a writable,
# never-seeded address inside the dropped STACK region (c42ffd0
# precedent) -- NewBuffer 0x901680 writes its 12-byte header + the
# terminator there and nothing reads it back
MALLOC_RET = 0x10080000 - 0x1000

CASE = {
    'name': 'CBaldurMessage::sub_438710',
    'short': 'LeaveAreaName permission: no connection / paused world / '
             'dialog or cutscene save mode / host-permitted dialog each '
             'clear the pending flag and answer 0; on the host otherwise '
             'run the CInfGame area transition and answer 1',
    'exe': 0x438710,
    'ours': ('map', '?sub_438710@CBaldurMessage@@QAEEHHVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'sub_orig': 0x5C4AD0,
        'sub_ours': ('map', '?sub_5C4AD0@CInfGame@@QAEXHHVCString@@@Z'),
        # ours-only inline_ok seam (exe inlines the derefs, waiver 1)
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gsv_ours': ('map', '?GetGameSave@CInfGame@@QAEPAVCGameSave@@XZ'),
        'mps_ours': ('map',
                     '?GetMultiplayerSettings@CInfGame@@QAEPAVCMultiplayerSettings@@XZ'),
        # ours CRT seams (waiver 3): the compat copy ctor ALWAYS deep
        # copies (no EmptyData share arm at 0x9006a0), so NewBuffer
        # 0x901680 mallocs (IAT slot 0x1036bd0, cdecl) and the Assign
        # helper 0x900d10 memcpys (IAT slot 0x10369fc) -- both must be
        # bound or execution runs off into unbound-IAT garbage
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'memcpy_ours': ('import', 'memcpy'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blocks, identical addresses both sides (the gamesave
    # and multiplayer blocks are ours-only and appended inside the ours
    # branch, so nothing shifts)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x43F0)    # spans permitted 0x1C58 AND the exe's
                                # inline mode dword read at +0x43E2
    chitin = blk_alloc(0x1040)  # spans the net bytes at +0x1032/+0x1033
    baldur = blk_alloc(0x1CC0)  # spans world 0x1C88 + game 0x1C54
    world = blk_alloc(0x148)    # ours reads paused as a DWORD at +0x13E
                                # (cmp dword ptr [ecx+0x13e],1 at
                                # 006A7EF7) -- 0x148 keeps the following
                                # idcell out of that dword's window
    idcell = blk_alloc(4)
    trigcell = blk_alloc(4)
    sacell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('nCharacterId', idcell, 4, 'val'),
        ('nTriggerId', trigcell, 4, 'val'),
        ('sAreaName', sacell, 4, 'val'),
    ])

    # the by-value CString object lives at a stack address: every store
    # into the object (both runtimes' ctor/dtor traffic, waiver 4) lands
    # in the dropped 'stack' region, so only the staged m_pchData value
    # crosses the compare
    cstr = ESP0 - 0x800
    data = cstr + 12

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net = layout.our_offsets(pdb, 'CNetwork')
        netbase = layout.nested_offset(pdb, 'CChitin', ('cNetwork',))
        conn_rel = netbase + net['m_bConnectionEstablished'][0]
        host_rel = netbase + net['m_bIsHost'][0]
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        world_rel = bc['m_pEngineWorld'][0]
        game_rel = bc['m_pObjectGame'][0]
        paused_rel = layout.our_offsets(pdb, 'CScreenWorld')['m_bPaused'][0]
        mode_rel = layout.our_offsets(pdb, 'CGameSave')['m_mode'][0]
        perm_rel = layout.our_offsets(
            pdb, 'CMultiplayerSettings')['m_bHostPermittedDialog'][0]
        pend_rel = layout.our_offsets(
            pdb, 'CBaldurMessage')['m_bLeaveAreaNameRequestPending'][0]
    else:
        conn_rel = EXE_NET + EXE_NET_CONN
        host_rel = EXE_NET + EXE_NET_HOST
        world_rel = EXE_WORLD_PTR
        game_rel = EXE_GAME_PTR
        paused_rel = EXE_PAUSED
        mode_rel = EXE_MODE
        perm_rel = EXE_PERMITTED
        pend_rel = EXE_THIS_PENDING

    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', baldur))
    m.uc.mem_write(chitin + conn_rel, bytes([inp['conn']]))
    m.uc.mem_write(chitin + host_rel, bytes([inp['host']]))
    m.uc.mem_write(baldur + world_rel, pack('<I', world))
    m.uc.mem_write(baldur + game_rel, pack('<I', game))
    # dword width: ours compares the full 4 bytes at +0x13E, the exe a
    # single byte -- seeding a dword satisfies both (exe byte-read sees
    # the low byte, ours' dword sees exactly inp['paused'])
    m.uc.mem_write(world + paused_rel, pack('<I', inp['paused']))
    # the flag starts pending; every driven exit clears it (exe 0x438757 /
    # 0x438785 / 0x4387B6 / 0x4387EF..0x438810)
    m.uc.mem_write(this + pend_rel, bytes([1]))
    m.uc.mem_write(idcell, pack('<I', inp['id']))
    m.uc.mem_write(trigcell, pack('<I', inp['trig']))
    m.uc.mem_write(sacell, pack('<I', data))
    m.uc.mem_write(cstr, pack('<iii', 1, 5, 16))
    m.uc.mem_write(data, b'area1\x00')

    if side == 'ours':
        gs = blk_alloc(0x200)
        mp = blk_alloc(0x100)
        m.uc.mem_write(gs + mode_rel, pack('<I', inp['mode']))
        m.uc.mem_write(mp + perm_rel, bytes([inp['perm']]))
    else:
        # the exe folds GetGameSave()/GetMultiplayerSettings() into
        # direct CInfGame reads (waiver 1)
        m.uc.mem_write(game + mode_rel, pack('<I', inp['mode']))
        m.uc.mem_write(game + perm_rel, bytes([inp['perm']]))

    # the one compared call: the host-side area transition itself
    m.add_stub({'name': 'CInfGame::sub_5C4AD0', 'kind': 'code',
                'addr': addrs['sub_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, 0],
                'default': {'ret': 0}})

    # exe CRT/CString seams (waiver 2): plain rets, no recorded writes
    for nm, addr, ret in (('InterlockedIncrement', 0x847138, 1),
                          ('InterlockedDecrement', 0x847140, 1),
                          ('operator delete', 0x7FC984, 0),
                          ('lstrlenA', 0x84713C, 0),
                          ('EnterCriticalSection', 0x8472CC, 0),
                          ('LeaveCriticalSection', 0x8472C8, 0)):
        spec = {'name': nm, 'kind': 'iat', 'addr': addr, 'conv': 'cdecl',
                'nargs': 1, 'default': {'ret': ret}, 'inline_ok': True}
        spec['pop'] = 0 if nm == 'operator delete' else 4
        m.add_stub(spec)

    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['og_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetGameSave', 'kind': 'code',
                    'addr': addrs['gsv_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': gs}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetMultiplayerSettings',
                    'kind': 'code', 'addr': addrs['mps_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None], 'default': {'ret': mp},
                    'inline_ok': True})
        m.add_stub({'name': 'CRT free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'CRT malloc', 'kind': 'iat',
                    'addr': addrs['malloc_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': MALLOC_RET}, 'inline_ok': True})
        m.add_stub({'name': 'CRT memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})

    return m


BASE = dict(conn=1, host=1, paused=0, mode=0x55, perm=0, id=7, trig=42)

SETS = {
    # no connection: pending cleared, answer 0, no sub_5C4AD0
    'sp-conn-false': dict(BASE, conn=0),
    # paused world: pending cleared, answer 0
    'sp-host-paused': dict(BASE, paused=1),
    # dialog save mode 0x182: pending cleared, answer 0
    'sp-host-mode-182': dict(BASE, mode=0x182),
    # cutscene save mode 0x502: pending cleared, answer 0
    'sp-host-mode-502': dict(BASE, mode=0x502),
    # host-permitted dialog: pending cleared, answer 0
    'sp-host-permitted': dict(BASE, perm=1),
    # the success arm: sub_5C4AD0(game, 7, 42, CString) fires, pending
    # cleared, answer 1
    'sp-host-success': dict(BASE),
}
