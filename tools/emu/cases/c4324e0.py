"""0x4324E0 CBaldurMessage::OnCharacterPartyOrderRequest -- roster answer.

exe (listing /tmp/t156b/exe4324e0.txt, ret 0xC at 0x4325fb):
    if [bchitin 0x8CF6DC + 0x1033] == 0 (hosting, inlined) -> ret 0
    if [bchitin + 0x1032] == 0 (connection, inlined) -> ret 0
    esi = SPEC_MSG_HEADER_LENGTH [0x85E670] = 3, edi = pData
    main walk x6: pid = [esi+edi], oid = [esi+edi+4], esi += 8;
      Find 0x59B300(receiver = [bchitin+0x1C54]+0x375A, pid, oid,
      out = ebx = &desired[n] -- the callee stores localObjectID there)
      FALSE -> [ebx] = INVALID_INDEX [0x851878]; ebx += 4
    count byte = [esi+edi] (pData[51]); 0 -> ebx = NULL (no alloc)
    else ebp = count & 0xff, operator new[] 0x7FC95B(size ebp*4) ->
      ebx = pIds; walk count times over pData+52+8*i:
      Find(..., out = edi = &pIds[i]); FALSE -> [edi] = INVALID; edi += 4
      (on TRUE the callee's out-write IS the pIds store -- net pIds[i]
      = localObjectID if hit else INVALID, same as ours' copy)
    ApplyPartyRoster 0x5AE020(game, &desired, movzx count byte, pIds)
    count != 0 -> operator delete[] 0x7FC984(pIds); ret 1

ours (src/CMessage.cpp 4873): same shape.  Guards via accessors (exe
inlines) -> ours-only inline_ok GetSessionHosting/GetSessionOpen/
GetObjectGame/GetRemoteObjectArray stubs ('map?' tolerates a build that
inlines the header-inline accessor).  Find's out slot is a stack local
on ours (&localObjectID) but pIds itself on the exe -- masked 0; the
stub's scripted write lands localObjectID in pIds on the exe and in the
local ours then copies, so the final b_ids bytes compare either way.
desired[] is a stack local both sides and APR's pDesiredPartyIds arg is
per-side stack (mask 0).  Ours calls ApplyPartyRoster(LONG*...) ->
mangle PAHF0 (map-verified); exe's is the same push order
(&desired, count, pIds).

SETS sweep: both guards bail (ret 0, zero calls); cnt=0 all-hit /
all-miss (INVALID arm); cnt=1 mixed (overflow slot 0 misses -> INVALID
stored); cnt=2 overflow all-miss; cnt=200 boundary (SHORT read must
zero-extend -- exe `and ebp,0xff` / ours SHORT, new size 800, count arg
200); ret 1 on every body arm.

NEEDS-STATE group: this/game/chitin/pdata/nmsgfrom/dwsize/b_ids
blk_alloc'd in the same order on both sides so recorded pointers
compare.  Both chitin globals -> the same chitin blk (exe gates read
bchitin; ours' accessor receivers read g_pChitin / g_pBaldurChitin --
same planted bytes; offsets asserted == the exe literals).  b_ids holds
the overflow ids (stub writes + body INVALID stores) -> EQUAL(state)
ceiling; the wire parse itself is proven by Find's 6+count scripted
pid/oid args (distinct per slot).
"""

import struct
from pathlib import Path

# exe side: frozen listing literals.  ours side: resolved live in build().
EXE_CONN_EST = 0x1032   # CNetwork::m_bConnectionEstablished
EXE_IS_HOST = 0x1033     # CNetwork::m_bIsHost
EXE_G_GAME_MEMBER = 0x1C54  # CBaldurChitin -> CInfGame*
EXE_SPEC_HDR = 0x85E670  # CNetwork::SPEC_MSG_HEADER_LENGTH (dword 3)
EXE_INVALID = 0x851878   # CGameObjectArray::INVALID_INDEX (dword -1)

CHARID = 0x1234          # localObjectID handed back by every Find hit


def _wire(cnt):
    b = bytearray(b'\x01\x02\x03')
    for i in range(6):
        b += struct.pack('<i', 0x1000 + i)   # pid slot i (at 3+8*i)
        b += struct.pack('<i', 0x2000 + i)   # oid slot i
    b.append(cnt)                            # overflow count (pData[51])
    for j in range(cnt):
        b += struct.pack('<i', 0x3000 + j)   # overflow pid (at 52+8*j)
        b += struct.pack('<i', 0x4000 + j)   # overflow oid
    return bytes(b)


CASE = {
    'name': 'CBaldurMessage::OnCharacterPartyOrderRequest',
    'short': 'BaldurMessage::OnCharacterPartyOrderRequest',
    'exe': 0x4324E0,
    'ours': 'CBaldurMessage::OnCharacterPartyOrderRequest',
    'convention': 'thiscall',
    # receiver is never read by either body; with this_class None there
    # is no field_map (c432050 rule)
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {'find_orig': 0x59B300,
              'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'apr_orig': 0x5AE020,
              'apr_ours': ('map', '?ApplyPartyRoster@CInfGame@@QAEHPAHF0@Z'),
              'new_orig': 0x7FC95B,
              'new_ours': ('map', '??_U@YAPAXI@Z'),
              'delete_orig': 0x7FC984,
              'delete_ours': ('map', '??_V@YAXPAX@Z'),
              'bchitin_orig': 0x8CF6DC,
              'bchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gchitin_orig': 0x8CF6D8,
              'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
              'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
              'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'rroa_ours': ('map?', '?GetRemoteObjectArray@CInfGame@@'
                            'QAEPAVCGameRemoteObjectArray@@XZ')},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(0x10)      # receiver sentinel (never read)
    game = blk_alloc(0x40)      # Find/APR receiver value (never deref'd)
    chitin = blk_alloc(0x2000)  # gates 0x1032/0x1033, game member 0x1C54
    psize = (51 + 8 * inp['cnt'] + 3) & ~3
    pdata = blk_alloc(psize)    # wire buffer (arg 'ref')
    nmsgfrom = blk_alloc(4)
    dwsize = blk_alloc(4)
    bsize = max(0x10, (4 * inp['cnt'] + 3) & ~3)
    b_ids = blk_alloc(bsize)    # new[] ret / overflow id stores
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('nMsgFrom', nmsgfrom, 4, 'val'),
                 ('pByteMessage', pdata, psize, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['msgFrom']))
    m.set_arg('dwSize', 0, struct.pack('<I', 51 + 8 * inp['cnt']))
    m.set_arg('pByteMessage', 0, _wire(inp['cnt']))

    if side == 'orig':
        off_conn, off_host = EXE_CONN_EST, EXE_IS_HOST
        off_game = EXE_G_GAME_MEMBER
        game_ptr = game
        # the exe loads its header-length/INVALID constants flat out of
        # its own image -- pin them so a drifted image fails loudly
        assert m.uc.mem_read(EXE_SPEC_HDR, 4) == struct.pack('<I', 3), \
            'exe SPEC_MSG_HEADER_LENGTH image value drifted'
        assert m.uc.mem_read(EXE_INVALID, 4) == struct.pack('<i', -1), \
            'exe INVALID_INDEX image value drifted'
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_conn = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished'))
        off_host = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bIsHost'))
        off_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        rmt_off = layout.our_offsets(pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        assert off_conn == EXE_CONN_EST, \
            f'ours m_bConnectionEstablished drifted: {off_conn:#x}'
        assert off_host == EXE_IS_HOST, f'ours m_bIsHost drifted: {off_host:#x}'
        assert off_game == EXE_G_GAME_MEMBER, \
            f'ours m_pObjectGame drifted: {off_game:#x}'
        game_ptr = game

    # both chitin globals -> the same chitin blk (exe gates read
    # bchitin; ours' accessor receivers read g_pChitin/g_pBaldurChitin)
    m.uc.mem_write(addrs['bchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_conn, struct.pack('<B', inp['gso']))
    m.uc.mem_write(chitin + off_host, struct.pack('<B', inp['gsh']))
    m.uc.mem_write(chitin + off_game, struct.pack('<I', game_ptr))

    # CGameRemoteObjectArray::Find(pid, oid, &out) on game+rmt (exe
    # lea [game+0x375A], ours via the GetRemoteObjectArray stub) --
    # receivers differ when ours' rroa member drifted -> mask 0; &out
    # is stack local (ours) vs pIds slot (exe) -> mask 0.  Call count
    # (6 + count) and the per-call pid/oid args prove the wire parse.
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, 0],
                'default': {'ret': 0},
                'rets': list(inp['find']),
                # write the out slot ONLY on hits: on the exe the out
                # arg IS &pIds[i] (the stub write is the store) while
                # ours writes a stack local and copies on TRUE -- an
                # unconditional write records 2 writes per hit on the
                # exe vs 1 on ours.  Per-ret writes make both sides
                # record exactly one pIds[i] store per overflow call.
                'rets_writes': [[(2, [CHARID])] if s else []
                                for s in inp['find']]})
    # CInfGame::ApplyPartyRoster(&desired, count, pIds): desired is a
    # per-side stack local (mask 0); count compares its declared SHORT
    # width (exe movzx byte vs ours SHORT -- catches sign-extension);
    # pIds is NULL (cnt 0) or the shared b_ids blk.
    m.add_stub({'name': 'CInfGame::ApplyPartyRoster', 'kind': 'code',
                'addr': addrs['apr_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0, 0xFFFF, None],
                'default': {'ret': 1}})
    # operator new[]/delete[]: cdecl, caller cleans; call PRESENCE and
    # the size arg matter (count*4 both sides) -> not inline_ok
    new = {'name': 'operator new[]', 'kind': 'code',
           'addr': addrs['new_' + side], 'conv': 'cdecl',
           'nargs': 1, 'pop': 0, 'default': {'ret': b_ids}}
    if inp['cnt']:
        new['rets'] = [b_ids]
    m.add_stub(new)
    m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                'addr': addrs['delete_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines all three guards' loads; ours calls the accessors
        # -- ours-only stubs, inline_ok so the missing exe side does not
        # DIFF the stream; the rets still drive ours' branches
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'rets': [inp['gsh']],
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'rets': [inp['gso']],
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    # ours re-fires this per accessor chain (13+ calls);
                    # the default (not a one-shot rets list) must hand
                    # back game every time -- APR's receiver compares
                    'default': {'ret': game_ptr},
                    'inline_ok': True})
        # per-accessor re-fire of the header-inline accessor; skipped
        # when this build inlined every use
        if addrs['rroa_ours'] is not None:
            m.add_stub({'name': 'CInfGame::GetRemoteObjectArray',
                        'kind': 'code', 'addr': addrs['rroa_ours'],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [None],
                        'default': {'ret': game + rmt_off},
                        'inline_ok': True})
    return m


SETS = {
    # cnt=0, every main Find hits -> APR(desired, 0, NULL), no alloc, ret 1
    'set1-cnt0-found': dict(gso=1, gsh=1, cnt=0, msgFrom=0x2A,
                            find=[1] * 6),
    # cnt=0, every main Find misses -> INVALID arm, APR(..., 0, NULL)
    'set2-cnt0-miss': dict(gso=1, gsh=1, cnt=0, msgFrom=0x2A,
                           find=[0] * 6),
    # cnt=1, main slots 1/2 mixed, overflow slot 0 misses -> INVALID
    # stored in b_ids[0]; new/delete/APR fire
    'set3-cnt1-mixed': dict(gso=1, gsh=1, cnt=1, msgFrom=0x2A,
                            find=[1, 0, 1, 1, 1, 1, 0]),
    # cnt=2, main all hit, overflow both miss
    'set4-cnt2-overflow-miss': dict(gso=1, gsh=1, cnt=2, msgFrom=0x2A,
                                    find=[1] * 6 + [0, 0]),
    # cnt=200 boundary: SHORT read must zero-extend (exe and ebp,0xff /
    # ours SHORT) -- new size 800, APR count arg 200, 206 Find calls
    'set5-cnt200': dict(gso=1, gsh=1, cnt=200, msgFrom=0x2A,
                        find=[1] * 206),
    # session-closed gate: zero calls, ret 0
    'set6-closed': dict(gso=0, gsh=1, cnt=0, msgFrom=0x2A, find=[]),
    # not-host gate: zero calls, ret 0
    'set7-not-host': dict(gso=1, gsh=0, cnt=0, msgFrom=0x2A, find=[]),
}
