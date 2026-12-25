"""0x42D7A0 CBaldurMessage::PurgeDroppedPlayers() -- flush every queued
dropped-player id into CGameRemoteObjectArray::RemovePlayer under the
message-window critical section, gated on m_bRemovedPlayerID (exe
0x42D7A0, 0-arg thiscall, bare ret @0x42d857; ours
src/CMessage.cpp:2562).

Shape, verified instruction-by-instruction (listing /tmp/t227/batch1.txt):
SEH scope entry 0x42d7a0-0x42d7ae (dead weight -- machine.py maps FS at
the TIB).  CSingleLock ctor over &field_9A: push 0 bInitialLock=FALSE
(0x42d7bb), lea eax,[edi+0x9a] (0x42d7bd), thunk 0x7e6cbb @0x42d7c8 --
no Lock vcall from the ctor.  FLAG GATE: cmp byte ptr [edi+0xd2],1
@0x42d7cd / jne 0x42d832 @0x42d7dc -- m_bRemovedPlayerID == TRUE
 BOOLEAN-width compare; flag 0 and flag 2 both take the skip arm (ours
`if (m_bRemovedPlayerID == TRUE)`).  Taken arm: Lock(-1) via thunk
0x7e6ce2 @0x42d7e6; scan loop 0x42d7eb-0x42d81e with NO found-flag --
every slot is visited: ebp down-counts 6, slot = [edi+0xba+4i]
(lea esi,[edi+0xba] @0x42d7eb), zero slots skipped (test eax,eax /
je @0x42d7f8/0x42d7fa), nonzero slots call
CGameRemoteObjectArray::RemovePlayer 0x59BB90 (src/
CGameRemoteObjectArray.cpp:533, BOOL RemovePlayer(DWORD)) and then zero
the slot (mov dword ptr [esi],0 @0x42d814).  Receiver computed INLINE on
the exe: mov ecx,[0x8cf6dc] @0x42d7fc (g_pBaldurChitin), mov
ecx,[ecx+0x1c54] @0x42d802 (m_pObjectGame), add ecx,0x375a @0x42d809
(&CInfGame::m_cRemoteObjectArray -- the embedded array, accessor
inlined; ours src/CInfGame.h:407 `return &m_cRemoteObjectArray;`).
Flag clear mov byte [edi+0xd2],0 @0x42d824 lands BEFORE the explicit
Unlock @0x42d82b; Unlock thunk 0x7e6cf7 then runs twice (explicit
@0x42d82b + inlined dtor @0x42d83e) on the taken arm but ONCE (dtor
only) on the skip arm -- the wrapper zeroes m_bOwned, so each arm is
exactly ONE Unlock vcall.  Tail mov eax,1 @0x42d847 / ret @0x42d857:
returns TRUE unconditionally.

CSingleLock mechanics per the committed c405e00 pattern (as in sibling
c42d6e0): the exe wrappers 0x7e6cbb/0x7e6ce2/0x7e6cf7 and ours' compat
CSingleLock run native unwatched; the fake CCriticalSection vtable is
planted at &field_9A per image (exe slots +0x0c Lock / +0x14 Unlock,
ours +0x04/+0x08) pointing at shared STUB_PAGE vstubs LOCKV/UNLOCKV.
Recorded call streams: taken sets [Lock(-1), Unlock()], skip sets
[Unlock()].

Stub plan:
  CGameRemoteObjectArray::RemovePlayer (exe 0x59BB90 / ours map
    ?RemovePlayer@CGameRemoteObjectArray@@QAEHI@Z): RECORDED both
    sides, 1 dword arg -- THE observable (which ids, in which slot
    order).  Body out of scope both sides by symmetry (it walks
    m_pArray and sends deny/release traffic over g_pBaldurChitin).
    arg_masks [0, None]: receiver masked -- the exe folds
    game+0x375A inline while ours reaches it through stubbed
    accessors, and the game pointer is a per-image token (c42cff0
    precedent for masking the same fold); the id compares.
  ours-only mechanical stubs, inline_ok: CBaldurChitin::GetObjectGame
    (ret the planted game blob) and CInfGame::GetRemoteObjectArray
    (ret a dedicated roa blob) -- ours calls the real one-liners
    through the ILT while the exe runs both INLINE (0x42d7fc/0x42d802/
    0x42d809); mechanism divergence, not a port diff.
  CCriticalSection::Lock / ::Unlock shared vstubs (c405e00): Lock
    thiscall 1 arg arg_masks [0,None], Unlock thiscall 0 args
    arg_masks [0], both ret 1.

Layout: field_9A at this+0x9A, m_pRemovedPlayerID[6] at this+0xBA,
m_bRemovedPlayerID at this+0xD2 (src/CMessage.h:535-537, header
static_asserts); ours offsets read live via layout.our_offsets and
asserted equal to the exe literals, so the slot/flag writes land on
identical (region, offset) pairs.

Sets: the SKIP arm is measured two ways (flag 0 and flag 2 -- the gate
is a BOOLEAN == 1 compare, not a boolean-truthiness test) with NO Lock
vcall, NO slot write and NO flag write; taken arms cover empty (loop
still runs, flag 1->0), one id, two ids in slot order (0 then 5 --
order-compared), duplicate ids back-to-back, and a full table (6
RemovePlayer calls, every slot zeroed).  All return TRUE.

Expected verdict EQUAL per set: the only mapped writes are slot dwords
and the flag byte inside the identically-laid-out this blob, the call
streams are the two/one-element vcall lists above, and the u32 return
(mov eax,1) is 1 everywhere.

Precedents: c42d6e0 (CBaldurMessage CSingleLock sibling, this-blob
layout), c405e00 (fake CCriticalSection vtable -> STUB_PAGE vstubs),
c42cff0 (receiver-masked recorded callee + ours-only inline_ok
accessors).
"""

import struct
from pathlib import Path

EXE_CRIT = 0x9A            # CBaldurMessage::field_9A (CCriticalSection)
EXE_SLOTS = 0xBA           # m_pRemovedPlayerID[6]
EXE_FLAG = 0xD2            # m_bRemovedPlayerID
EXE_G_BALDUR = 0x8CF6DC    # g_pBaldurChitin
EXE_CH_GAME = 0x1C54       # CBaldurChitin::m_pObjectGame
EXE_REMOVE = 0x59BB90      # CGameRemoteObjectArray::RemovePlayer(I)

CASE = {
    'name': 'CBaldurMessage::PurgeDroppedPlayers',
    'short': 'flush queued dropped-player ids to RemovePlayer under '
             'field_9A, gated on m_bRemovedPlayerID',
    'exe': 0x42D7A0,
    'ours': ('map', '?PurgeDroppedPlayers@CBaldurMessage@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xE0,           # covers the flag byte at 0xD2
    'members': (),
    'field_mapped': False,
    'returns': 'u32',            # mov eax,1: full-dword TRUE
    'extra': {
        'rplayer_orig': EXE_REMOVE,
        'rplayer_ours': ('map', '?RemovePlayer@CGameRemoteObjectArray'
                                '@@QAEHI@Z'),
        'chitinb_orig': EXE_G_BALDUR,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # ours-only mechanical accessors (exe runs both inline)
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin'
                               '@@QAEPAVCInfGame@@XZ'),
        'groa_ours': ('map', '?GetRemoteObjectArray@CInfGame'
                             '@@QAEPAVCGameRemoteObjectArray@@XZ'),
    },
}

W = dict(flag=1, slots=[0, 0, 0, 0, 0, 0])
SETS = {
    'flag0-skip':  dict(W, flag=0),                      # [Unlock] only
    'flag2-skip':  dict(W, flag=2),                      # BOOLEAN == 1 gate
    'flag1-empty': dict(W),                              # loop, flag 1->0
    'flag1-one':   dict(W, slots=[0, 0, 0x51A0, 0, 0, 0]),
    'flag1-two':   dict(W, slots=[0xF, 0, 0, 0, 0, 0x10]),  # order 0,5
    'flag1-dup':   dict(W, slots=[0x51A0, 0x51A0, 0, 0, 0, 0]),
    'flag1-full':  dict(W, slots=[0x51A1 + i for i in range(6)]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    LOCKV = STUB_PAGE + 0x160
    UNLOCKV = STUB_PAGE + 0x180

    crit_off, slots_off, flag_off = EXE_CRIT, EXE_SLOTS, EXE_FLAG
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cm = layout.our_offsets(pdb, 'CBaldurMessage')
        crit_off = cm['field_9A'][0]
        slots_off = cm['m_pRemovedPlayerID'][0]
        flag_off = cm['m_bRemovedPlayerID'][0]
        assert crit_off == EXE_CRIT, 'field_9A'
        assert slots_off == EXE_SLOTS, 'm_pRemovedPlayerID'
        assert flag_off == EXE_FLAG, 'm_bRemovedPlayerID'

    this = blk_alloc(CASE['this_size'])
    critvt = blk_alloc(0x20)
    chitin = blk_alloc(0x2000)   # spans the game pointer at 0x1C54
    game = blk_alloc(0x2000)     # receiver fold is stub-masked
    roa = blk_alloc(0x10)        # ours' GetRemoteObjectArray ret
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # slot table + flag byte (offsets asserted equal)
    for i, v in enumerate(inp['slots']):
        m.uc.mem_write(this + slots_off + 4 * i, pack('<I', v))
    m.uc.mem_write(this + flag_off, bytes([inp['flag']]))

    # fake CCriticalSection vtable (c405e00 pattern), per-image slots
    m.uc.mem_write(this + crit_off, pack('<I', critvt))
    if side == 'orig':
        m.uc.mem_write(critvt + 0x0C, pack('<I', LOCKV))
        m.uc.mem_write(critvt + 0x14, pack('<I', UNLOCKV))
    else:
        m.uc.mem_write(critvt + 0x04, pack('<I', LOCKV))
        m.uc.mem_write(critvt + 0x08, pack('<I', UNLOCKV))

    # exe reads g_pBaldurChitin -> m_pObjectGame inline (0x42d7fc/802)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_CH_GAME, pack('<I', game))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, default={'ret': game}, inline_ok=True)
        stub('CInfGame::GetRemoteObjectArray', addrs['groa_ours'],
             'thiscall', 0, 0, default={'ret': roa}, inline_ok=True)

    # THE observable, recorded both sides: the ids, in slot order.
    # Receiver masked (exe folds game+0x375A inline, ours arrives via
    # the stubbed accessors -- per-image token, c42cff0 precedent).
    stub('CGameRemoteObjectArray::RemovePlayer', addrs['rplayer_' + side],
         'thiscall', 1, 4, arg_masks=[0, None], default={'ret': 0})

    m.add_stub({'name': 'CCriticalSection::Lock', 'kind': 'code',
                'addr': LOCKV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'CCriticalSection::Unlock', 'kind': 'code',
                'addr': UNLOCKV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 1}})
    return m
