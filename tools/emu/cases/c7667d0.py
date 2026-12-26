"""0x7667D0 CObjectMarker::Render(CGameArea* pArea, CVidMode* pVidMode,
int a3), emulated against our port of the same method
(src/CObjectMarker.cpp CObjectMarker::Render).

Shape (exe 0x7667D0..0x7668C0, listing ours-6b1180.txt; ours at
?Render@CObjectMarker@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z 0x6b1180):
walk the embedded id list from the head slot, and per node GetShare the
sprite id (retry while SHARED/DENIED, skip the node on any other code),
apply five visibility gates on the shared sprite (m_active, m_activeAI,
m_activeImprisonment, signed m_canBeSeen > 0, m_pArea == pArea), call
CGameSprite::RenderMarkers(pVidMode, a3) when all gates hold, and
ReleaseShare the id on both the rendered and the gate-failed arms
(skipped on the not-SUCCESS arm); the loop ends when the next pointer
is NULL.  Returns void.

Waivers, all listing-verified (exe 0x7667D0.. dump / ours-6b1180.txt):
1.  Accessor chain: ours' CBaldurChitin::GetObjectGame (0x48d420 via
    ILT 0x40c8c9) and CInfGame::GetObjectArray (0x639290 `lea
    eax,[ecx+0x372C]; ret` via ILT 0x409232) are real out-of-line calls
    over planted memory -- the CInfGame pointer carries game_pad = 0x372C
    minus the live m_cObjectArray offset so ours' chain lands on the
    exe's inlined game+0x372C receiver (exe g_pBaldurChitin 0x8cf6dc ->
    [eax+0x1c54] -> add ecx,0x372c at 0x7667ee..0x76680e).  No stub
    events on either side (c405a10 class).
2.  GetShare / ReleaseShare seam: the THREAD_1 byte slot is masked 0xFF
    (exe `xor edx,edx; mov dl,[0x851874]` at 0x7667f9/0x76689d; ours
    `mov cl,[0xc58afc]` at 0x6b11b2 and `movzx ecx` at 0x6b1226 -- ours
    carries dirty upper ECX bits, the exe zeroes the register first);
    the &ppObj slots are masked 0 -- each side aliases a different
    caller-arg slot (exe reuses its a3 arg slot, `lea ecx,[esp+0x20]`
    at 0x766803; ours reuses its pArea arg slot, `lea edx,[ebp+0x8]` at
    0x6b11b8) -- and the stub delivers the sprite pointer INTO that
    slot via 'writes' (slot 2); both sides pre-read their gate anchor
    before the call and re-read the delivered pointer after (exe
    [esp+0x1c] at 0x766840, ours [ebp+0x8] at 0x6b11df).  The
    CGameObjectArray receiver game+0x372C is identical both sides and
    compared for real.
3.  Sprite field offsets: shared literals pinned from BOTH listings --
    m_active +0x50A6, m_activeAI +0x50AA, m_activeImprisonment +0x50AE,
    WORD m_canBeSeen +0x60, m_pArea +0x12 (exe mov/test pairs at
    0x766844/0x76684e/0x766858, cmp word at 0x766862, cmp at 0x76686d;
    ours cmp-mem at 0x6b11e2/0x6b11eb/0x6b11f4, cmp word at 0x6b11fd,
    cmp at 0x6b1204).  Same-class shared-literal pin as m_id +0x5C in
    c766780; the delivered blob carries identical bytes, so the same
    gate arm fires on both sides.
4.  List head slot: both sides' CList keeps a leading vptr slot inside
    the CObjectMarker member (member base 0x6E: exe ctor `lea` at
    0x76663C, our static_assert in src/CObjectMarker.h; CList vptr
    re-store 0x85c210 exe / 0xc63930 ours in 766690.md), so the
    iteration head is this+0x72 on BOTH sides (exe `mov edi,[ecx+0x72]`
    at 0x7667d1; ours `mov esi,[ecx+0x72]` at 0x6b1184) -- a shared
    literal, not a divergence.  Nodes are next@+0 / value(id)@+8 on
    both sides (exe `mov edi,[edi]` / `mov esi,[eax+0x8]` at
    0x7667e9/0x7667eb; ours `mov edi,[esi+0x8]` / `mov esi,[esi]` at
    0x6b1194/0x6b1197).  Render reads only the head, not the count.
5.  RenderMarkers seam: a non-virtual direct call on both sides (exe
    `call 0x704770` at 0x766874; ours ILT 0x41f343 -> 0x5e5660 at
    0x6b120f, map ?RenderMarkers@CGameSprite@@QAEXPAVCVidMode@@H@Z).
    The stub is fully compared (no arg masks): the receiver is the
    delivered sprite blob and the args are the pVidMode cell address
    and the a3 value -- identical records on both sides.
6.  Codegen-only, none fixture-visible: the exe's five gates are
    `mov eax,[ecx+off]; test` vs ours' `cmp dword [ecx+off],0`; the
    exe's status compares are `movzx ax,al; cmp ax,cx` vs ours' `cmp
    al,[static]`; the exe's two ReleaseShare push arms (fallthrough
    `xor eax,eax; mov al` + `jmp` at 0x766885..0x766890, gate-fail
    `xor edx,edx; mov dl` at 0x76689d) converge on one shared
    `add ecx,0x372c; call 0x599e70` at 0x7668a9 while ours has a single
    shared sequence at 0x6b1214..0x6b1233; ours re-enters the loop at
    the id load (0x6b1194) vs the exe's node-advance re-entry
    (0x7667e7).

7.  Ours walks a copy of the list (the AI thread changes the member while
    the main thread draws). CObjectMarker::CopyObjectIds, ours only, is
    stubbed: it puts the fixture's node chain into the caller's local
    CList (head at +4), so the walk itself still runs for real; its destructor's operator
    delete is stubbed too.

Undriven: nothing reachable is left out -- the empty-list bail, the
SHARED/DENIED retry loop, the not-SUCCESS node skip, every one of the
five gate-false arms (including negative m_canBeSeen), the area
mismatch, and the multi-node mixed sequence are all driven.

Fixture note: every offset in build() is a shared literal verified in
both listings (head 0x72, sprite gates, node fields, chitin chain);
nothing is read from one side only and nothing hard-codes an
ours-side-only offset.
"""

import struct

# shared listing literals, identical on both images (waivers 3 and 4)
EXE_LIST_HEAD = 0x72     # CList vptr(+0x6E) then m_pNodeHead
EXE_SPRITE_ACTIVE = 0x50A6
EXE_SPRITE_AI = 0x50AA
EXE_SPRITE_IMPR = 0x50AE
EXE_SPRITE_CBS = 0x60    # WORD, signed > 0 test
EXE_SPRITE_AREA = 0x12
EXE_CHITIN_GAME = 0x1C54
EXE_ARRAY_OFF = 0x372C

CASE = {
    'name': 'CObjectMarker::Render',
    'short': 'Render walks the marker id list and renders visible '
             'sprites (GetShare + gates + RenderMarkers)',
    'exe': 0x7667D0,
    'ours': ('map', '?Render@CObjectMarker@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CObjectMarker',
    'this_size': 0x8A,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'rmo_orig': 0x704770,
        'rmo_ours': ('map', '?RenderMarkers@CGameSprite@@QAEXPAVCVidMode@@H@Z'),
        'copy_ours': ('map', '?CopyObjectIds@CObjectMarker@@QAEXAAV?$CList@HABH@@@Z'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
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
        't1_orig': 0x851874,
        't1_ours': ('map', '?THREAD_1@CGameObjectArray@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # game is only ever ADDRESS-computed (ours GetObjectArray 0x639290 is
    # `lea eax,[ecx+m_cObjectArray]; ret`, the exe inlines the same lea);
    # nothing derefs the receiver, so a token blob carrying the pad works
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)  # spans chitin+0x1C54 (real deref in ours)
    spr = blk_alloc(0x5400)     # spans the 0x50A6..0x50AE gates and 0x12/0x60
    area = blk_alloc(0x10)      # pArea arg (ref): cell address is the arg
    vid = blk_alloc(0x10)       # pVidMode arg (ref)
    a3 = blk_alloc(4)           # a3 arg (val): cell content is the arg
    count = inp['n']
    nodes = [blk_alloc(0x10) for _ in range(count)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', area, 4, 'ref'), ('pVidMode', vid, 4, 'ref'),
                 ('a3', a3, 4, 'val')])

    # id list: chain of nodes (next at +0, id at +8) with distinct ids;
    # both sides read the head at this+0x72 (waiver 4)
    ids = [0x2000 + i * 0x13 for i in range(count)]
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < count else 0
        m.uc.mem_write(node, pack('<III', nxt, 0, ids[i]))
    m.uc.mem_write(this + EXE_LIST_HEAD, pack('<I', nodes[0] if count else 0))

    # chitin -> game chain; ours' CInfGame pointer carries the pad so its
    # real GetObjectArray lands on the exe's inlined game+0x372C receiver
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_CHITIN_GAME, pack('<I', game))

    # sprite: the five gate fields are shared offsets on both sides, so
    # one seed set drives the same arm on both; the m_pArea gate compares
    # the pushed pArea arg (the area cell address) unless area_ok is 0
    m.uc.mem_write(spr + EXE_SPRITE_ACTIVE, pack('<I', inp['ga']))
    m.uc.mem_write(spr + EXE_SPRITE_AI, pack('<I', inp['gai']))
    m.uc.mem_write(spr + EXE_SPRITE_IMPR, pack('<I', inp['gim']))
    m.uc.mem_write(spr + EXE_SPRITE_CBS, pack('<H', inp['cbs'] & 0xFFFF))
    m.uc.mem_write(spr + EXE_SPRITE_AREA,
                   pack('<I', area if inp['area_ok'] else vid))

    # ours only: the copied list is the fixture's chain (waiver 7)
    if side == 'ours':
        m.add_stub({'name': 'CObjectMarker::CopyObjectIds', 'kind': 'code',
                    'addr': addrs['copy_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'arg_masks': [None, 0],
                    # the vptr slot (the destructor sets it itself), head
                    'default': {'writes': [(0, [0, nodes[0] if count else 0])],
                                'ret': 0}})

        # the copy's destructor frees its nodes
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})

    # status byte constants the retry loops reload every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0),
                    ('t1', 3)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    m.uc.mem_write(a3, pack('<I', inp['a3'] & 0xFFFFFFFF))

    gd = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # t1 byte: ours full ECX after a byte mov; &ppObj: caller-arg
          # slot differs (exe a3 slot, ours pArea slot), sprite delivered
          # via writes (slot 2 = raw index 3)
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

    # fully compared: receiver = delivered sprite, args = pVidMode cell
    # address + a3 value (waiver 5)
    m.add_stub({'name': 'CGameSprite::RenderMarkers', 'kind': 'code',
                'addr': addrs['rmo_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'default': {'ret': 0}})
    return m


W = dict(n=1, ga=1, gai=1, gim=1, cbs=1, a3=0x77, area_ok=1, gd='ok')

SETS = {
    # count 0: head NULL -> immediate bail, no GetShare at all
    'empty': dict(W, n=0),
    # one node, all gates hold: RenderMarkers + ReleaseShare fire
    'one-ok': dict(W),
    # DENIED -> SHARED -> SUCCESS retry loop, then render
    'retry': dict(W, gd=[5, 4, 0]),
    # code lands on a non-SUCCESS byte: node skipped, no render, no
    # ReleaseShare, loop advances
    'fail-code': dict(W, gd=[2]),
    # each gate false: render skipped, ReleaseShare still fires
    'gate-active': dict(W, ga=0),
    'gate-ai': dict(W, gai=0),
    'gate-impr': dict(W, gim=0),
    # signed m_canBeSeen: zero and negative both fail the jle
    'cbs-zero': dict(W, cbs=0),
    'cbs-neg': dict(W, cbs=-1),
    # m_pArea != pArea (seeded with the pVidMode cell address instead)
    'area-mismatch': dict(W, area_ok=0),
    # three nodes: ok / retry-then-ok / fail-code skip, tail exit
    'multi-mixed': dict(W, n=3, gd=[0, 5, 4, 0, 2]),
}
