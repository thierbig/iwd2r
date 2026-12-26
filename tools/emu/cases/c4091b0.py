"""Differential case for CAIGroup::AddTrigger.

exe 0x4091B0 (annotate: /tmp/task135/x4091b0.txt) vs ours
CAIGroup::AddTrigger (src/CAIGroup.cpp 0x4091B0 comment).

The function walks the member list (head at exe this+0xa; nodes
{+0 next, +4 prev, +8 id}) and for every member id runs the GetShare
retry loop against the game object array, then on SUCCESS builds a
0x62-byte CMessageSetTrigger and hands it to the message handler:

    exe 0x40923f  push 0x62; call 0x7fc95b (operator new)
    exe 0x40925f  mov eax,[edx+0x5c]      ; sprite->m_id = caller = target
    exe 0x409262  mov [ebp], 0x847b40     ; CMessage vtable
    exe 0x409271  ctor 0x420dc0 in place  ; m_trigger(NO_TRIGGER, 0)
    exe 0x409289  mov [ebp], 0x847bb8     ; CMessageSetTrigger vtable
    exe 0x40929x  word/dword/Set 0x40b6e0/op= 0x7fcd07 x2  ; m_trigger = src
    exe 0x4092db  AddMessage 0x4f7500 on [[chitin]+0x4980], FALSE
    exe 0x4092xx  ReleaseShare 0x599e70(id, THREAD_ASYNCH, -1)

A GetShare MISS (stub ret 2, no out-write) skips the whole success arm
-- no message, no AddMessage, no ReleaseShare -- and falls through to
the loop test (exe 0x409239 jne 0x409319); the set 'mixed' pins that
asymmetry per-member.  The caller/target ids come from the shared
sprite's m_id on the exe, from the member id on ours -- equal under
the real invariant m_id == array slot id (GetShare outs the object at
that slot); the fixture plants m_id = member id in every sprite blob
so the compared message ids are the real values.

Stubs:
  CGameObjectArray::GetShare 0x599a50 / ours map symbol: thiscall
    this = array, args (id, mode, &pSprite, -1), pop 16, arg_masks
    [None,None,0xff,0,None] (mode byte masked, &pSprite stack local
    zeroed -- frames differ).  Per-call outcomes via 'rets' +
    'rets_writes' (c42f750 contract): every call outs its member's own
    preseeded sprite (pobjs[mi]) so multi-member sets can carry
    distinct m_ids; 'miss' outs nothing (rets_writes entry []).  rets
    are consumed in call order: 'retry' = [4,4] (two SHARED spins then
    exhausted -> SUCCESS 0), 'denied' = [4,5], 'miss' = [2],
    'miss-success' = [2,0].
  CGameObjectArray::ReleaseShare 0x599e70 / ours: thiscall, 3 stack
    args (id, mode, -1), pop 12, arg_masks [None,None,0xff,None],
    default {'ret': 0}.  Its CALL/NO-CALL is part of the diff: the
    miss arm must not release.
  CMessageHandler::AddMessage(msg, FALSE) 0x4f7500 / ours: thiscall,
    pop 8, arg_masks [0, 0xffffffff, 0xffffffff] -- the handler this
    is masked (known CBaldurChitin layout delta: exe leas +0x4980
    inline, ours' getter leas +0x49A4; LEA only, no deref) but the msg
    pointer and the FALSE bool compare raw.
  operator new 0x7fc95b / ours ??2@YAPAXI@Z: cdecl pop 0, one ret per
    success member (blk message).
  CString support kits (c45ff40 verbatim): exe IAT kit (strlen for ""
    assigns, interlocked pair for the COW share path, two ret-0
    compares); ours malloc/free/memcpy/memset + @__security_check_cookie@4.

Message blocks sit on the scratch HEAP, not the blk arena: region
'heap' writes replay in final_state, so the constructed message is
compared field-by-field on both sides (a trigger-copy bug is a DIFF,
not an absorbed sequence mismatch).  'vptr_norm': True zaps the
per-image vtable stores (0x847b40/0x847bb8 vs ours') and the ctor's
empty-literal pointers (exe 0x8C5CF8 vs ours g_empty+12) so the write
sequences compare; the locked shared literal LANEP (CSTR1+0x10,
nRefs=-1 header at CSTR1, c45ff40 trick) makes every string lane copy
write the SAME pointer value with no allocation on either side, so a
clean run is EQUAL outright, and any remaining order-only drift (the
exe's init-then-copy double-writes vs ours' single writes) still ends
EQUAL(state) with identical replayed message bytes.  The exe-side nil
globals 0x8C1758/0x8C175C are planted with the image's own "" literal
for the in-place CAITrigger ctor 0x420dc0's tail CString inits.

The CAITrigger source argument is a blk arg block planted at the EXE's
listing offsets (+0 type word, +2 specificID dword, locked-literal
lanes at +6/+0x4e/+0x52, 'typed' also plants the 14 cause scalars
+0xa..+0x3e, m_flags +0x42, m_specific2 +0x46, m_specific3 +0x4a) on
BOTH sides; ours reads the blob through its own live PDB offsets (the
0x56 layout is static_assert-pinned, so a drift would surface as a
DIFF in the copied message, which is the point).

Layout reconciliation (setup only, c408660 precedent): exe side frozen
listing literals (list head this+0xa, sprite m_id +0x5c, array
chitin+0x1c54+0x372c, constants 0x85186c/70/71/73); ours resolves the
list head (m_memberList+4), CGameSprite m_id, CBaldurChitin::
m_pObjectGame, CInfGame::m_cObjectArray and the four constants live
from the build PDB / named map symbols.  ours' sprite pointer is
padded (pobj = sprite + 0x5c - our m_id) so the m_id read lands on the
identical absolute heap address on both images.

Undriven arms, by design: the deny-forever loop (infinite SHARED/
DENIED retries -- would not terminate an emu run), the CInfGame
NULL-deref when no game is loaded, and the CGameObjectArray
GetShare/ReleaseShare internals (stubbed above).

Precedents: c408660 (the CAIGroup+share loop shape this case clones),
c45ff40 (the CMessageSetTrigger construction and CString kits),
c42f750 (rets_writes GetShare out-slot).

Expected verdict: EQUAL per set ('returns' is 'void' so EAX is not
compared); order-only ctor drift degrades to EQUAL(state) with equal
replayed message bytes.
"""

import struct
from pathlib import Path

CSTR1 = 0x10050000  # +0x10 shared scratch literal; malloc rets from +0x40

CASE = {
    'name': 'CAIGroup::AddTrigger',
    'short': 'CAIGroup::AddTrigger',
    'exe': 0x4091B0,
    'ours': 'CAIGroup::AddTrigger',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gsh_orig': 0x599A50,      # CGameObjectArray::GetShare
        'gsh_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rsh_orig': 0x599E70,      # CGameObjectArray::ReleaseShare
        'rsh_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'addmsg_orig': 0x4F7500,   # CMessageHandler::AddMessage(msg, BOOL)
        'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'newobj_orig': 0x7FC95B,   # operator new
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
    },
    'returns': 'void',
}

SETS = {
    'empty': {'ids': [], 'typed': False, 'deny': 'success'},
    'single': {'ids': [5], 'typed': False, 'deny': 'success'},
    'typed': {'ids': [3], 'typed': True, 'deny': 'success'},
    'multi': {'ids': [5, 9, 13, 1], 'typed': True, 'deny': 'success'},
    'retry': {'ids': [7], 'typed': False, 'deny': 'retry'},
    'denied': {'ids': [7], 'typed': False, 'deny': 'denied'},
    'miss': {'ids': [7], 'typed': False, 'deny': 'miss'},
    'mixed': {'ids': [7, 11], 'typed': False, 'deny': 'miss-success'},
    'extreme': {'ids': [0xFFFFFFFF], 'typed': True, 'deny': 'success'},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    ids = inp['ids']
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    this = blk_alloc(CASE['this_size'])
    nodes = [blk_alloc(12) for _ in ids]
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)
    trig = blk_alloc(0x56)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('trigger', trig, 0x56, 'ref')])

    # Per-image layout seams: the exe side is frozen (listing); ours
    # resolves live from the build PDB (c408660 precedent).
    EXE_HEAD = 0xA                 # CAIGroup m_memberList.m_pNodeHead
    EXE_MID = 0x5C                 # CGameSprite m_id
    EXE_ARRAY_OFF = 0x372C         # CInfGame m_cObjectArray
    EXE_GAME_IN_CHITIN = 0x1C54    # CBaldurChitin m_pObjectGame

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        mid_off = layout.our_offsets(pdb, 'CGameSprite')['m_id'][0]
        head = (layout.our_offsets(pdb, 'CAIGroup')
                ['m_memberList'][0] + 4)
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        mid_off = EXE_MID
        head = EXE_HEAD
        game_in_chitin, game_pad = EXE_GAME_IN_CHITIN, 0

    # Per-call GetShare outcome plan, simulated member by member: 'ok' =
    # SUCCESS (construct + release, advance to the next member), 'shr'/
    # 'den' = one SHARED/DENIED retry of the SAME member, 'miss' = no
    # out-write and the member is abandoned (GetNext already advanced).
    d = inp['deny']
    if d == 'success':
        behs = [['ok']] * len(ids)
    elif d == 'retry':
        behs = [['shr', 'shr', 'ok']] * len(ids)
    elif d == 'denied':
        behs = [['shr', 'den', 'ok']] * len(ids)
    elif d == 'miss':
        behs = [['miss']]
    else:                              # miss-success
        behs = [['miss']] + [['ok']] * (len(ids) - 1)

    plan = []                          # (ret, out-member-index)
    mi = 0
    for beh in behs:
        for step in beh:
            if step == 'ok':
                plan.append((0, mi))
                mi += 1
            elif step == 'miss':
                plan.append((2, mi))
                mi += 1
            else:
                plan.append((4 if step == 'shr' else 5, mi))
    n_ok = sum(1 for r, _ in plan if r == 0)

    # One sprite blob per member (exe reads [pobj+0x5c] for the ids) and
    # one message block per success (region 'heap': final_state replays
    # the constructed message; see the docstring).
    sprites = [m.preseed_heap(0x200, b'\x00' * 0x1FF, 0) for _ in ids]
    pobjs = [sp + (EXE_MID - mid_off) for sp in sprites]
    msgs = [m.preseed_heap(0x62, b'\x00' * 0x61, 0) for _ in range(n_ok)]

    # -- fixture planting ----------------------------------------------
    # CAIGroup list nodes; head NULL for the empty set.
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0,
                                         ids[i] & 0xFFFFFFFF))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))

    # CAITrigger source blob, planted at the EXE's listing offsets on
    # both sides (ours reads through its own live PDB offsets).
    tb = bytearray(0x56)
    struct.pack_into('<H', tb, 0, 0x1234 if inp['typed'] else 0)
    struct.pack_into('<I', tb, 2, 0x555 if inp['typed'] else 0)
    for lane in (0x6, 0x4E, 0x52):     # cause name, string1, string2
        struct.pack_into('<I', tb, lane, CSTR1 + 0x10)
    if inp['typed']:
        for i, off in enumerate(range(0xA, 0x42, 4)):   # 14 cause scalars
            struct.pack_into('<I', tb, off, i + 1)
        struct.pack_into('<I', tb, 0x42, 0x7F)          # m_flags
        struct.pack_into('<I', tb, 0x46, 0x11111111)    # m_specific2
        struct.pack_into('<I', tb, 0x4A, 0x22222222)    # m_specific3
    m.uc.mem_write(trig, bytes(tb))

    # sprite m_id lanes: identical absolute address on both images (the
    # ours pobj sits at the pad that puts its m_id at the exe's +0x5c).
    for i, sp in enumerate(sprites):
        m.uc.mem_write(sp + EXE_MID,
                       struct.pack('<I', ids[i] & 0xFFFFFFFF))

    # Locked shared literal backing every string lane (c45ff40 trick).
    m.uc.mem_write(CSTR1, struct.pack('<IiiIB', 0, -1, 0, 0, 0))

    # Globals.  ours plants game+pad into the chitin so the GetObjectGame/
    # GetObjectArray accessor leaves land on the same array address as the
    # exe's inline lea chain (the stub compares GetShare's `this`).
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
        m.uc.mem_write(0x8C1758, struct.pack('<I', 0x8C5CF8))
        m.uc.mem_write(0x8C175C, struct.pack('<I', 0x8C5CF8 - 12))
    else:
        suc, shr, den, ta = (addrs['suc_ours'], addrs['shr_ours'],
                             addrs['den_ours'], addrs['ta_ours'])
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))        # SUCCESS
    m.uc.mem_write(shr, bytes([4]))        # retry state 1
    m.uc.mem_write(den, bytes([5]))        # retry state 2
    m.uc.mem_write(ta, bytes([4]))         # THREAD_ASYNCH flag

    # -- stubs ----------------------------------------------------------
    def stub(name, addr, conv, nargs, pop, kind='code', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    stub('AddMessage', a('addmsg'), 'thiscall', 2, 8,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF], default={'ret': 0})
    if msgs:
        stub('??2', a('newobj'), 'cdecl', 1, 0, rets=msgs)

    rets = [r for r, _ in plan]
    wr = [[] if r == 2 else [(2, [pobjs[mi]])] for r, mi in plan]
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': a('gsh'), 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None], 'default': {'ret': 0}}
    if plan:
        gs['rets'] = rets
        gs['rets_writes'] = wr
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': a('rsh'), 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    if side == 'orig':
        # MSVCRT/kernel32 IAT kit for the exe's real CString code
        # (c45ff40): strlen serves the "" literal assign, the interlocked
        # pair stays for the COW share path, the two compares ret 0.
        stub('ii', 0x847138, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             action='interlocked_inc')
        stub('id', 0x847140, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             action='interlocked_dec')
        stub('ls', 0x84713C, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             action='strlen')
        stub('ecs', 0x8472CC, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
        stub('lcs', 0x8472C8, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
    else:
        # ours malloc/free/memcpy/memset import kit for the /GS cookie
        # path and silent compat copies; every string lane empty -> no
        # allocation fires (c44cc70 kit via c45ff40).
        stub('malloc', a('malloc'), 'cdecl', 1, 0, kind='iat',
             rets=[CSTR1 + 0x40 * (i + 1) for i in range(12)],
             inline_ok=True)
        stub('free', a('free'), 'cdecl', 1, 0, kind='iat',
             inline_ok=True, default={'ret': 0})
        stub('mcpyiat', a('mcpyiat'), 'cdecl', 3, 0, kind='iat',
             action='copy', inline_ok=True, default={'ret': 0})
        stub('msetiat', a('msetiat'), 'cdecl', 3, 0, kind='iat',
             action='fill', inline_ok=True, default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m
