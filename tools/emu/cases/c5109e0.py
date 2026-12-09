"""0x5109E0 CMessageUnlock::Run -- trap-status message after a lock check.

Deny wheel: GetDeny(tid, THREAD_ASYNCH, &ppObj, -1) on the shared
CGameObjectArray (game+0x372C both sides), retrying on SHARED/DENIED,
bailing without any release on anything else.  On SUCCESS the target's
GetObjectType picks the arm:

- door (0x21): m_dwFlags = ((flags ^ msg.m_dwFlags) & 2) ^ flags inline,
  then operator new(0x16) and an INLINE CMessageDoorStatus build
  (vtable + tid twice + new flags + trap words + flags&1);
- container (0x11): CGameContainer::SetFlags(msg.m_dwFlags) (runs REAL
  both sides), operator new(0x14), inline CMessageContainerStatus build.

The message then goes through its own vtable's GetCommType (real on the
exe: the baked vtables 0x84D4BC/0x848EF0 slot +4 both fold to the trivial
0x43E170 `mov ax,[0x84820E]`, and word[0x84820E] is 4 -- the exe's
.rdata const table SEND/BROADCAST/BROADCAST_OTHERS/BROADCAST_FORCED/
BROADCAST_FORCED_OTHERS = 1..5 at 0x848208.., so the exe passes
BROADCAST_FORCED; ours computes it inside the 2-arg AddMessage wrapper,
which is stubbed here, so ours' GetCommType never executes -- src-check:
both overrides return BROADCAST_FORCED, same value) and
CMessageHandler::AddMessage(msg, 0 [, commtype]) -- stubbed with the
receiver masked (CBaldurChitin pool offset drifted 0x4980 -> 0x49D0) and,
on the exe side, the extra commtype arg masked (ours folds the call and
pushes two args only; its stub reads the same arity but pops 8).
ReleaseDeny(tid, THREAD_ASYNCH, -1) closes.

Not driven (exe UB, would crash before any observable difference):
- operator new returning NULL: exe derefs the NULL message at
  0x510AE1/0x510B52 (`mov eax,[esi]`); ours would AddMessage(NULL, 0).
- NULL target: the exe guard `test ecx,ecx; je 0x510ABE` sits after the
  `mov eax,[ecx]` vtable deref at 0x510A41, so it crashes first (ours
  too, in the GetObjectType vcall); the zero-fields arms are unreachable.

Kept divergence (allocation size only): ours CMessageDoorStatus is 0x18
bytes vs the exe's 0x16 -- the new size arg is masked; CMessageContainer
Status is 0x14 on both sides and stays an unmasked parity proof.  The
message is heap-allocated via a bump_new stub: vptr_norm's image-value
zap and final_state's snapshot cover only this/arg/heap, so a heap
message is what makes the two built vtables comparable at all.  Ours'
two-step ctor (extra base-vptr store 0xC5B168 before the derived vptr,
plus a different store order) still leaves one extra seq entry, so the
door/container sets land at EQUAL(state) -- empty state diff, equal
calls, equal ret -- not plain EQUAL.  The target's own flags store
(exe +0x5C4/+0x88E vs ours +0x61C/+0x8CC) is an 'other'-region write:
seq-compared at each side's own address, excluded from the state
replay; the flag MATH is compared via the message's +0xc copy.
Status/type bytes are read live per image (map symbols on ours); the
exe compares immediates 0x21/0x11, so ours' globals are asserted to
hold the same bytes.
"""

import struct
from pathlib import Path

# exe-side frozen literals (listing-verified against iwd2.exe 0x5109E0)
EXE_CHITINB = 0x8CF6DC     # CBaldurChitin* g_pBaldurChitin (exe .data)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin::m_pObjectGame (exe; ours'
#                           real GetObjectGame reads the same offset)
EXE_ARRAY_OFF = 0x372C     # CInfGame::m_cObjectArray (exe; ours' real
#                           GetObjectArray returns +0x36DC -> game_pad)
EXE_MSG_TARGET = 0x4       # CMessage::m_targetId (exe)
EXE_MSG_FLAGS = 0xC        # CMessageUnlock::m_dwFlags (exe)
EXE_DOOR_FLAGS = 0x5C4     # CGameDoor::m_dwFlags (exe)
EXE_DOOR_TRAPACT = 0x64C   # CGameDoor::m_trapActivated (exe)
EXE_DOOR_TRAPDET = 0x64E   # CGameDoor::m_trapDetected (exe)
EXE_CONT_FLAGS = 0x88E     # CGameContainer::m_dwFlags (exe)
EXE_CONT_TRAPACT = 0x896   # CGameContainer::m_trapActivated (exe)
EXE_CONT_TRAPDET = 0x898   # CGameContainer::m_trapDetected (exe)
EXE_NEW = 0x7FC95B         # operator new (exe)

# STUB_PAGE pocket, identical address both sides (planted vtable)
OFF_GT = 0x110             # CGameObject::GetObjectType slot (+4)

CASE = {
    'name': 'CMessageUnlock::Run',
    'short': 'CMessageUnlock::Run',
    'exe': 0x5109E0,
    'ours': ('map', '?Run@CMessageUnlock@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageUnlock',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_dwFlags'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'amh_orig': 0x4F7530,
        'amh_ours': ('map',
                     '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'chitinb_orig': EXE_CHITINB,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'rc_suc_orig': 0x85186C,
        'rc_suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'rc_sha_orig': 0x851870,
        'rc_sha_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'rc_den_orig': 0x851871,
        'rc_den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'rc_asy_orig': 0x851873,
        'rc_asy_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'typ_door_ours': ('map', '?TYPE_DOOR@CGameObject@@2EB'),
        'typ_cont_ours': ('map', '?TYPE_CONTAINER@CGameObject@@2EB'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    tgt = blk_alloc(0x900)   # covers ours CGameContainer 0x8D6+2
    vt = blk_alloc(0x10)
    game = blk_alloc(0x10)
    chb = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msgo = layout.our_offsets(pdb, 'CMessageUnlock')
        msg_tid = msgo['m_targetId'][0]
        msg_fl = msgo['m_dwFlags'][0]
        if inp['typ'] == 0x21:
            cls = 'CGameDoor'
        else:
            cls = 'CGameContainer'
        o = layout.our_offsets(pdb, cls)
        t_flags = o['m_dwFlags'][0]
        t_act = o['m_trapActivated'][0]
        t_det = o['m_trapDetected'][0]
        ch_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        msg_tid = EXE_MSG_TARGET
        msg_fl = EXE_MSG_FLAGS
        if inp['typ'] == 0x21:
            t_flags = EXE_DOOR_FLAGS
            t_act = EXE_DOOR_TRAPACT
            t_det = EXE_DOOR_TRAPDET
        else:
            t_flags = EXE_CONT_FLAGS
            t_act = EXE_CONT_TRAPACT
            t_det = EXE_CONT_TRAPDET
        ch_game = EXE_CHITIN_GAME
        game_pad = 0
        assert (EXE_MSG_TARGET, EXE_MSG_FLAGS) == (4, 0xC)
        assert (EXE_DOOR_FLAGS, EXE_DOOR_TRAPACT, EXE_DOOR_TRAPDET) == \
            (0x5C4, 0x64C, 0x64E)
        assert (EXE_CONT_FLAGS, EXE_CONT_TRAPACT, EXE_CONT_TRAPDET) == \
            (0x88E, 0x896, 0x898)
        assert (EXE_CHITIN_GAME, EXE_ARRAY_OFF) == (0x1C54, 0x372C)

    # message state: the two members Run reads
    m.uc.mem_write(this + msg_tid, pack('<I', inp['tid']))
    m.uc.mem_write(this + msg_fl, pack('<I', inp['mf']))

    # target object: current flags + trap words; vtable -> the planted
    # GetObjectType pocket, identical address both sides
    m.uc.mem_write(tgt + t_flags, pack('<I', inp['cur']))
    m.uc.mem_write(tgt + t_act, pack('<H', inp['act']))
    m.uc.mem_write(tgt + t_det, pack('<H', inp['det']))
    m.uc.mem_write(vt + 4, pack('<I', STUB_PAGE + OFF_GT))
    m.uc.mem_write(tgt, pack('<I', vt))

    # chitin -> game chain; ours' real GetObjectGame reads the same
    # 0x1C54 slot the exe inlines, and ours' real GetObjectArray returns
    # +0x36DC, so the planted pointer is re-based by game_pad to make
    # both sides end at the same receiver game+0x372C (c4FD1D0 pattern)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chb))
    if side == 'ours':
        m.uc.mem_write(chb + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    # rc/type bytes live out of each image; the exe compares the
    # immediates 0x21/0x11, so ours' globals must hold the same bytes
    rc = {k: m.uc.mem_read(addrs['rc_' + sfx + '_' + side], 1)[0]
          for k, sfx in (('SUCCESS', 'suc'), ('SHARED', 'sha'),
                         ('DENIED', 'den'), ('THREAD_ASYNCH', 'asy'))}
    if side == 'ours':
        assert m.uc.mem_read(addrs['typ_door_ours'], 1)[0] == 0x21
        assert m.uc.mem_read(addrs['typ_cont_ours'], 1)[0] == 0x11
    else:
        assert rc['SUCCESS'] == 0 and rc['SHARED'] == 4 \
            and rc['DENIED'] == 5 and rc['THREAD_ASYNCH'] == 0
    rets = [rc.get(r, r) if isinstance(r, str) else r for r in inp['dq']]
    rets_writes = [[(2, [tgt])] if r == rc['SUCCESS'] else []
                   for r in rets]

    # GetDeny: scripted status wheel; the target lands in the &ppObj
    # slot (stack index 2) on SUCCESS only.  Flag arg masked: ours'
    # `mov cl,[THREAD_ASYNCH]` leaves the upper ecx bytes garbage (the
    # exe's `xor edx,edx; mov dl,[...]` happens to be clean); &ppObj
    # masked: a caller stack slot whose address differs per frame.
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': rets, 'rets_writes': rets_writes})
    # flag arg masked for symmetry with GetDeny (both movzx-clean here)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny',
                'kind': 'code', 'addr': addrs['rd_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    # operator new: bump_new -- zero-filled heap block at the same
    # address both sides (per-Machine bump starts equal).  The message
    # must live in the HEAP region: vptr_norm's image-value zap only
    # covers this/heap, and final_state replays only this/arg/heap, so
    # a bump-allocated message is what makes the two built vtables
    # comparable at all.  Size arg masked (door: exe 0x16 vs ours 0x18
    # -- kept divergence; container 0x14 both; one stub serves both
    # arms).  Zero-fill is recorded in 4-byte chunks: 0x16/0x18 both
    # give six zero entries, 0x14 five -- identical seq both sides.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'action': 'bump_new'})

    # AddMessage(msg, 0 [, commtype]): receiver masked (CBaldurChitin
    # pool slot drifted 0x4980 -> 0x49D0); the exe's extra commtype arg
    # (real GetCommType of the new'd message) masked -- ours folds the
    # call and pushes two args only, so ours' stub reads one extra
    # (caller-local) slot but pops the real 8.  msg pointer and the
    # literal 0 compared.
    if side == 'orig':
        m.add_stub({'name': 'CMessageHandler::AddMessage',
                    'kind': 'code', 'addr': addrs['amh_' + side],
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'arg_masks': [0, None, None, 0],
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'CMessageHandler::AddMessage',
                    'kind': 'code', 'addr': addrs['amh_' + side],
                    'conv': 'thiscall', 'nargs': 3, 'pop': 8,
                    'arg_masks': [0, None, None, 0],
                    'default': {'ret': 0}})

    # target dispatch through the planted table; receiver raw (tgt).
    # Two scripted returns: the exe calls GetObjectType twice in the
    # container sets (type pick at 0x510A45, container confirm at
    # 0x510AF2); rets are one-shot and exhaust to 0, so a single entry
    # made the second call return 0 and silently skip the arm.
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + OFF_GT, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['typ'], inp['typ']]})
    return m


W = dict(tid=0x4001, mf=0x2, cur=0x0, act=0x11, det=0x22,
         dq=('SUCCESS',), typ=0x21)

SETS = {
    # full door path: flags bit1 toggles on, status message built and
    # sent, ReleaseDeny closes
    'door-full': dict(W),
    # deny wheel spins twice (SHARED then DENIED) into the door path
    'door-retry2': dict(W, cur=0x1, mf=0x0, dq=('SHARED', 'DENIED',
                                                'SUCCESS')),
    # container path: SetFlags copies msg flags over 0x40, full build
    'container-full': dict(W, typ=0x11, cur=0x40, mf=0x1040,
                           act=0x333, det=0x444, dq=('SHARED',
                                                     'SUCCESS')),
    # container with the bit1 state already equal (SetFlags no-op) and
    # a wide flags word
    'container-same': dict(W, typ=0x11, cur=0x8100, mf=0x8100,
                           det=0x7FFF),
    # neither type (sprite byte): deny succeeds, straight to ReleaseDeny
    'neither-type': dict(W, typ=0x31),
    # deny returns neither retry code nor SUCCESS: bail with no release
    'deny-fail': dict(W, dq=(0x42,)),
    # door with all flag bits set; msg flags bit1 clear -> bit1 toggles
    # off, other bits preserved by the mask math
    'door-highflags': dict(W, cur=0xFFFFFFFD),
    # four-wheel container retry
    'container-retry3': dict(W, typ=0x11, cur=0x4, mf=0x6,
                             act=0xFFFF, det=0x8000,
                             dq=('SHARED', 'SHARED', 'DENIED',
                                 'SUCCESS')),
}
