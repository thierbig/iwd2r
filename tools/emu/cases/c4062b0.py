"""Differential case for CAIGroup::Sort.

exe 0x4062B0 (annotate: /tmp/w-p3-emu-w123/4062B0.asm) vs ours
CAIGroup::Sort (src/CAIGroup.cpp).

The function re-sorts the group's member list by deny state.  Phase 1
walks the group's member list (head at exe this+0xa, count this+0x12;
nodes {+0 next, +4 prev, +8 id}) and CAIGroup::Add's every id into a
STACK-CONSTRUCTED temp CAIGroup (exe T=[esp+0x14], ctor 0x40a110 +
inline word -1 at T+0 / dword 0 at T+2; ours lea -0x34(%ebp) +
ctor).  Then CPtrList::RemoveAll clears the GROUP's list (exe call
0x7fb278 on this+6; ours inlined: ??3 delete-walk skipped when empty,
three unconditional zero stores at this+0xa/0xe/0x12,
0x4a76c6-0x4a76d4).  Phase 2 then walks the temp list and for every
member id runs the GetDeny retry loop:

    ours 0x4a7707  call GetDeny(id, THREAD_ASYNCH, &out, -1)
    ours 0x4a770c  cmp al,[SHARED]   je retry (back to 0x4a76e5)
    ours 0x4a7714  cmp al,[DENIED]   je retry
    ours 0x4a771c  cmp al,[SUCCESS]  jne 0x4a7759  (MISS: member DROPPED
                   -- not added back, not released)
    ours 0x4a7727  call CPtrList::AddTail(group list, id)
    ours 0x4a772f  mov [pobj+0x5586],eax      ; m_groupPosition = node
    ours 0x4a7754  call ReleaseDeny(id, THREAD_ASYNCH, -1)

The exe duplicates every arm at 0x406354/0x406367/0x40636f/0x406374/
0x40637d/0x4063a1 (the m_groupPosition store is
`mov ecx,[esp+0xc]; mov [ecx+0x5586],eax`).

HISTORY: the previous committed case built phase 1 with a world-style
Add stub that only returned a value, so the temp list stayed EMPTY and
the entire phase 2 (RemoveAll zero stores, every GetDeny/retry, every
AddTail, every m_groupPosition store, every ReleaseDeny, the SUCCESS/
SHARED/DENIED gate) was DEAD in all three sets -- EQUAL meant nothing
past phase 1.  This rewrite drives the real list mechanics.

Stubs (c408660 contract, identical call shapes on both images):
  CAIGroup::Add 0x406170 / ours map symbol -- thiscall (temp, id),
    nargs 1, pop 4; callable: appends to the temp's list
    (base raw[0]+list_off, head/tail/count at +4/+8/+0xC) with the
    node on the scratch heap (_bump 12: {+0 next, +4 prev, +8 id}),
    link writes recorded; record = [id].  The temp-list writes land on
    the STACK lane (filtered from comparison on both sides alike);
    what IS compared are the Add call stream and, from phase 2, the
    rebuild writes on the group list.
  CPtrList::AddTail 0x7fbe4e / ours map symbol -- thiscall
    (group list at this+6, id), nargs 1, pop 4; same callable but the
    receiver IS the list subobject; record = ['this+0x6', id, node].
    Its return value is the node address both sides (identical bump
    sequences), which the caller stores to m_groupPosition -- the
    preseed-heap store compares at identical absolute addresses.
  CPtrList::RemoveAll 0x7fb278, ORIG ONLY -- ours' RemoveAll is
    inlined (no call to stub).  Callable: three zero dwords at
    raw[0]+4/8/0xC, recorded (this-lane, matching ours' inline
    unconditional stores); no record (ours' inline makes none).
  ~CList exe 0x7fb298 / ours map symbol -- no-op callables, rec None.
    The exe's real dtor would call RemoveAll and add a call record our
    inlined dtor shape has no twin for; the dtors have no compared
    effect, so both are silenced.
  operator delete(void*, size_t) ours map symbol, cdecl nargs 2 pop 8
    -- ours' inline RemoveAll delete-walk must not free the planted
    blk-lane nodes through the real CRT heap; no-op, rec None.  (The
    exe never walks the planted list -- its RemoveAll is stubbed.)
  CGameObjectArray::GetDeny 0x599c70 / ours map symbol: thiscall
    (array, id, mode, &pobj, -1), nargs 4, pop 16, arg_masks
    [None,None,0xff,0,None] (mode byte masked; the &pobj stack local
    masked to 0); default {'writes': [(2, [pobj])], 'ret': 0} --
    default writes run on EVERY call, rets only override the return:
    'retry' -> rets [4,4] (two SHARED retries, exhausted ret 0 =
    SUCCESS), 'denied' -> [4,5], 'miss' -> default {'ret': 2} with no
    write, 'miss-success' -> [2,0], 'retry-miss-success' -> [4,2,0]
    (SHARED retry then MISS on member 1, SUCCESS on member 2).
  CGameObjectArray::ReleaseDeny 0x59a010 / ours map symbol: thiscall
    (id, mode, -1), nargs 3, pop 12, arg_masks [None,None,0xff,None],
    default {'ret': 0}.  Its CALL/NO-CALL is part of the diff: the
    miss arm must not release.

Runs NATIVE unwatched on both sides: the phase-1/phase-2 list walks
(inlined node chasing), ours' GetObjectGame/GetObjectArray leaves,
the CAIGroup/CPtrList ctors (field inits only), and the CGameSprite
m_groupPosition store (plain store, no vcall).

Layout reconciliation (c408660 precedent): the exe side stays frozen
listing literals (list head this+0xa, list base this+6, sprite
+0x5586, array chitin+0x1c54+0x372c, constants 0x85186c/70/71/73);
ours resolves every seam live from the build PDB and named map
symbols (m_memberList, CGameSprite m_groupPosition,
CBaldurChitin::m_pObjectGame, CInfGame::m_cObjectArray,
?SUCCESS/?SHARED/?DENIED/?THREAD_ASYNCH@CGameObjectArray).  ours'
object pointer is padded (pobj = sprite + exe_off - our_off) so every
compared store lands at the identical absolute heap address; here
ours' own offsets already match the exe's (header-annotated), so the
pad is 0 but still computed live.

Undriven arms, by design: the deny-forever retry loop (infinite
SHARED/DENIED -- would not terminate an emu run), the CInfGame
NULL-deref when no game is loaded, and the GetDeny/ReleaseDeny
internals (stubbed above).

Precedents: c408660 (the CAIGroup+GetDeny shape this case clones),
c406170 (the Add row itself, read side by side for this rewrite).

Expected verdict: EQUAL per set -- 'returns' is 'void' so EAX is not
compared; the compared evidence per set is the Add call stream
(phase-1 order), the RemoveAll zero stores on the group list, the
GetDeny records with their per-call rets, the AddTail records
(rebuild order, dropped members absent), the m_groupPosition stores
at identical heap addresses, and the ReleaseDeny records.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CAIGroup::Sort',
    'short': 'CAIGroup::Sort',
    'exe': 0x4062B0,
    'ours': 'CAIGroup::Sort',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'at_orig': 0x406170,
        'at_ours': ('map', '?Add@CAIGroup@@QAEPAU__POSITION@@H@Z'),
        'atl_orig': 0x7FBE4E,
        'atl_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'ra_orig': 0x7FB278,
        'dtor_orig': 0x7FB298,
        'dtor_ours': ('map', '??1?$CList@PAXPAX@@UAE@XZ'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}

SETS = {
    'empty': {'ids': [], 'deny': 'success'},
    'single-success': {'ids': [5], 'deny': 'success'},
    'multi': {'ids': [5, 9, 13, 1], 'deny': 'success'},
    'retry': {'ids': [7], 'deny': 'retry'},
    'denied': {'ids': [7], 'deny': 'denied'},
    'miss': {'ids': [7], 'deny': 'miss'},
    'mixed': {'ids': [7, 11], 'deny': 'miss-success'},
    'multi-mixed': {'ids': [3, 8], 'deny': 'retry-miss-success'},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    ids = inp['ids']

    this = blk_alloc(CASE['this_size'])
    nodes = [blk_alloc(12) for _ in ids]
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Per-image layout seams: the exe side is frozen (listing); ours
    # resolves live from the build PDB (c408660 precedent).
    EXE_LIST = 6                  # CAIGroup m_memberList (CPtrList)
    EXE_HEAD = 0xA                # m_memberList.m_pNodeHead
    EXE_GROUP_POS = 0x5586        # CGameSprite m_groupPosition
    EXE_ARRAY_OFF = 0x372C        # CInfGame m_cObjectArray
    EXE_GAME_IN_CHITIN = 0x1C54   # CBaldurChitin m_pObjectGame

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        list_off = (layout.our_offsets(pdb, 'CAIGroup')
                    ['m_memberList'][0])
        head = list_off + 4
        group_pos_off = (layout.our_offsets(pdb, 'CGameSprite')
                         ['m_groupPosition'][0])
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        # Plant the CInfGame pointer so ours' GetObjectArray() leaf
        # lands on the same absolute address the exe computes
        # (game + 0x372C): the stub compares GetDeny's `this`.
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        list_off, head = EXE_LIST, EXE_HEAD
        group_pos_off = EXE_GROUP_POS
        game_in_chitin, game_pad = EXE_GAME_IN_CHITIN, 0

    # Sprite blob on the scratch heap (blk arena is capped at 0x8000).
    # preseed bumps from HEAP_BUMP0 in a fresh Machine each build, so
    # both sides get the identical address; ours' object pointer sits
    # at the pad that puts m_groupPosition at the exe's absolute
    # address (the callee's dword store compares).
    sprite = m.preseed_heap(0x5800, b'\x00' * 0x57FF, 0)
    pobj = sprite + (EXE_GROUP_POS - group_pos_off)

    # The group's member list (this-lane): nodes {+0 next, +4 prev,
    # +8 id}, head ptr at exe +0xa / ours m_memberList+4.
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0,
                                         ids[i] & 0xFFFFFFFF))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))

    # Globals.  ours plants game+pad into the chitin so the accessors
    # (GetObjectGame / GetObjectArray, both native leaves) land on the
    # same array address as the exe's inline
    # lea ecx,[[chitin]+0x1c54]+0x372c.
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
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

    # CPtrList-style append into a list subobject at `base`: node on
    # the scratch heap, link writes recorded (head/tail/count and the
    # previous tail's next pointer).
    def list_append(mach, base, data):
        node = mach._bump(12)
        headp = struct.unpack('<I', mach.uc.mem_read(base + 4, 4))[0]
        tailp = struct.unpack('<I', mach.uc.mem_read(base + 8, 4))[0]
        cnt = struct.unpack('<I', mach.uc.mem_read(base + 0xC, 4))[0]
        mach.uc.mem_write(node, struct.pack('<III', 0, tailp,
                                            data & 0xFFFFFFFF))
        mach._rec_write(node + 8, 4, data & 0xFFFFFFFF)
        if headp:
            mach.uc.mem_write(tailp, struct.pack('<I', node))
            mach._rec_write(tailp, 4, node)
        else:
            mach.uc.mem_write(base + 4, struct.pack('<I', node))
            mach._rec_write(base + 4, 4, node)
        mach.uc.mem_write(base + 8, struct.pack('<I', node))
        mach._rec_write(base + 8, 4, node)
        mach.uc.mem_write(base + 0xC, struct.pack('<I', cnt + 1))
        mach._rec_write(base + 0xC, 4, cnt + 1)
        return node

    def add_action(mach, raw):
        # CAIGroup::Add(temp, id): the receiver is the temp CAIGroup;
        # its list subobject sits list_off into it.
        node = list_append(mach, raw[0] + list_off, raw[1])
        return node, [mach._norm(raw[1])]

    def addtail_action(mach, raw):
        # CPtrList::AddTail(group list, id): the receiver IS the list
        # subobject (this+6 on both images).
        node = list_append(mach, raw[0], raw[1])
        return node, [mach._norm(raw[0]), mach._norm(raw[1]),
                      mach._norm(node)]

    def dtor_action(mach, raw):
        # ~CList has no compared effect; the exe's real dtor would call
        # RemoveAll and add a call record ours' inlined shape has no
        # twin for, so both dtors are silenced (rec None = ignored).
        return 0, None

    m.add_stub({'name': 'CAIGroup::Add', 'kind': 'code',
                'addr': addrs['at_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': add_action})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['atl_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': addtail_action})
    m.add_stub({'name': 'CList::~CList', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': dtor_action})

    if side == 'orig':
        def rm_action(mach, raw):
            # CPtrList::RemoveAll on the group's list (this+6): three
            # zero dwords, recorded -- matching ours' inlined
            # unconditional stores at this+0xa/0xe/0x12 (0x4a76c6).
            for off in (4, 8, 0xC):
                mach.uc.mem_write(raw[0] + off, b'\x00\x00\x00\x00')
                mach._rec_write(raw[0] + off, 4, 0)
            return 0, None

        m.add_stub({'name': 'CPtrList::RemoveAll', 'kind': 'code',
                    'addr': addrs['ra_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': rm_action})
    else:
        # ours' inline RemoveAll delete-walk must not free the planted
        # blk-lane nodes through the real CRT heap.
        m.add_stub({'name': 'operator delete(void*, size_t)',
                    'kind': 'code', 'addr': addrs['del_ours'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 8,
                    'action': dtor_action})

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'miss':
        gd['default'] = {'ret': 2}
    else:
        gd['default'] = {'writes': [(2, [pobj])], 'ret': 0}
        if inp['deny'] == 'retry':
            gd['rets'] = [4, 4]
        elif inp['deny'] == 'denied':
            gd['rets'] = [4, 5]
        elif inp['deny'] == 'miss-success':
            gd['rets'] = [2, 0]
        elif inp['deny'] == 'retry-miss-success':
            gd['rets'] = [4, 2, 0]
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    return m
