"""0x59AEF0 CGameRemoteObjectArray::Add(UINT rpid, LONG roid, LONG loid,
BYTE bSetInGame) -> BOOL, emulated against our port of the same function.

Shape (exe 0x59AEF0..0x59B1A3, scratch listings exe-59AEF0-head.txt /
exe-59AEF0-tail.txt; ours = the committed crosswise walk, src fix
91a666609): grow the bucket pointer array when (roid >> 16) & 0x7fff
>= m_nArraySize (exe grow check loads arg1 at 0x59af09 [esp+0x24] --
ours src/CGameRemoteObjectArray.cpp:76 same operand; array-new,
per-element copy, zero of the new slots, array delete), walk the
duplicate bucket CROSSWISE (bucket by rpid (0x59afb5 [esp+0x20]) but
compare entry->remotePlayerID against roid and entry->remoteObjectID
against rpid, 0x59afd5/0x59afd9), on a hit require localObjectID
equality (assert 0x521 when it differs, silent FALSE when it matches),
otherwise allocate a node (init 0 / -1 / -1 / 0), store {rpid, roid,
loid, pNext}, prepend to the bucket, and -- when bSetInGame -- GetDeny
the object (retry while SHARED/DENIED), store rpid/roid into the
sprite, Initialize the last-update block when GetObjectType is
TYPE_SPRITE, and when InControl() also push a CMessageSpriteUpdate
(sprite, loid, loid) through the message handler; ReleaseDeny and
return TRUE in every non-assert arm that got this far.

Waivers, all listing-verified:
1.  GetDeny seam: the exe pushes the deny byte as a literal `push 0`
    (0x59b09a), ours pushes full ECX after `mov cl,[THREAD_ASYNCH]`
    with garbage upper bits -- arg slot 2 masked 0xff.  &ppObj
    (slot 3) masked 0: it is a caller-stack address that differs
    between the frames (ours [ebp+0x14], exe [esp+0x30]); the stub
    delivers the object pointer via 'writes' INTO that slot, which
    keep() drops as stack traffic.
2.  Sprite field addresses: ours' CGameObject fields sit deeper than
    the exe's (m_remotePlayerID at a live PDB offset vs exe +0x62),
    so the GetDeny stub hands ours a base pointer shifted by
    EXE_SPRITE_RPID - rpid_off (computed live from the PDB, zero on
    the exe side).  Every later field read/write through either
    side's own offsets then lands at identical absolute addresses --
    including the run-time rpid/roid stores into the sprite, which
    are compared for real.
3.  Receiver masks: Initialize (exe sprite+0x7432 vs ours' embedded
    CGameSpriteLastUpdate) and AddMessage (exe chitin+0x4980 vs ours'
    handler offset) get mask 0 -- structurally unmatchable receivers
    the stubs never dereference (c515cc0 class).  The
    CMessageSpriteUpdate ctor's sprite argument is masked 0 for the
    same shifted-pointer reason as waiver 2; its loid/loid args are
    compared for real.  GetObjectType's receiver is the shifted
    sprite pointer, masked 0.
4.  operator new: 'rets' hands out pre-allocated fixture blobs
    (bucket array / node / message) instead of 'bump_new' -- bump_new
    would record the allocation zero-fill and the message sizes
    genuinely differ (exe 0x10C vs ours 0x138, the known
    message-class layout divergence, not an Add defect).  Bucket-array
    and node sizes match for real and are waived by inline_ok
    together with the message size.  The exe routes ALL three news
    through one thunk 0x7fc95b (array 0x59af32, node 0x59afe7,
    message 0x59b13d) while ours splits them across ??_U (array) and
    ??2 (node/message); 'rets' counters are per hook address, so the
    rets lists are computed per set from inp: exe
    [buck2 if grow] + [node] + [msg if message path], ours ??2
    [node] + [msg if message path] with the array thunk separately
    carrying [buck2].
5.  operator delete: the exe calls 1-arg cdecl delete (0x59af9f
    `push eax; call 0x7fc984; add esp,4`), ours calls 2-arg sized
    delete (??3@YAXPAXI@Z, `push 4; push [esi]`) -- recorded arg
    lists differ in length by ABI choice; inline_ok + 'free' on both
    sides.
6.  memset: ours zeroes the new slots through the IAT import ('fill'
    mirror), the exe inlines rep stosd (0x59af9b); the synthetic fill
    records the same zero bytes over the same range.
7.  UtilAssert: args masked to zero -- line/file/expr constants
    differ as bytes (ours' source lines 1313/1320/1356 vs exe push
    literals 0x521/0x528/0x54c are the same numbers in decimal) --
    and the stub RETURNS 0.  In the exe every one of the four assert
    lanes in Add continues with a clean FALSE return (0x59af5c,
    0x59b027, 0x59b04a and 0x59b0d6 each xor eax,eax then jmp the
    0x59b1a3 epilogue), so a returning stub makes the post-assert
    tails compare for real.  Ours routes its four assert-continue
    sites through the AddAssertContinue volatile function pointer
    (src; CProjectile.cpp idiom): CUtil::UtilAssert is
    __declspec(noreturn), and under a direct call MSVC elided the
    FALSE returns and ended the arms in int3 (pre-fix ours errored at
    0x5D564D in the deny-fail set) or fell through into NULL-deref
    stores (array/node new-fail lanes).  The noreturn stub this case
    used before the fix HID both sides' tails -- the deciding sets
    below drive all four lanes now.
8.  Node store order: exe writes +C,+0,+4,+8 after its inline init
    (0x59b051..0x59b060), ours runs the real node ctor then stores
    0,+C,+4,+8 -- same multiset of stores and identical final bytes,
    so EQUAL(state) is the expected verdict on the allocating sets.
9.  Invisibility class (c4282c0): ours' CGameRemoteObjectListEntry
    ctor, the CBaldurChitin::GetObjectGame/GetObjectArray receiver
    chain, CGameObject::InControl and CBaldurChitin::GetMessageHandler
    are real out-of-line calls on ours and inlined in the exe; all are
    read-only over planted memory and produce no stub events.

Undriven arms: the NULL-message skip of AddMessage (message new
returning NULL) and the unbounded GetDeny retry loop (bounded here by
'rets' exhausting to SUCCESS).  The array-alloc-fail (0x509) and
node-alloc-fail (0x528) assert lanes are driven by add-arraynew-null
and add-nodenew-null.

Fixture note: ours-side offsets (array/size/sprite fields, chitin
members) are read live from the PDB via layout; nothing hard-codes an
ours-side offset.  Pre-run plants are never compared; the compared
state is everything the run itself writes.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch exe-59AEF0-head.txt)
EXE_ARRAY_OFF = 0x372C
EXE_CHITIN_GAME = 0x1C54
EXE_NET_PROV = 0x96E
EXE_NET_IDLP = 0x104C
EXE_SPRITE_RPID = 0x62
EXE_SPRITE_ROID = 0x66
VT_BASE = 0x800

CASE = {
    'name': 'CGameRemoteObjectArray::Add',
    'short': 'Add(UINT remotePlayerID, LONG remoteObjectID, '
             'LONG localObjectID, BYTE bSetInGame) -> BOOL',
    'exe': 0x59AEF0,
    'ours': ('map', '?Add@CGameRemoteObjectArray@@QAEHIHHE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ini_orig': 0x723B20,
        'ini_ours': ('map', '?Initialize@CGameSpriteLastUpdate@@QAEXH@Z'),
        'mc_orig': 0x50C260,
        'mc_ours': ('map', '??0CMessageSpriteUpdate@@QAE@PAVCGameSprite@@HH@Z'),
        'am_orig': 0x4F7500,
        'am_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'snew_orig': 0x7FC95B,
        'snew_ours': ('map', '??2@YAPAXI@Z'),
        'anew_ours': ('map', '??_U@YAPAXI@Z'),
        'sdel_orig': 0x7FC984,
        'sdel_ours': ('map', '??_V@YAXPAX@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'ic_orig': 0x84C507,
        'ic_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gchitinb_orig': 0x8CF6DC,
        'gchitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'memset_ours': ('import', 'memset'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x10)
    sarr = blk_alloc(0x90)      # sprite storage; headroom for ours' shift
    vtbl = blk_alloc(0x100)
    buck = blk_alloc(4 * 8)     # pre-existing bucket pointer array
    buck2 = blk_alloc(4 * 8)    # grown array (grow sets)
    e0 = blk_alloc(0x10)
    e1 = blk_alloc(0x10)
    e2 = blk_alloc(0x10)
    node = blk_alloc(0x10)
    msg = blk_alloc(0x140)
    ra = blk_alloc(4)
    rb = blk_alloc(4)
    rl = blk_alloc(4)
    ri = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('rpid', ra, 4, 'val'), ('roid', rb, 4, 'val'),
                 ('loid', rl, 4, 'val'), ('ingame', ri, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cg = layout.our_offsets(pdb, 'CGameRemoteObjectArray')
        arr_off = cg['m_pArray'][0]
        size_off = cg['m_nArraySize'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        go = layout.our_offsets(pdb, 'CGameObject')
        rpid_off = go['m_remotePlayerID'][0]
        roid_off = go['m_remoteObjectID'][0]
        prov = layout.nested_offset(pdb, 'CChitin',
                                    ('cNetwork', 'm_nServiceProvider'))
        idlp = layout.nested_offset(pdb, 'CChitin',
                                    ('cNetwork', 'm_idLocalPlayer'))
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
    else:
        arr_off, size_off = 0, 4
        game_pad = 0
        rpid_off, roid_off = EXE_SPRITE_RPID, EXE_SPRITE_ROID
        prov, idlp = EXE_NET_PROV, EXE_NET_IDLP
        ch_game = EXE_CHITIN_GAME

    # ours' sprite base shifted so its deeper fields land on the exe's
    # absolute field addresses (waiver 2)
    spr = sarr + 0x10 + (EXE_SPRITE_RPID - rpid_off)

    # chitin: both globals alias one blob; game pointer carries the pad
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['gchitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))
    m.uc.mem_write(chitin + prov, pack('<I', inp['prov']))
    m.uc.mem_write(chitin + idlp, pack('<I', inp['idlp']))

    # the array under test
    m.uc.mem_write(this + arr_off, pack('<I', buck))
    m.uc.mem_write(this + size_off, pack('<H', inp['size']))

    # sprite storage + fake vtable for the GetObjectType dispatch
    m.uc.mem_write(spr, pack('<I', vtbl))
    m.uc.mem_write(vtbl + 4, pack('<I', STUB_PAGE + VT_BASE))
    m.uc.mem_write(spr + rpid_off, pack('<I', inp['rpid']))
    m.uc.mem_write(spr + roid_off, pack('<I', inp['roid']))

    # pre-planted duplicate entries (bucket 2 of the old array)
    if inp['plant'] == 'one':
        m.uc.mem_write(buck + 2 * 4, pack('<I', e0))
        m.uc.mem_write(e0, pack('<IIII', 0x00010000, 0x00020000, 5, 0))
    elif inp['plant'] == 'chain':
        m.uc.mem_write(buck + 2 * 4, pack('<I', e1))
        m.uc.mem_write(e1, pack('<IIII', 0x00010000, 0x00020000, 5, e2))
        m.uc.mem_write(e2, pack('<IIII', 0x00010002, 0x00020002, 6, 0))

    # status byte constants the ours-side retry loop reloads every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5),
                    ('ta', 0), ('ic', 49)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    m.set_arg('rpid', 0, pack('<I', inp['rpid']))
    m.set_arg('roid', 0, pack('<I', inp['roid']))
    m.set_arg('loid', 0, pack('<I', inp['loid']))
    m.set_arg('ingame', 0, pack('<I', inp['ingame']))

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # deny byte: exe pushes a literal, ours full ECX after a byte
          # mov; &ppObj: caller-stack slot differs, value via writes
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp['deny'] == 'retry':
        gd['rets'] = [4, 5]     # SHARED, DENIED, then exhaust -> SUCCESS
    elif inp['deny'] == 'fail':
        gd['default'] = {'writes': [(2, [spr])], 'ret': 2}
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})

    m.add_stub({'name': 'CGameSpriteLastUpdate::Initialize', 'kind': 'code',
                'addr': addrs['ini_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {}})

    m.add_stub({'name': 'CMessageSpriteUpdate::CMessageSpriteUpdate',
                'kind': 'code', 'addr': addrs['mc_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0, None, None],
                'ret': 'ecx', 'default': {}})

    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['am_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + VT_BASE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp['objtype']}})

    # per-set new-call counts (waiver 4): exe's single 0x7fc95b thunk
    # makes array-new only when growing, node-new always, message-new
    # only on the full message path; ours splits array-new onto ??_U.
    grow = ((inp['roid'] >> 16) & 0x7fff) >= inp['size']
    msgpath = (inp['ingame'] == 1 and inp['objtype'] == 49
               and inp['idlp'] == inp['rpid'] and inp['deny'] != 'fail')

    # newfail deciding sets: the given new call returns NULL; the exe
    # asserts and CONTINUES with FALSE (0x59af5c / 0x59b04a), so the
    # stub must also keep returning -- the old noreturn stub hid both
    # tails (and ours' pre-trampoline port int3'd / NULL-derefed there)
    nf = inp.get('newfail')

    if side == 'ours':
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['anew_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': [0] if nf == 'array' else [buck2]})
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['snew_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': ([0] if nf == 'node' else [node])
                    + ([msg] if msgpath else [])})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['sdel_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'action': 'free', 'default': {}})
        # exe zeroes the new slots with inline rep stosd; ours via IAT
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True, 'default': {}})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['snew_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': ([0] if nf else
                             ([buck2] if grow else []))
                    + ([node] if not nf else [])
                    + ([msg] if msgpath else [])})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['sdel_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'action': 'free', 'default': {}})

    ua = {'name': 'UtilAssert', 'kind': 'code',
          'addr': addrs['ua_' + side], 'conv': 'cdecl',
          'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
          'default': {'ret': 0}}
    m.add_stub(ua)
    return m


W = dict(rpid=0x00010000, roid=0x00020000, loid=5, ingame=0,
         prov=1, idlp=0x00010000, objtype=49, deny='ok',
         size=3, plant='none')

SETS = {
    # empty bucket, node + prepend, bSetInGame FALSE -> plain TRUE
    'add-basic': dict(W),
    # full ingame path: deny, sprite stores, TYPE_SPRITE, Initialize,
    # InControl TRUE, message ctor + AddMessage, ReleaseDeny
    'add-full': dict(W, ingame=1),
    # full path but InControl FALSE (idlp != sprite rpid): no message
    'add-full-notincontrol': dict(W, ingame=1, idlp=0x00010001),
    # full path but GetObjectType != TYPE_SPRITE: no Initialize/message
    'add-full-nonsprite': dict(W, ingame=1, objtype=7),
    # store bucket 4 >= size 3: grow (array new/copy/zero/delete)
    'add-grow': dict(W, roid=0x00040000),
    # grow AND a two-node duplicate walk (both crosswise misses)
    'add-grow-dupwalk': dict(W, roid=0x00040000, rpid=0x00020003,
                             loid=7, plant='chain'),
    # the quirk the crosswise compare preserves: exact (rpid, roid,
    # loid) re-add MISSES (dup bucket is rpid>>16, entry sits in
    # roid>>16) and a duplicate node is added; both sides TRUE
    'add-dup-exact': dict(W, plant='one'),
    # swapped args: entry->rpid vs roid and entry->roid vs rpid both
    # hit, localObjectID matches -> silent FALSE, no allocation
    'add-dup-swapped': dict(W, rpid=0x00020000, roid=0x00010000,
                            plant='one'),
    # swapped hit with a different localObjectID -> assert then FALSE
    # (0x59b024 add esp,0x10 / xor eax,eax / jmp epilogue); ours'
    # pre-trampoline port ended the arm in int3 (noreturn elision)
    'add-dup-swapped-loidmiss': dict(W, rpid=0x00020000,
                                     roid=0x00010000, loid=999,
                                     plant='one'),
    # GetDeny SHARED then DENIED then SUCCESS (rets exhaust) -> full path
    'add-deny-retry': dict(W, ingame=1, deny='retry'),
    # GetDeny returns 2 -> assert then FALSE (0x59b0d3/0x59b0d6), no
    # ReleaseDeny; ours' pre-trampoline port int3'd at 0x5D564C
    'add-deny-fail': dict(W, ingame=1, deny='fail'),
    # array new returns NULL on the grow arm -> assert then FALSE
    # (0x59af5c xor eax,eax / 0x59af5e jmp epilogue); ours'
    # pre-trampoline port fell through into the pNewArray copy loop
    'add-arraynew-null': dict(W, roid=0x00040000, newfail='array'),
    # node new returns NULL -> assert then FALSE (0x59b04a/0x59b04c);
    # ours' pre-trampoline port fell through into node->... stores
    'add-nodenew-null': dict(W, newfail='node'),
}
