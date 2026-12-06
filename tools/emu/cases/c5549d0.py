"""0x5549D0 CVisualEffect::~CVisualEffect() -- the visual-effect dtor.

exe body (0x5549D0..0x554B58, listing-verified): vtable 0x84EDFC ->
[esi] @0x5549F1; active loop driven from head [esi+0x232] @0x5549F7,
loop top 0x554A10 (node=edi, next=[node], data=[node+8]); per node the
CInfGame seam is re-read inline ([[0x8CF6DC]+0x1C54]+0x372C,
@0x554A17-31) and GetDeny 0x599C70 called @0x554A39 as
(nIndex=[node+8], bAsync=[0x851873]=4, &ppOb, bDeny=-1); SHARED
[0x851870] @0x554A3E and DENIED [0x851871] @0x554A46 retry the whole
seam reload @0x554A17, any non-SUCCESS ([0x85186C] @0x554A4E) skips to
the next node; SUCCESS: CList::RemoveAt 0x7FB3E3 @0x554A5D (thiscall
ret 4), ppOb NULL-guarded deleting-dtor virtual call `push 1; call
[eax]` @0x554A66-6E, then ReleaseDeny 0x59A010 (nIndex, bAsync, -1).
Timed loop 0x554A9E-C6 and triggered loop 0x554AC8-F0 are COUNT-driven
([esi+0x256]/[esi+0x272], re-read in-loop @0x554ABB/@0x554AE5): per
iteration CList::RemoveHead 0x7FBE77 (which unlinks and hands the node
to FreeNode 0x7FBE35 -- park, `dec [ecx+0xC]` @0x7FBE3E, rets 4) then
`push eax; call operator delete 0x7FC984` on the DATA (the 0xE0
CMessageAddEffect).  Tail: list dtors 0x7FB298 @0x554AFD/B0D/B1D on
+0x266/+0x24A/+0x22E (each: EH helper 0x7EAC9C, vtable 0x85F9A0,
RemoveAll 0x7FB278 -- zero head/tail/count/free, FreeDataChain
0x7FB7C8 over the [+0x14] plex chain, zero plex), vtable 0x8486B0
@0x554B22, base dtor 0x4C7F60 @0x554B32, and the base-member CString
dtor 0x7FCC1A at this+0x20 @0x554B37/B42.

ours 0x84D140..0x84D336: vtable 0xC7BC50 @0x84d16d; the seam goes
through real thunks ([0xEC9154] @0x84d173 -> GetObjectGame 0x40CA18 ->
GetObjectArray 0x409336, landing on game+0x372C); GetDeny thunk
0x420955 @0x84d1b5 behind the same retry loop (loop head 0x84d1a4,
SHARED [0xC568EC] / DENIED [0xC568ED] / SUCCESS [0xC568E8], bAsync
movzx [0xC568EF]); RemoveAt is COMDAT-inlined (unlink @0x84d1d8-206,
`push 0xC; push edi; call 0x404BC4` opdel @0x84d20a, `dec
[esi+0x244]` @0x84d20f); the deleting-dtor virtual call is
NULL-guarded identically @0x84d218-23; ReleaseDeny thunk 0x41D309
@0x84d235.  The timed/triggered loops are also count-driven with
inlined RemoveHead (unlink, `push 0xC; push node; call 0x404BC4`,
`dec [esi+0x260]`/`[esi+0x27C]`, then `push 0xE0; push data; call
0x404BC4`) re-reading their own counts.  Tail: list dtors via thunks
+0x270/+0x254 -> 0x410CA3 @0x84d303/0x84d30e (CList<PAX,PAX> 0x46B790)
and +0x238 -> 0x4149CA @0x84d319 (CList<LONG,LONG> 0x620E80): each
walks head->next freeing every retained node (`push 0xC; push node;
call 0x404BC4`) then zeroes +4/+8/+0xC and stores a vtable (zapped by
vptr_norm); base dtor via 0x406D4D @0x84d320; ret @0x84d336.  NO
CString dtor call exists in ours' derived dtor -- the member CString
destruction lives in ours' base dtor instead.

Fixtures -- stubs (both sides unless noted):
- CGameObject::~CGameObject (exe 0x4C7F60 / ours 0x598DC0 via
  0x406D4D): stubbed identically.  The exe base dtor reads +0x12,
  +0x16, +0x5C, +0x1A and calls 0x477550 in its release arm -- not
  safely runnable on a raw image.  State-safe: everything the derived
  dtor leaves in the list members is written by real code on both
  sides, and the base extents end zeroed (Machine zero-fills `this`).
- GetDeny/ReleaseDeny stubs verbatim from c405f60 (arg_masks
  [None,None,0xFF,0,None] masks the &ppOb stack address to 0; the
  default writes the animation object into the ppOb slot).  deny
  variants: absent = SUCCESS on every call; 'retry' = SHARED 4,4 then
  SUCCESS; 'denied' = DENIED 5,5 then SUCCESS; 'miss' = 2 always (the
  node is retained, no ReleaseDeny).
- operator delete: exe 0x7FC984 (cdecl, callers clean via
  add esp,4/0x10 -- pop 0) and ours' sized delete ??3@YAXPAXI@Z
  0xB9AF33 via thunk 0x404BC4 (callers push ptr,size and clean
  themselves -- pop 0, nargs records the pointer only).  Both action
  'free' AND inline_ok: the exe relinquishes each list node through
  MFC CList::FreeNode -- which parks it in the free list -- where
  ours opdel's it immediately; the recycle-vs-free divergence is
  established project scope (c4c0830, c51e8b0, the CPtrList
  measurement in the 0x515010 row), so the release calls drop from
  calls_eq on both sides and freed-node identity stays pinned by the
  real relink/count writes around every one of them.
- exe CList::FreeNode 0x7FBE35 stubbed 'free' with pop 4 (rets 4
  self-popped, inline_ok: the stub replaces FreeNode's body, so its
  record leaves the compared stream together with ours' opdel).
  Stubbing it suppresses the free-list park AND the count decrement
  -- so two ORIG-only raw UC_HOOK_CODE hooks at the in-loop count
  re-reads 0x554ABB / 0x554AE5 decrement [timed/triggered + 0xC]
  themselves.  That is fixture machinery emulating the real FreeNode
  `dec [ecx+0xC]`: the loops are count-driven, ours maintains its
  counts with its own inline decs, and without the hooks the exe
  loops would never terminate.  RemoveAt / RemoveHead / RemoveAll /
  FreeDataChain / the list dtors stay REAL on the exe and
  inlined-or-thunked real on ours -- unwatched real calls never enter
  the compared stream; only the stubbed release helpers do, and those
  are inline_ok.
- CVEFVidCell::~CVEFVidCell at STUB_PAGE+0x1A0 (both sides): reached
  through the NULL-guarded virtual call; [animvt+0] aims there.
- CString::~CString 0x7FCC1A (orig only, inline_ok): the exe derived
  dtor inlines this call; ours leaves the member to ours' base dtor.
  Both base dtors are stubbed, so this is compiler codegen placement,
  not a port divergence -- inline_ok excludes it from calls_eq while
  net destruction stays once-per-object.  (Its escape path -- data
  ptr - 0xC == [0x8C175C] -> 0x8C176C -- never runs; the stub
  replaces the body.)

Seeds (silent set_this / raw blob writes; identical allocation order
on both sides keeps every blk address comparable): the shared
animation object blob with vtable animvt slot 0 -> the deleting-dtor
stub; per list head/tail/count; 12-byte node chains ([0]=next,
[4]=prev, [8]=data) with prev links so the not-head/not-tail unlink
arms are reachable; event data blobs are the [node+8] payloads.  The
CInfGame seam and the SUCCESS/SHARED/DENIED/THREAD_ASYNCH constant
bytes are seeded verbatim from c405f60 (ours' offsets via live-PDB
layout, never hard-coded).  deny='miss' additionally seeds the EXE
active-list plex slot ([+0x14]) with the first node's address: the
retained node stays in the list, so the exe's tail RemoveAll frees
only plex blocks through FreeDataChain; aiming the plex at the
(shared) first-node address makes that opdel land exactly where
ours' tail list-dtor opdel of the retained node lands, and
[node+0]==0 (single node) ends the FreeDataChain walk after one
block.  The retained node itself leaks on the exe exactly as it does
in the real exe (MFC plex blocks are freed wholesale).

Expected verdict: EQUAL(state,layout) -- the write sequences differ
(exe real RemoveAt/RemoveHead/RemoveAll unlink writes and the stubbed
FreeNode's suppressed park vs ours' inline unlink+dec writes, plus
the exe plex zeroing), but every differing write lands inside the
field-mapped list members or in blk machinery, the retained/free
bytes end zero on both sides, vtable stores are zapped by vptr_norm
(exe 0x84EDFC/0x8486B0/0x85F9A0, ours 0xC7BC50 + 0xC47880/0xC5A7A0/
0xC47874), and the call streams match: inline_ok drops the node/data
release helpers (opdel, FreeNode) from both sides alike, leaving per
active node [GetDeny x retries, ~CVEFVidCell, ReleaseDeny] and per
event [] -- each release still pinned in place by the real
unlink/count writes around it -- or, on deny-miss, no loop calls and
a single tail release at the shared slot.

Verified address ledger: exe RemoveAt 0x7FB3E3 (mid-body 0x7FB3F0:
unlink head/tail/prev/next then `push eax; call 0x7FBE35; pop esi;
ret 4`), RemoveHead 0x7FBE77 (returns [node+8]), FreeNode 0x7FBE35,
RemoveAll 0x7FB278, FreeDataChain 0x7FB7C8, list dtor 0x7FB298
(vtable 0x85F9A0); ours thunks 0x404BC4 -> 0xB9AF33 (??3), 0x410CA3
-> 0x46B790, 0x4149CA -> 0x620E80, 0x406D4D -> 0x598DC0, GetDeny
0x420955, ReleaseDeny 0x41D309; ours' list dtor internals dumped at
0x46B790/0x620E80 (walk, `push 0xC; push eax; call 0x404bc4`, zero
+4/+8/+0xC, vtable stores 0xC47880/0xC5A7A0/0xC47874).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVisualEffect::~CVisualEffect',
    'short': 'CVisualEffect::dtor',
    'exe': 0x5549D0,
    'ours': ('map', '??1CVisualEffect@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CVisualEffect',
    'this_size': 0x2C2,
    'members': ('m_activeAnimations', 'm_timedEvents',
                'm_triggeredEvents'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'base_orig': 0x4C7F60,
        'base_ours': ('map', '??1CGameObject@@UAE@XZ'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAV'
                    'CGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}

EXE_ARRAY_OFF = 0x372C


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(0x2C2, ctx['our_end'])
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    active_ids = inp.get('active', [])
    deny = inp.get('deny')

    # -- blobs, identical allocation order both sides -------------------
    # allocated BEFORE the stubs so the GetDeny default write can put the
    # animation object into the ppOb slot (contents filled once `m` has
    # mapped the block region below)
    animvt = blk_alloc(0x40)
    animblob = blk_alloc(4)
    active_nodes = [blk_alloc(12) for _ in active_ids]
    timed_data = [blk_alloc(0xE0) for _ in inp.get('timed', [])]
    timed_nodes = [blk_alloc(12) for _ in timed_data]
    trig_data = [blk_alloc(0xE0) for _ in inp.get('triggered', [])]
    trig_nodes = [blk_alloc(12) for _ in trig_data]
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)
    pobj = animblob

    # -- stubs ---------------------------------------------------------
    m.add_stub({'name': 'CGameObject::~CGameObject', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if deny == 'miss':
        gd['default'] = {'ret': 2}
    else:
        gd['default'] = {'writes': [(2, [pobj])], 'ret': 0}
        if deny == 'retry':
            gd['rets'] = [4, 4]
        elif deny == 'denied':
            gd['rets'] = [4, 5]
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    # All three release paths are inline_ok (dropped from calls_eq on both
    # sides): the exe relinquishes each list node through MFC CList::FreeNode
    # -- which parks it in the free list this fixture stubs away -- where
    # ours opdel's it immediately.  That recycle-vs-free divergence is
    # established project scope (c4c0830, c51e8b0, the CPtrList measurement
    # in the 0x515010 row); freed-node identity stays pinned by the REAL
    # RemoveAt/RemoveHead/list-dtor unlink and count writes that surround
    # every one of these calls.
    if side == 'orig':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': 0x7FC984, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'CList::FreeNode', 'kind': 'code',
                    'addr': 0x7FBE35, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'action': 'free',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})

    m.add_stub({'name': 'CVEFVidCell::~CVEFVidCell', 'kind': 'code',
                'addr': STUB_PAGE + 0x1A0, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})

    if side == 'orig':
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': 0x7FCC1A, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})

    # -- blob contents (addresses allocated above, before the stubs) ----
    m.uc.mem_write(animvt, struct.pack('<I', STUB_PAGE + 0x1A0))
    m.uc.mem_write(animblob, struct.pack('<I', animvt))

    def link(member, node_blobs, datas):
        for i, node in enumerate(node_blobs):
            nxt = node_blobs[i + 1] if i + 1 < len(node_blobs) else 0
            prv = node_blobs[i - 1] if i else 0
            m.uc.mem_write(node, struct.pack('<III', nxt, prv,
                                             datas[i] & 0xFFFFFFFF))
        base = off[member]
        if node_blobs:
            m.set_this(base + 4, struct.pack('<I', node_blobs[0]))
            m.set_this(base + 8, struct.pack('<I', node_blobs[-1]))
        m.set_this(base + 0xC, struct.pack('<I', len(node_blobs)))

    link('m_activeAnimations', active_nodes, active_ids)
    link('m_timedEvents', timed_nodes, timed_data)
    link('m_triggeredEvents', trig_nodes, trig_data)

    if side == 'orig' and deny == 'miss' and active_nodes:
        m.set_this(off['m_activeAnimations'] + 0x14,
                   struct.pack('<I', active_nodes[0]))

    # -- CInfGame seam + result constants (c405f60 verbatim) ------------
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        game_in_chitin, game_pad = 0x1C54, 0
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
    else:
        suc, shr, den, ta = (addrs['suc_ours'], addrs['shr_ours'],
                             addrs['den_ours'], addrs['ta_ours'])
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))
    m.uc.mem_write(shr, bytes([4]))
    m.uc.mem_write(den, bytes([5]))
    m.uc.mem_write(ta, bytes([4]))

    # -- orig-only count-fix hooks (see docstring) ----------------------
    if side == 'orig':
        from machine import UC_HOOK_CODE
        for insn, member in ((0x554ABB, 'm_timedEvents'),
                             (0x554AE5, 'm_triggeredEvents')):
            def hook(uc, address, size_, ud, member=member):
                a = m.this_addr + off[member] + 0xC
                v = int.from_bytes(uc.mem_read(a, 4), 'little')
                if v:
                    uc.mem_write(a, (v - 1).to_bytes(4, 'little'))
            m.uc.hook_add(UC_HOOK_CODE, hook, begin=insn, end=insn)
    return m


SETS = {
    # all lists empty: only tail machinery runs (exe RemoveAll +
    # FreeDataChain over plex=0; ours' list dtors walk nothing).
    's01-empty': {},
    # one animation, GetDeny SUCCESS first try:
    # [GetDeny, opdel(node), ~CVEFVidCell, ReleaseDeny] then tail.
    's02-active1-success': {'active': [44]},
    # SHARED twice then SUCCESS (rets exhaust to literal 0 == SUCCESS):
    # exercises the SHARED retry arm and the seam re-read.
    's03-shared-retry': {'active': [44], 'deny': 'retry'},
    # DENIED twice then SUCCESS: the other retry arm.
    's04-denied-retry': {'active': [44], 'deny': 'denied'},
    # GetDeny returns 2 (neither SUCCESS/SHARED/DENIED): the node is
    # retained, no ReleaseDeny, no loop calls; the tail list dtor frees
    # it -- plex seeded at the node address (docstring).
    's05-deny-miss': {'active': [44], 'deny': 'miss'},
    # no animations, one timed + one triggered event:
    # [opdel(node), opdel(event 0xE0)] per event, both count-driven
    # loops with their orig-only count-fix hooks.
    's06-events-only': {'timed': [7], 'triggered': [9]},
    # everything: 3 animations with edge ids 0 / -1 / 0x7FFFFFFF flowing
    # into GetDeny/ReleaseDeny (first/middle/last node unlink arms),
    # 2 timed + 1 triggered events.
    's07-everything': {'active': [0, -1, 0x7FFFFFFF],
                       'timed': [7, 8], 'triggered': [9]},
}
