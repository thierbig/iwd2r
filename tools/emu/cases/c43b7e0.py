"""0x43B7E0 CBaldurMessage::CanResolveDeleteAreaPoll -- emulator case.

Shape (exe 0x43B7E0..0x43B97B; ours
?CanResolveDeleteAreaPoll@CBaldurMessage@@QAEEXZ 0x6745E0..0x67476C):
the area-delete poll resolver.  Both sides: session guards (exe reads the
inlined accessor bytes [chitin+0x1032]/[+0x1033]; ours calls
CNetwork::GetSessionOpen/GetSessionHosting on the CNetwork embedded at
chitin+0x952 -- same embedding both sides); loop 1 over seats 0..bound-1
skipping the local seat [chitin+0x10DC] compares m_pnDeleteAreaVoters[seat]
against CNetwork::GetPlayerID(seat) -- any mismatch means the vote set is
stale and the poll resolves (TRUE); loop 2 scans the votes for
DELETEAREA_PENDING_VOTE ('p' = 0x70) among seats with a non-zero voter
(pending flag, sticky); loop 3 over the hardcoded six party slots asks the
game for each slot's character (exe inline party-id table
[game+0x3816+slot*4]; ours GetFixedOrderCharacterId), GetShares the sprite
async (SUCCESS only; a miss skips the state read AND the release), tests
STATE_DEAD (0x800) on the sprite -- the first alive slot releases the share
and resolves TRUE (unless pending, which forces FALSE at the final gate),
an exhausted all-dead walk falls out FALSE.

Dual-planted message layout (exe listing vs live PDB; both sides now
compile CBaldurMessage at pack(2) -- src/CMessage.h pragma pack -- and
the build-time asserts below stay as drift alarms):
    field                     exe    ours          values planted
    m_pnDeleteAreaVotes[6]     7C b   7C b          inp votes bytes
    m_pnDeleteAreaVoters[6]    82 d   82 d          inp voters dwords
    CChitin::m_nLocalPlayer   10DC b 10DC d (width drift; upper bytes
                               zero-planted so the dword read sees the
                               same value the exe's byte read does)
    CGameSprite state        obj+5BC obj+614    inp state
    party id table            game+3816+slot*4 (exe only; ours gets the
                               same values from the GetFixedOrderCharacterId
                               stub's rets)
    CNetwork embed            chitin+952 (same both sides)

Mechanism divergences (same engine objects; ours calls what the exe
inlines, all inline_ok pure reads scripted from the planted values):
GetSessionOpen/GetSessionHosting (exe tests chitin+0x1032/0x1033 bytes
inline), GetObjectGame/GetObjectArray (exe loads [baldur]+0x1C54 and adds
0x372C inline; ours walks the ILT pair, 2x GetObjectGame + 1x
GetObjectArray per GetShare and again per ReleaseShare),
GetFixedOrderCharacterId (exe reads the planted [game+0x3816+slot*4]
table inline).  Recorded on both sides: CNetwork::GetPlayerID,
CGameObjectArray::GetShare/ReleaseShare.

Image constants asserted, never planted: exe .data 0x84D59C = 06 (the
seat bound, CMultiplayerSettings::MAX_PLAYERS), 0x84CF77 = 70 (the
DELETEAREA_PENDING_VOTE byte the exe loads from the global where ours
compares the immediate 0x70 -- same value, checked live), 0x851878 =
ff ff ff ff (the exe's ax>=6 fallback party id -- unreachable, loop 3's
bound is the hardcoded immediate 6 on both sides), 0x85186C = 00
(SUCCESS), 0x851873 = 00 (THREAD_ASYNCH); ours' map-resolved
?MAX_PLAYERS@CMultiplayerSettings@@2EB and ?SUCCESS/?THREAD_ASYNCH
@CGameObjectArray@@2EB carry the identical bytes.

Masks (width-only, both sides): GetShare threadNum byte 0xFF (ours
`mov cl,[THREAD_ASYNCH]` leaves garbage in ecx's upper bytes, exe
xor-cleans) and the &pObject stack-local slot 0 (exe reuses [esp+0x10],
ours [ebp-8] -- different per-side frame addresses); GetPlayerID receiver
and seat unmasked (chitin+0x952 and a clean 0..5 seat both sides);
ReleaseShare threadNum 0xFF for uniformity.  Everything else unmasked --
notably GetShare's character id (the party[slot] value must match) and
the timeout (-1).

No CList node-pool traffic on either side.

Expected verdict: EQUAL per set -- the blocks allocate in identical order
so raw receiver compares land on equal addresses; the streams reduce per
set: not-host stops at the session guard with an empty stream; stale-voter
records GetPlayerID once and resolves TRUE; resolved-alive walks loop 1
(5 GetPlayerID, local seat skipped), finds slot 0 alive (1 GetShare +
1 ReleaseShare) and returns TRUE; pending-vote drives the same stream but
the pending vote flips the final gate to FALSE; dead-party exhausts loop 3
(5 GetPlayerID + 6 GetShare + 6 ReleaseShare) and returns FALSE;
share-miss runs the six GetShare rounds with no ReleaseShare at all
(non-SUCCESS skips the state read and the release) and returns FALSE.
"""

CASE = {
    'name': 'CBaldurMessage_CanResolveDeleteAreaPoll',
    'short': 'delarea',
    'exe': 0x43B7E0,
    'ours': ('map', '?CanResolveDeleteAreaPoll@CBaldurMessage@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'gpid_orig': 0x7A7220,
        'gpid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releaseshare_orig': 0x599E70,
        'releaseshare_ours': ('map',
                              '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'baldur_orig': 0x8CF6DC,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'mp_orig': 0x84D59C,
        'mp_ours': ('map', '?MAX_PLAYERS@CMultiplayerSettings@@2EB'),
        'vc_orig': 0x84CF77,
        'fb_orig': 0x851878,
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'ogg_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gfoc_ours': ('map', '?GetFixedOrderCharacterId@CInfGame@@QAEHF@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides so the raw receiver compares
    # (chitin+0x952, game+0x372C) land on equal addresses.
    this = blk_alloc(CASE['this_size'])
    chit = blk_alloc(0x1100)   # covers chitin+0x10DC (local seat)
    bald = blk_alloc(0x1D00)   # covers exe's inline [baldur]+0x1C54
    game = blk_alloc(0x3840)   # covers exe [game+0x3816+slot*4], slot<6
    obj = blk_alloc(0x640)     # covers ours state at obj+0x614
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['mp_orig'], 1) == b'\x06'
        assert m.uc.mem_read(addrs['vc_orig'], 1) == b'\x70'
        assert m.uc.mem_read(addrs['fb_orig'], 4) == b'\xff\xff\xff\xff'
        assert m.uc.mem_read(addrs['suc_orig'], 1) == b'\x00'
        assert m.uc.mem_read(addrs['ta_orig'], 1) == b'\x00'
    else:
        assert m.uc.mem_read(addrs['mp_ours'], 1) == b'\x06'
        assert m.uc.mem_read(addrs['suc_ours'], 1) == b'\x00'
        assert m.uc.mem_read(addrs['ta_ours'], 1) == b'\x00'

    # -- per-side layout (live PDB for ours; listing literals for the exe)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cf = layout.our_offsets(pdb, 'CBaldurMessage')
        assert cf['m_pnDeleteAreaVotes'][0] == 124
        assert cf['m_pnDeleteAreaVoters'][0] == 130
        off_state = layout.nested_offset(pdb, 'CGameSprite',
                                         ('m_baseStats', 'm_generalState'))
        assert off_state == 0x614
        ofs = dict(votes=cf['m_pnDeleteAreaVotes'][0],
                   voters=cf['m_pnDeleteAreaVoters'][0],
                   state=off_state)
    else:
        ofs = dict(votes=0x7C, voters=0x82, state=0x5BC)

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    m.uc.mem_write(addrs['baldur_' + side], struct.pack('<I', bald))
    # the exe loads the CInfGame pointer INLINE from [g_pBaldurChitin]+0x1C54
    # (0x43b8c0; ours goes through the GetObjectGame stub instead)
    m.uc.mem_write(bald + 0x1C54, struct.pack('<I', game))
    if side == 'orig':
        # the exe's inlined session-accessor bytes (ours reads the same
        # inp values back from the GetSessionOpen/Hosting stubs)
        m.uc.mem_write(chit + 0x1032, struct.pack('<B', inp['open']))
        m.uc.mem_write(chit + 0x1033, struct.pack('<B', inp['host']))
        # exe-only inline party-id table
        for i, pid in enumerate(inp['party']):
            m.uc.mem_write(game + 0x3816 + i * 4, struct.pack('<I', pid))
    # m_nLocalPlayer: exe reads a byte at chitin+0x10DC, ours a dword at
    # the same offset -- plant the byte and zero the upper three so the
    # dword read sees the same value both sides.
    m.uc.mem_write(chit + 0x10DC, struct.pack('<I', inp['local']))
    for i in range(6):
        m.uc.mem_write(this + ofs['votes'] + i,
                       struct.pack('<B', inp['votes'][i]))
        m.uc.mem_write(this + ofs['voters'] + i * 4,
                       struct.pack('<I', inp['voters'][i]))
    m.uc.mem_write(obj + ofs['state'], struct.pack('<I', inp['state']))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': addrs['gpid_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['pid']}})
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None],  # BYTE threadNum,
          # &pObject is a per-side stack-frame slot
          'default': {'writes': [(2, [obj])], 'ret': inp['shrc']}}
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    if side == 'ours':
        # Ours calls what the exe inlines -- pure reads, scripted from the
        # same inp values the exe's planted bytes carry (inline_ok:
        # filtered from the compared streams on ours' side only).
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['host']},
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['ogg_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game},
                    'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'default': {'ret': game + 0x372C},
                    'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetFixedOrderCharacterId',
                    'kind': 'code', 'addr': addrs['gfoc_ours'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'default': {'ret': 0},
                    'rets': list(inp['party']), 'inline_ok': True})
    return m


W = dict(open=1, host=1, local=1, pid=0x3000, shrc=0, state=0x800,
         party=[0x400 + i for i in range(6)],
         voters=[0x3000] * 6, votes=[0] * 6)

SETS = {
    # Session guard: not hosting -> FALSE before any call.
    'not-host': dict(W, host=0),
    # Voter[0] disagrees with GetPlayerID(0) -> stale -> TRUE after one
    # GetPlayerID.
    'stale-voter': dict(W, voters=[0x1111, 0x3000, 0x3000, 0x3000,
                                   0x3000, 0x3000]),
    # Slot 0 alive -> resolve TRUE (1 GetShare + 1 ReleaseShare).
    'resolved-alive': dict(W, state=0x41),
    # Same walk, but a pending vote flips the final gate -> FALSE.
    'pending-vote': dict(W, state=0x41, votes=[0, 0, 0x70, 0, 0, 0]),
    # Every slot dead -> loop 3 exhausts (6 GetShare + 6 ReleaseShare)
    # -> FALSE.
    'dead-party': dict(W),
    # GetShare misses (non-SUCCESS) -> no state read, no release ->
    # exhaust -> FALSE.
    'share-miss': dict(W, shrc=5),
}
