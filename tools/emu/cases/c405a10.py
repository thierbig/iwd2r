"""0x405A10 CAIGroup::GetFormationFaces(short formationType, short rotation),
emulated against our port of the same method
(src/CAIGroup.cpp CAIGroup::GetFormationFaces).

Shape (exe 0x405A10..0x405DC9, scratch listing exe-405a10.txt; ours at
?GetFormationFaces@CAIGroup@@QAEPAFFF@Z): allocate a WORD faces[count]
buffer, zero-fill it, GetShare the group leader (head node, retry while
SHARED/DENIED, silent bail when the code is not SUCCESS -- faces leak on
purpose), then when count > 12 snapshot the member ids into a LONG pids
array; formation FORMATION_NONE (12) frees and rebuilds that snapshot;
then for every member: table ftype 1..11 copies the per-formation WORD
from the exe's rdata table, ftype 12 GetShare-shares the member (same
retry), reads its m_nDirection and ReleaseShare, and out-of-range ftypes
rotate only; every arm ends in the shared rotation ((rot*16)/360 round
via imul 0xb60b60b7, added to the face and wrapped into [-16,15)); the
tail ReleaseShares the leader (inline id read in the exe, real GetId in
ours) and frees the pids snapshot.  Returns the faces pointer in EAX.

Waivers, all listing-verified (exe-405a10.txt / ours-46d330.txt):
1.  Faces-table rdata + jump-table shape: the exe jumps through a
    12-entry table at 0x405DCC (ftype 12 -> a dedicated gd-collect arm
    at 0x405C23; ftypes 1..11 -> per-formation WORD bases at
    0x8479EC..0x847B04, 0x1C stride, entries decoded via pefile); ours
    has an 11-entry table at 0x46D640 and special-cases ftype 12 into
    the member arm at 0x46D543 (cmp ax,0xC).  Same observable behavior:
    the driven table words [0..11] are identical on both images for all
    11 ftypes, and exe table words 12+ are dead rdata packing (esi >= 12
    routes to the member arm before the table read on both sides).
2.  Accessor chain: ours' CBaldurChitin::GetObjectGame and
    CInfGame::GetObjectArray are real out-of-line calls over planted
    memory -- the CInfGame pointer carries game_pad = 0x372C minus the
    live m_cObjectArray offset so ours' chain lands on the exe's
    inlined game+0x372C receiver; the exe inlines both.  No stub events
    on either side (c5114d0 / c4282c0 class).
3.  GetShare / ReleaseShare seam: the THREAD_ASYNCH byte slot is masked
    0xFF (ours loads it with `mov cl,[THREAD_ASYNCH]` over a dirty ECX
    in three call sites and movzx in the fourth; the exe zeroes the
    register first); the &ppObj slots are masked 0 -- they are
    caller-stack addresses that differ between the frames -- and the
    stub delivers the sprite pointer INTO that slot via 'writes'; the
    CGameObjectArray receiver game+0x372C is identical both sides and
    compared for real (c5114d0 class).
4.  Sprite field offsets: the exe reads the member facing at the inline
    literal 0x5380 and the leader id at 0x5C; ours reads the live PDB
    offsets (CGameSprite m_nDirection 0x4A7A, CGameObject m_id 0x64
    through the real out-of-line GetId 0x41FFBE).  One shared sprite
    blob is planted at both offset pairs; reads are not compared, the
    delivered pointer and the stored WORD results are.
5.  Member-list / frame layout: the exe CAIGroup keeps the MFC list
    unaligned (head 0xA, count 0x12), clobbers EBP with the rotation
    after `mov bp,[esp+0x28]` and re-reads the loop bound through its
    this-backup slot; ours keeps the list 8-aligned (the build pads
    after m_groupChanged vs the src comment's 0006), the bound at
    [ebp-8] and re-reads the rotation from [ebp+0xC].  The exe
    pre-zeroes its pids slot at 0x405A36 and ours clears the reused
    faces-backup slot at 0x46D3CA, so the count <= 12 tails free
    nothing on both sides; both FORMATION_NONE frees carry a NULL test
    (exe 0x405AF0, ours 0x46D412).
6.  Faces leak parity: neither side ever frees the faces buffer; both
    bail paths (NULL head, leader deny not SUCCESS) jump straight to
    the epilogue and return it.  The returned pointer is compared.
7.  new/delete seam: the exe calls scalar operator new[] 0x7FC95B /
    operator delete 0x7FC984, ours ??_U/??_V (via the ILTs at
    0x40C685 / 0x41447A) -- stubbed name-matched with the machine's
    bump allocator / free so the allocation sizes and freed addresses
    compare for real.  The zero-fill codegen differs (exe walks the
    buffer word-at-a-time re-reading count, ours rep stosd/stosw) but
    the written bytes match.

Undriven: nothing reachable is left out -- the ftype 12 arm is driven
at count 13 (gd-collect/member arm) and at count 4 (free-skip +
rebuild), the leader and member deny retry loops are bounded by 'rets'
exhausting to SUCCESS, and the out-of-range ftype rotate-only guard is
driven with ftype 13.

Fixture note: ours-side offsets (CAIGroup list head/count, sprite
direction, object id, chitin members) are read live from the PDB via
layout; nothing hard-codes an ours-side offset.  The exe-side offsets
are frozen listing literals.

Full side-by-side read 2026-12-28: the count=4 table sets only ever
read table words [0..3]; the exe jump table at 0x405DCC is NOT
base-ascending -- decoded entries map ftype1->0x405CC3 (base
0x847A08), ftype2->0x405CB5 (0x8479EC), ftype3->0x405D01 (0x847A94),
ftype4->0x405CDB (0x847A40), ftype5->0x405CF3 (0x847A78),
ftype6->0x405CE9 (0x847A5C), ftype7->0x405CCD (0x847A24),
ftype8->0x405D0F (0x847AB0), ftype9->0x405D19 (0x847ACC),
ftype10->0x405D35 (0x847B04), ftype11->0x405D27 (0x847AE8),
ftype12->0x405C23 (gd-collect) -- and a static read of all 11 rdata
tables (stride 0x1C) matches ours' FORMATION_*_FACE words [0..11]
one-for-one, so the undriven words [4..11] are covered too.  Exe
table words 12-13 per 0x1C stride are never read (table arm runs only
for index < 12, max read base+22).  Also verified: both bail paths
(NULL head 0x405A53 / leader not SUCCESS 0x405AAD) jump straight to
0x405DC0 returning the leaked faces; member-arm GetShare failure
continues (jne 0x405D72 both at 0x405B9D and 0x405C76, no store, no
ReleaseShare); rotation adds the /360 quotient in 16 bits (add dx
0x405BF0/0x405D5A == ours' SHORT truncation) then signed mod 16
(and 0x8000000F + dec/or/inc) == ours' SHORT % 16; tail order is
leader ReleaseShare 0x405DAE THEN pids free behind NULL test
0x405DB3-0x405DB8 (ebx reloaded from the this-backup slot 0x405D85,
not the walked pointer); count<=0 skips to the same tail via
0x405B36.  No DIFF, no src change.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch exe-405a10.txt)
EXE_HEAD = 0xA          # CAIGroup m_memberList.m_pNodeHead
EXE_COUNT = 0x12        # CAIGroup m_memberList.m_nCount
EXE_SPRITE_FACE = 0x5380
EXE_SPRITE_ID = 0x5C
EXE_CHITIN_GAME = 0x1C54
EXE_ARRAY_OFF = 0x372C

CASE = {
    'name': 'CAIGroup::GetFormationFaces',
    'short': 'GetFormationFaces builds the per-member facing table '
             '(formation tables + rotation)',
    'exe': 0x405A10,
    'ours': ('map', '?GetFormationFaces@CAIGroup@@QAEPAFFF@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIGroup',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',       # faces buffer pointer in EAX
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'nw_orig': 0x7FC95B,
        'nw_ours': ('map', '??_U@YAPAXI@Z'),        # operator new[]
        'dl_orig': 0x7FC984,
        'dl_ours': ('map', '??_V@YAXPAX@Z'),        # operator delete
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
    # game is only ever ADDRESS-computed (ours GetObjectArray 0x63DD20 is
    # `lea eax,[ecx+m_cObjectArray]; ret`, the exe inlines the same lea);
    # nothing derefs the receiver, so a token blob carrying the pad works
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)  # spans chitin+0x1C54 (real deref in ours)
    spr = blk_alloc(0x5390)     # spans face 0x5380/0x4A7A and id 0x5C/0x64
    count = inp['count']
    nodes = [blk_alloc(0x10) for _ in range(count)]
    b1 = blk_alloc(4)           # ftype (val)
    b2 = blk_alloc(4)           # rot (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('ftype', b1, 4, 'val'), ('rot', b2, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head_rel = layout.nested_offset(
            pdb, 'CAIGroup', ('m_memberList', 'm_pNodeHead'))
        count_rel = layout.nested_offset(
            pdb, 'CAIGroup', ('m_memberList', 'm_nCount'))
        face_rel = layout.our_offsets(pdb, 'CGameSprite')['m_nDirection'][0]
        id_rel = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        head_rel, count_rel = EXE_HEAD, EXE_COUNT
        face_rel, id_rel = EXE_SPRITE_FACE, EXE_SPRITE_ID
        game_pad = 0
        ch_game = EXE_CHITIN_GAME

    # member list: chain of nodes (next at +0, id at +8) with distinct ids
    ids = [0x1000 + i * 0x11 for i in range(count)]
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < count else 0
        m.uc.mem_write(node, pack('<II', nxt, ids[i]))
    m.uc.mem_write(this + head_rel, pack('<I', nodes[0] if count else 0))
    m.uc.mem_write(this + count_rel, pack('<I', count))

    # chitin -> game chain; ours' CInfGame pointer carries the pad so its
    # real GetObjectArray lands on the exe's inlined game+0x372C receiver
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))

    # sprite: facing WORD and leader id planted at BOTH sides' offsets
    # (each side reads its own; reads are not compared, waiver 4)
    m.uc.mem_write(spr + EXE_SPRITE_FACE, pack('<H', inp['face']))
    m.uc.mem_write(spr + face_rel, pack('<H', inp['face']))
    m.uc.mem_write(spr + EXE_SPRITE_ID, pack('<I', ids[0] if count else 0))
    m.uc.mem_write(spr + id_rel, pack('<I', ids[0] if count else 0))

    # status byte constants the deny loops reload every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    m.uc.mem_write(b1, pack('<I', inp['ftype'] & 0xFFFFFFFF))
    m.uc.mem_write(b2, pack('<I', inp['rot'] & 0xFFFFFFFF))

    gd = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: ours full ECX after a byte mov; &ppObj: caller-stack
          # slot differs, sprite delivered via writes (slot 2 = raw index 3)
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp['gd'] != 'ok':
        gd['rets'] = list(inp['gd'])
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'operator new[]', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['dl_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


W = dict(count=4, ftype=2, rot=0x5A, face=0x123, gd='ok')

SETS = {
    # count 0: head NULL -> silent bail after nw(0), faces leak
    'faces-empty': dict(W, count=0, rot=90),
    # leader GetShare returns 2: not SUCCESS -> silent bail, no
    # ReleaseShare, no free
    'leader-deny-fail': dict(W, count=3, gd=[2]),
    # leader retry SHARED -> DENIED -> SUCCESS (rets exhaust), then
    # table ftype 2
    'leader-retry': dict(W, gd=[4, 5, 0]),
    # table arms, ftypes 1..11 (one shared rotation shape each)
    'type-1': dict(W, ftype=1, rot=0x40),
    'type-2': dict(W),
    'type-3': dict(W, ftype=3, rot=0x21),
    'type-4': dict(W, ftype=4, rot=-45),
    'type-5': dict(W, ftype=5, rot=0x7F),
    'type-6': dict(W, ftype=6, rot=-1),
    'type-8': dict(W, ftype=8, rot=0x100),
    'type-9': dict(W, ftype=9, rot=0x0F),
    'type-10-count13': dict(W, count=13, ftype=10, rot=0x11,
                            gd=[4, 5, 0, 0]),
    'type-11': dict(W, ftype=11, rot=-120),
    # count 13 + leader retry: pids snapshot (nw count*4), table ftype 7
    'type-7-count13': dict(W, count=13, ftype=7, rot=0x33,
                           gd=[4, 5, 0, 0]),
    # FORMATION_NONE at count 13: free + rebuild pids, every index < 12
    # through the gd-collect arm, index 12 through the member arm
    'formation-none': dict(W, count=13, ftype=12, rot=-90),
    # FORMATION_NONE with a member GetShare failing after a retry:
    # store/ReleaseShare/rotation skipped, loop continues
    'member-fail': dict(W, count=13, ftype=12, rot=0, gd=[0, 4, 0, 2]),
    # FORMATION_NONE at count 4: both sides' free-skip NULL test, rebuild,
    # all indices through the member/gd-collect arm, tail free
    'formation-none-small': dict(W, ftype=12, rot=0x40),
    # ftype out of range: rotate-only guard arm
    'type-13-rotate-only': dict(W, ftype=13, rot=-30),
}
