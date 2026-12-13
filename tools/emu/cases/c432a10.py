"""0x432A10 CBaldurMessage::OnCharacterPartyOrderStatus -- roster overflow apply.

exe (annotate 0x432A10, /tmp/task97-nsb5/exe-432A10.txt):
    if [bchitin+0x1033] == 1 (hosting, inlined CNetwork::GetSessionHosting) -> exit
    if [bchitin+0x1032] == 0 (session closed, inlined GetSessionOpen)       -> exit
    if nMsgFrom != byte [gchitin+0x10E0] (m_nHostPlayer)                    -> exit
    cnt static = [0x85E670] (= 3, SPEC_MSG_HEADER_LENGTH, pefile-verified
    byte-equal to our CNetwork::SPEC_MSG_HEADER_LENGTH -- compare-by-value,
    no planting, c4668b0 rule); loop 1 x6: playerID/data dword pair at
    pData[cnt], Find(playerID, objID, &desired[n]) on game+0x375A; fail ->
    [ebx] = [0x851878] (INVALID_INDEX, = our -1, same rule)
    benchCount byte at pData[51] (`mov [esp+0x2c], al` dead arg-slot write);
    benchCount != 0 -> new[](benchCount*4) at 0x7FC95B, bench pairs from
    pData[52], Find per entry with &out = the new[] cursor (`push edi`)
    APR 0x5AE020 receiver game: ApplyPartyRoster(&desired, count, overflow)
       -- exe pushes the count with `movzx di, byte [esp+0x2c]`: a 16-bit
       movzx into di does NOT zero edi bits 16-31, so the recorded count
       arg carries the stale upper 16 of the new[] cursor in edi (ours
       pushes a clean dword) -> compare at the declared SHORT width
    if [bchitin+0x1C88] (m_pEngineWorld) == [bchitin+0x3C4] (pActiveEngine)
       and GetType(engineWorld)==GetActivePanelID(engineWorld) (GetType is
       the shared always-0 CVidInf::GetType, waiver 121-G14 -- ours folds
       to `== 0`, so the panel stub returns the set value on BOTH sides and
       GetType runs exe-only inline_ok):
       game WORD +0x3878 = count; engineWorld +0x1138 = -1; CEP 0x799CA0
       (exe DIRECT; ours virtual via [vtbl+0xF4], planted to the same stub)
    benchCount != 0 -> delete[](overflow) 0x7FC984; exit ret 0xC, al=1/0

ours (src/CMessage.cpp 4995): same shape with the drifts above -- Find
receiver game+0x370C (m_cRemoteObjectArray member drift), game WORD member
+0x3830, engineWorld +0x1128.  Those member-offset drift writes live in the
blk ('other') region: with 'this_class': None there is no field_map, they
break seq_eq but never enter the state diff, so the honest verdict is
EQUAL(state) on every set (machine.py: sd is blind to 'other' writes).
The receiver is untouched by both bodies (ECX=this is never read; exe side
runs 'cdecl' so no this is even set) -- hence this_class None and a small
this block.  GetSessionHosting/GetSessionOpen and GetObjectGame run REAL
UNSTUBBED on ours (trivial getters returning m_bIsHost/m_bConnectionEstab-
lished at cNetwork 0x6E1/0x6E0 -> chitin+0x1033/0x1032, asserted; 2-inst
accessor, c502eb0 precedent) while the exe inlines the same reads of the
same planted bytes.  Statics need no planting (0x85E670=3 / 0x851878=-1,
pefile-verified both PEs).

NEEDS-STATE group: planted fake objects -- game/chitin/engineWorld/vtbl/
overflow/msg/data in the same blk_alloc order on both sides so every
recorded pointer compares; both chitin globals -> the same chitin blk (the
exe reads pActiveEngine off bchitin+0x3C4, ours off gchitin+0x3C4 -- same
planted value keeps the branch decision identical); [chitin+0x1C54] = game
(exe listing literal) vs ours layout.our_offsets m_pObjectGame (no-hard-
coded-offsets rule); m_pEngineWorld 0x1C88 both (listing literal == ours
offset, asserted); pActiveEngine 0x3C4 both (ours layout, asserted), value
= engineWorld or a stray block per set.  [engineWorld] = vtbl and
[vtbl+0xF4] = the CheckEnableLeftPanel stub (ours' virtual call; exe
direct, never reads the vtable).  Message blob: spec header 01 02 03 at
pData[0..2] (unread by this body), 6 playerID/objID pairs at pData[3+8i],
benchCount byte at pData[51], bench pairs from pData[52]; dwSize = the
real wire length (3 + 48 + 1 + 8*bench).  new[]/delete[] compare their
args (count*4 pins benchCount BY VALUE, incl. set9's 1020; delete's arg
pins the overflow pointer); APR's overflow arg compares (NULL when
benchCount==0).

SETS sweep: full success (8 Find TRUE -> APR + panel==0 UI writes + CEP +
delete), each guard arm (hosting / session-closed / wrong sender -> zero
calls, ret 0), zero overflow (no new/delete, APR overflow=NULL, UI writes
still run), pActiveEngine != engineWorld (UI branch skipped), active panel
!= 0 (UI branch skipped), every Find FALSE (INVALID_INDEX into desired[]
and the overflow entries), and benchCount=255 (new[] arg 1020, 261 Finds,
blob 2092 bytes).
"""

import struct
from pathlib import Path

# exe side: frozen listing literals.  ours side: resolved live in build().
EXE_CONN_EST = 0x1032   # CNetwork::m_bConnectionEstablished (cNetwork 0x6E0)
EXE_IS_HOST = 0x1033    # CNetwork::m_bIsHost (cNetwork 0x6E1)
EXE_HOST_PLAYER = 0x10E0  # CNetwork::m_nHostPlayer (cNetwork 0x78E)
EXE_G_GAME_MEMBER = 0x1C54    # CBaldurChitin -> CInfGame*
EXE_ENGINE_WORLD = 0x1C88     # CBaldurChitin -> CScreenWorld*
EXE_ACTIVE_ENGINE = 0x3C4     # CChitin::pActiveEngine

CASE = {
    'name': 'CBaldurMessage::OnCharacterPartyOrderStatus',
    'short': 'BaldurMessage::OnCharacterPartyOrderStatus',
    'exe': 0x432A10,
    'ours': 'CBaldurMessage::OnCharacterPartyOrderStatus',
    'convention': 'thiscall',
    # receiver untouched by both bodies (exe even runs as cdecl); the
    # member drift writes are blk-region, so no field_map -- EQUAL(state)
    'this_class': None,
    # contract keys; runtime-inert with this_class None (run.py only
    # dereferences members/field_mapped under a real class, and build()
    # allocates the receiver block itself at 0x10)
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {'find_orig': 0x59B300,
              'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'apr_orig': 0x5AE020,
              'apr_ours': ('map', '?ApplyPartyRoster@CInfGame@@QAEHPAHF0@Z'),
              'panel_orig': 0x691130,
              'panel_ours': ('map', '?GetActivePanelID@CScreenWorld@@QAEHXZ'),
              'cep_orig': 0x799CA0,
              'cep_ours': ('map', '?CheckEnableLeftPanel@CBaldurEngine@@UAEXXZ'),
              'gettype_orig': 0x7ABB90,   # exe-only (ours folds ==0, w121-G14)
              'new_orig': 0x7FC95B,
              'new_ours': ('map', '??_U@YAPAXI@Z'),
              'delete_orig': 0x7FC984,
              'delete_ours': ('map', '??_V@YAXPAX@Z'),
              'bchitin_orig': 0x8CF6DC,
              'bchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gchitin_orig': 0x8CF6D8,
              'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A')},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(0x10)        # receiver never read (sentinel)
    game = blk_alloc(0x4000)      # covers exe WORD +0x3878 / ours +0x3830
    chitin = blk_alloc(0x2000)    # covers 0x10E1 / 0x1C88 / 0x3C4
    engine = blk_alloc(0x1140)    # covers exe +0x1138 / ours +0x1128
    vtbl = blk_alloc(0x100)
    overflow = blk_alloc(0x400)   # set9 needs 255*4 = 1020 bytes
    msgblk = blk_alloc(4)
    datablk = blk_alloc(0x900)    # set9 blob is 2092 bytes
    szblk = blk_alloc(4)
    other = blk_alloc(0x10)       # set6's decoy pActiveEngine target
    m = Machine(side, pe, addrs[side],
                'cdecl' if side == 'orig' else 'thiscall',
                this, 0x10,
                [('nMsgFrom', msgblk, 4, 'val'),
                 ('pData', datablk, 0x900, 'ref'),
                 ('dwSize', szblk, 4, 'val')])

    if side == 'orig':
        off_conn, off_host = EXE_CONN_EST, EXE_IS_HOST
        off_hostplr = EXE_HOST_PLAYER
        off_game, off_engine, off_active = (EXE_G_GAME_MEMBER,
                                            EXE_ENGINE_WORLD,
                                            EXE_ACTIVE_ENGINE)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_conn = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished'))
        off_host = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bIsHost'))
        off_hostplr = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_nHostPlayer'))
        off_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        off_engine = layout.our_offsets(pdb, 'CBaldurChitin')['m_pEngineWorld'][0]
        off_active = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        assert off_conn == EXE_CONN_EST, \
            f'ours m_bConnectionEstablished drifted: {off_conn:#x}'
        assert off_host == EXE_IS_HOST, \
            f'ours m_bIsHost drifted: {off_host:#x}'
        assert off_hostplr == EXE_HOST_PLAYER, \
            f'ours m_nHostPlayer drifted: {off_hostplr:#x}'
        assert off_game == EXE_G_GAME_MEMBER, \
            f'ours m_pObjectGame drifted: {off_game:#x}'
        assert off_engine == EXE_ENGINE_WORLD, \
            f'ours m_pEngineWorld drifted: {off_engine:#x}'
        assert off_active == EXE_ACTIVE_ENGINE, \
            f'ours pActiveEngine drifted: {off_active:#x}'

    # both chitin globals point at the SAME chitin block so the exe's
    # bchitin+0x3C4 vs ours' gchitin+0x3C4 pActiveEngine reads agree
    m.uc.mem_write(addrs['bchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_conn, struct.pack('<B', inp['gso']))
    m.uc.mem_write(chitin + off_host, struct.pack('<B', inp['gsh']))
    m.uc.mem_write(chitin + off_hostplr, struct.pack('<B', inp['host']))
    m.uc.mem_write(chitin + off_game, struct.pack('<I', game))
    m.uc.mem_write(chitin + off_engine, struct.pack('<I', engine))
    active = engine if inp['world'] == 'ENGINE' else other
    m.uc.mem_write(chitin + off_active, struct.pack('<I', active))
    # ours' CheckEnableLeftPanel is a virtual call: [engineWorld] -> vtbl,
    # [vtbl+0xF4] -> the stub (same real address the exe calls directly)
    m.uc.mem_write(engine, struct.pack('<I', vtbl))
    # #248 CObject vtable prefix (+2 slots) puts ours' CheckEnableLeftPanel
    # on +0xFC where the exe's is +0xF4
    m.uc.mem_write(vtbl + (0xF4 if side == 'orig' else 0xFC),
                   struct.pack('<I', addrs['cep_' + side]))

    # message blob: 3-byte spec header (unread here), 6 pairs, count byte,
    # bench pairs; dwSize = the real wire length
    blob = bytearray(0x900)
    blob[0:3] = b'\x01\x02\x03'
    o = 3
    for i in range(6):
        struct.pack_into('<II', blob, o, 100 + i, 0x1000 + i)
        o += 8
    bench = inp['bench']
    blob[o] = bench
    o += 1
    for i in range(bench):
        struct.pack_into('<II', blob, o, 500 + i, 0x2000 + i)
        o += 8
    m.uc.mem_write(datablk, bytes(blob))
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['msg_from']))
    m.set_arg('dwSize', 0, struct.pack('<I', o))

    # Find: receiver drift game+0x375A (exe) vs game+0x370C (ours) and a
    # per-side &out (stack local in loop 1, new[] cursor in the bench loop)
    # -> mask; playerID/objID compare in full.  Successes feed 'GAME'
    # through the pointer slot (stack write in loop 1, heap entry in bench).
    find = {'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
            'addr': addrs['find_' + side], 'conv': 'thiscall',
            'nargs': 3, 'pop': 12,
            'arg_masks': [0, None, None, 0],
            'default': {'ret': 0}}
    find_rets = [1 if r else 0 for r in inp['find_rets']]
    if find_rets:
        find['rets'] = find_rets
        # successes feed the fake game pointer through the &out slot
        find['rets_writes'] = [[(2, [game])] if r else [] for r in find_rets]
    m.add_stub(find)
    # APR receiver = game base on both sides (compare); &desired is a
    # per-side stack local (mask); the count slot is masked at its
    # declared SHORT width (exe's stale-upper-16 movzx di, ours clean);
    # the overflow pointer compares (NULL when benchCount == 0)
    m.add_stub({'name': 'CInfGame::ApplyPartyRoster', 'kind': 'code',
                'addr': addrs['apr_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0, 0xFFFF, None],
                'default': {'ret': 0}})
    # exe: GetActivePanelID() == CVidInf::GetType() == 0 (waiver 121-G14);
    # ours: GetActivePanelID() == 0.  The stub returns the set value on
    # BOTH sides, so the branch condition is the same; GetType is exe-only.
    m.add_stub({'name': 'CScreenWorld::GetActivePanelID', 'kind': 'code',
                'addr': addrs['panel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['panel']}})
    m.add_stub({'name': 'CBaldurEngine::CheckEnableLeftPanel', 'kind': 'code',
                'addr': addrs['cep_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    if side == 'orig':
        m.add_stub({'name': 'CVidInf::GetType', 'kind': 'code',
                    'addr': addrs['gettype_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    # operator new[]/delete[]: cdecl, caller cleans (add esp,4) on both
    # sides; the size arg pins benchCount BY VALUE, the delete arg pins
    # the overflow pointer; call PRESENCE matters -> not inline_ok
    m.add_stub({'name': 'operator new[]', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': overflow}})
    m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                'addr': addrs['delete_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    # full success: 6 + 2 Find TRUE, new[], APR, panel==0 UI writes, CEP,
    # delete[]; ret 1
    'set1-full-success': dict(msg_from=7, host=7, gsh=0, gso=1,
                              bench=2, panel=0, world='ENGINE',
                              find_rets=[1] * 8),
    # hosting guard: [bchitin+0x1033]==1 -> zero calls, ret 0
    'set2-hosting-guard': dict(msg_from=7, host=7, gsh=1, gso=1,
                               bench=2, panel=0, world='ENGINE',
                               find_rets=[]),
    # session-closed guard: [bchitin+0x1032]==0 -> zero calls, ret 0
    'set3-session-closed': dict(msg_from=7, host=7, gsh=0, gso=0,
                                bench=2, panel=0, world='ENGINE',
                                find_rets=[]),
    # wrong sender: nMsgFrom != host byte -> zero calls, ret 0
    'set4-wrong-sender': dict(msg_from=8, host=7, gsh=0, gso=1,
                              bench=2, panel=0, world='ENGINE',
                              find_rets=[]),
    # zero overflow: no new[]/delete[], APR(&desired, 0, NULL), UI writes
    # still run; ret 1
    'set5-no-bench': dict(msg_from=7, host=7, gsh=0, gso=1,
                          bench=0, panel=0, world='ENGINE',
                          find_rets=[1] * 6),
    # pActiveEngine != m_pEngineWorld: Find/new[]/APR/delete[] run, UI
    # branch skipped (no panel/CEP); ret 1
    'set6-world-skip': dict(msg_from=7, host=7, gsh=0, gso=1,
                            bench=2, panel=0, world='OTHER',
                            find_rets=[1] * 8),
    # active panel != GetType()==0: same skip shape as set6; ret 1
    'set7-panel-nonzero': dict(msg_from=7, host=7, gsh=0, gso=1,
                               bench=2, panel=7, world='ENGINE',
                               find_rets=[1] * 8),
    # every Find FALSE: INVALID_INDEX into desired[] (stack, dropped) and
    # the overflow entries (heap, kept); APR/UI/delete[] still run; ret 1
    'set8-find-fails': dict(msg_from=7, host=7, gsh=0, gso=1,
                            bench=2, panel=0, world='ENGINE',
                            find_rets=[0] * 8),
    # max overflow: 255 entries -> new[] arg 1020, 261 Finds, blob 2092
    # bytes, APR count byte 0xFF; ret 1
    'set9-bench-max': dict(msg_from=7, host=7, gsh=0, gso=1,
                           bench=255, panel=0, world='ENGINE',
                           find_rets=[1] * 261),
}
