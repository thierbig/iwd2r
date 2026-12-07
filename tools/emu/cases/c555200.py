"""0x555200 CVisualEffect::SetAllDelete(), emulated against our port of the
same method (src/CVisualEffect.cpp CVisualEffect::SetAllDelete).

Shape (exe 0x555200..0x55528A, scratch listing exe-555200.txt; ours at
?SetAllDelete@CVisualEffect@@QAEXXZ): walk m_activeAnimations (MFC-style
node list: next at +0, LONG id at +8, walk until NULL -- no count is
read); for every id: GetDeny(id, THREAD_ASYNCH, &animation, INFINITE)
retrying while SHARED/DENIED; on SUCCESS (static_cast<CVEFVidCell*>
(animation))->m_bltFlagsExtra |= 0x20, then ReleaseDeny(id,
THREAD_ASYNCH, INFINITE); on any other code (e.g. the fail code 2) skip
the flag OR and the ReleaseDeny and keep walking.  Void return, no SEH,
no cookie on either side, no allocation inside the loop.

Waivers, all listing-verified (exe-555200.txt / ours-84e4d0.txt):
1.  Accessor chain: the exe inlines [g_pBaldurChitin]+0x1C54 -> game ->
    receiver game+0x372C and RE-derives the whole chain on every retry
    pass (retry target 0x555214 sits before the chain reads); ours makes
    two real out-of-line calls before the loop (GetObjectGame via ILT
    0x40CA18, CInfGame::GetObjectArray via ILT 0x409336 -> 0x63DD20
    `lea eax,[ecx+m_cObjectArray]; ret`) and keeps the receiver in EBX
    across retries.  No stub events on either side; the chitin->game
    pointer is planted with game_pad = 0x372C minus the live
    m_cObjectArray offset so ours' chain lands on the exe's inlined
    receiver address, which the GetDeny stub compares for real (the
    c405a10 / c431140 game_pad trick).  The token game blob is only ever
    address-computed (nothing derefs it), so 0x10 bytes suffice.
2.  List head offset + node shape: the exe reads the MFC
    CList<LONG,LONG> head at this+0x232 (the list spans 0x22E..0x24A,
    28 bytes); ours' build keeps the list 16 bytes at a shifted offset
    (head live-read from the PDB via layout.nested_offset, currently
    0x23C).  Each side is planted with its own head slot pointing at the
    SAME shared node array, whose shape is identical on both images
    (next at +0, id at +8, 0x10 stride) -- reads are not compared, the
    walked ids and the GetDeny/ReleaseDeny call sequences are.
3.  Flag write offset + per-side shifted delivery: the exe ORs the
    delivered object at the inline literal obj+0x86; ours ORs the live
    PDB offset m_bltFlagsExtra (currently 0x90).  Instead of exempting
    the write, build() delivers per-side shifted pointers through the
    GetDeny stub (exe: obj; ours: obj + (0x86 - flag_rel)) so BOTH
    sides' read-modify-write lands on the same address obj+0x86 with the
    same value -- the OR compares for real as an identical 'other'-region
    write tuple (obj+0x86 is inside the deterministic blk area, whose
    writes keep their absolute offset).  The delivered pointer values
    themselves live in masked caller-stack slots (&ppObj arg masked 0,
    delivered via 'writes'; stack writes are dropped by keep) and are
    never compared.  The initial flag byte 0x40 is planted once at
    obj+0x86; after the OR both sides leave 0x60 there.
4.  Status-byte seam: the deny-loop status constants are byte statics
    (exe 0x85186C/0x851870/0x851871/0x851873, ours' equivalents
    map-resolved).  The exe loads THREAD_ASYNCH with `xor edx,edx /
    mov dl,[...]` at the GetDeny site and re-derives it before the
    ReleaseDeny; ours uses movzx -- all loads produce the byte value, and
    the ta argument is masked 0xFF anyway (c405a10 class).
5.  GetDeny / ReleaseDeny seam: raw VC6 thiscall orders
    [this, id, &ppObj, ta, -1] -> nargs 4, pop 16 and
    [this, id, ta, -1] -> nargs 3, pop 12; the &ppObj slot is masked 0
    (caller-stack addresses differ between the frames) and the stub
    delivers the object pointer INTO it via 'writes'; the receiver
    game+0x372C is identical on both sides and compared for real.
    Retry loops are bounded by scripted 'rets' exhausting to the
    default SUCCESS, reset per set.
6.  Stale src comments: src/CVisualEffect.h comments the flag as 0x0018
    and the list as 0x022E, but both binaries disagree (exe 0x86/0x232,
    ours 0x90/0x23C compiled) -- the case never hard-codes an ours-side
    offset; exe literals are frozen from the listings.

Undriven: nothing reachable is left out -- the head-NULL bail is the
'empty' set, SHARED/DENIED retries and the not-SUCCESS skip are driven
explicitly, and the loop tail (walk until next == NULL) is driven at
counts 1, 2 and 3.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch exe-555200.txt)
EXE_HEAD = 0x232        # CVisualEffect m_activeAnimations.m_pNodeHead
EXE_FLAG = 0x86         # CVEFVidCell m_bltFlagsExtra (exe inline literal)
EXE_CHITIN_GAME = 0x1C54
EXE_ARRAY_OFF = 0x372C

CASE = {
    'name': 'CVisualEffect::SetAllDelete',
    'short': 'SetAllDelete flags every active animation for delete '
             '(CList walk + GetDeny/ReleaseDeny)',
    'exe': 0x555200,
    'ours': ('map', '?SetAllDelete@CVisualEffect@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CVisualEffect',
    'this_size': 0x2C2,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # game is only ever ADDRESS-computed (exe lea game+0x372C, ours'
    # GetObjectArray 0x63DD20 is `lea eax,[ecx+m_cObjectArray]; ret`)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)  # spans chitin+0x1C54 (real deref in ours)
    obj = blk_alloc(0x100)      # the delivered CVEFVidCell
    count = inp['count']
    nodes = [blk_alloc(0x10) for _ in range(count)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head_rel = layout.nested_offset(
            pdb, 'CVisualEffect', ('m_activeAnimations', 'm_pNodeHead'))
        flag_rel = \
            layout.our_offsets(pdb, 'CVEFVidCell')['m_bltFlagsExtra'][0]
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        head_rel, flag_rel = EXE_HEAD, EXE_FLAG
        ch_game = EXE_CHITIN_GAME
        game_pad = 0

    # animation list: chain of nodes (next at +0, id at +8), one shared
    # array pointed at by BOTH sides' head slots (waiver 2)
    ids = [0x1000 + i * 0x11 for i in range(count)]
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < count else 0
        m.uc.mem_write(node, pack('<IIII', nxt, 0, ids[i], 0))
    m.uc.mem_write(this + head_rel, pack('<I', nodes[0] if count else 0))

    # chitin -> game chain; ours' CInfGame pointer carries the pad so its
    # real GetObjectArray lands on the exe's inlined game+0x372C receiver
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))

    # initial flag byte at the shared landing address obj+0x86; after the
    # OR both sides leave 0x60 there (waiver 3)
    m.uc.mem_write(obj + EXE_FLAG, pack('<I', 0x40))

    # status byte constants the deny loops reload every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    # per-side shifted delivery: exe writes obj+0x86, ours writes
    # ptr+flag_rel -- shift ours' pointer so both land on obj+0x86
    ptr = obj if side == 'exe' else obj + (EXE_FLAG - flag_rel)

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: masked 0xFF both sides; &ppObj: caller-stack slot
          # differs, object delivered via writes (slot 2 = stack index 2)
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [ptr])], 'ret': 0}}
    if inp['gd'] != 'ok':
        gd['rets'] = list(inp['gd'])
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    return m


W = dict(count=1, gd='ok')

SETS = {
    # count 0: head NULL -> immediate bail, no calls at all
    'empty': dict(W, count=0),
    # single node, straight SUCCESS: GetDeny, flag OR, ReleaseDeny
    'single': dict(W),
    'three': dict(W, count=3),
    # one node, SHARED -> DENIED -> SUCCESS retry loop
    'retry': dict(W, gd=[4, 5, 0]),
    # GetDeny returns the fail code 2: skip OR + ReleaseDeny, keep walking
    'deny-fail': dict(W, count=2, gd=[2, 0]),
    # node1 retries then SUCCESS, node2 fails (no ReleaseDeny), node3 SUCCESS
    'mixed': dict(W, count=3, gd=[4, 5, 0, 2, 0]),
    # node1 SUCCESS, node2 DENIED x2 then SUCCESS
    'mid-retry': dict(W, count=2, gd=[0, 5, 5, 0]),
}
