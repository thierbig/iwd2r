"""0x55AB80 IcewindCProjectileTargetMap::DeliverStrike(), emulated against
our port of the same private method (src/IcewindCProjectileTargetMap.cpp
IcewindCProjectileTargetMap::DeliverStrike).

Shape (exe 0x55AB80..0x55ACBF, scratch listing exe-55ab80.txt; ours at
?DeliverStrike@IcewindCProjectileTargetMap@@AAEXH@Z = 0x86D500, scratch
ours-55ab80.txt): GetShare(targetId, THREAD_ASYNCH, &object, INFINITE) once
(NO retry loop); any code other than SUCCESS exits WITHOUT ReleaseShare;
on SUCCESS vtable-dispatch GetObjectType (slot 1) and compare against
CGameObject::TYPE_SPRITE (0x31); if equal, snapshot m_posOld = GetPos()
(slot 7, CPoint& reference return), then either IsTargetImmune(owner,
sprite) == 1 -> FeedBackImmuneToResource(sprite, owner.m_sourceRes), or
walk owner.m_effectList (MFC nodes next+0 / value+8) and per effect do
Copy() (slot 1) -> operator new(0x10) -> build the CMessageAddEffect
(Copy() payload, caller = owner id, target = sprite id) -> AddMessage(msg,
FALSE) via [g_pBaldurChitin]->GetMessageHandler(); finally re-derive the
chain and ReleaseShare(targetId, THREAD_ASYNCH, INFINITE).  The NULL
malloc arm still enqueues the (NULL) message on both sides.  Void return;
exe has a bare prologue, ours wraps the body in SEH.

Waivers, all listing-verified (exe-55ab80.txt / ours-55ab80.txt):
1.  Accessor chain: the exe inlines [g_pBaldurChitin]+0x1C54 -> game ->
    receiver game+0x372C before GetShare / ReleaseShare and
    [g_pBaldurChitin] -> game+0x4980 for AddMessage; ours makes real
    out-of-line calls (GetObjectGame via ILT 0x40CA18, CInfGame::
    GetObjectArray via ILT 0x409336 -> 0x63DD20 `lea
    eax,[ecx+m_cObjectArray]; ret`, GetMessageHandler 0x48ED60 `lea
    eax,[ecx+0x49d0]; ret` -- the address is COMPUTED, never loaded, so a
    planted handler pointer cannot work).  One shared blob base chb, the
    EXE'S chitin pointer pinned AT it: ours' chitin pointer sits
    chb - (live m_cMessageHandler 0x49D0 - exe 0x4980) = chb - 0x50, so
    BOTH AddMessage receivers compute chb+0x4980 and the AddMessage stub
    `this` compares for real (handler-embedded shift, this row's
    analogue of the game_pad trick).  Pinning the exe side (frozen
    literals only) keeps the orig branch free of any layout import --
    pe.path on the orig side is the VANILLA exe and its PDB does not
    exist (first-iteration lesson: the orig branch must never resolve
    ours-side offsets against Path(pe.path).with_suffix('.pdb')).
    ours' shifted pointer lands below chb, so a pad blob is allocated
    immediately before chb keeping it mapped (the
    c516f10 pad-first doctrine for negative shifted pointers).  Both
    game-deref slots are planted: exe reads chitin+0x1C54 (chb+0x1C54),
    ours chitin'+0x1C54 (chb+0x1C04, live m_pObjectGame); ours' game
    pointer carries game_pad = 0x372C - live m_cObjectArray (0x50) so
    its real GetObjectArray lands on the exe's inlined game+0x372C
    receiver, which the GetShare / ReleaseShare stubs compare for real.
    The game blob is only ever ADDRESS-computed, so 0x10 bytes suffice;
    ours' chitin reads stay inside chb (chb+0x1C04).
2.  Deep-stack sprite (m_posOld drift): the exe writes GetPos() into
    sprite+0x5362/+0x5366, ours into sprite+0x4A5C/+0x4A60 (live
    m_posOld); the ids differ the same way (exe 0x5C, ours live m_id
    0x64).  The delivered sprite sits at STACK_LO+0x40000 (span 0x5400,
    far below the live frames at ESP0), so those per-side-offset writes
    classify 'stack' and drop from BOTH the sequence compare and
    final_state (machine.py `_region`), while the pointer itself stays
    UNSHIFTED -- GetObjectType / GetPos / IsTargetImmune / FeedBack
    receive the same `this` / sprite argument on both sides and compare
    for real.  The CPoint the GetPos stub hands back is a shared BLK blob
    (0x2A0, 0x2B1) both sides deref for real.  This is the c55b1b0
    stack-region doctrine; this_size itself is not observable from
    DeliverStrike (no ctor/alloc in it) -- only [this+4] (owner) is read,
    blob max(0x34, our_end).
3.  Node fill (exe inline vs ours real ctor): the exe fills its
    operator-new node inline (vtable static 0x8487CC at +0, sprite id +4,
    owner id +8, Copy() result +0xC); ours calls its real out-of-line
    CMessageAddEffect ctor (ILT 0x418BE2 -> 0x670C00: stores the Copy()
    result at +0xC, vtable 0xC5F1C4, then the real CMessage base ctor
    0x40C77A -> 0x670B40 stores caller id at +8 / target id at +4) -- the
    same field semantics, listing-verified on both sides.  The new node
    address is identical on both sides (operator new stubbed to one
    shared deep-stack address STACK_LO+0x3F800), so the fills land on the
    same addresses but classify 'stack' and drop: the node's byte
    representation is inside the message boundary (c5760b0 / c55b1b0
    container doctrine).  The compared observables are the walk seam
    itself: Copy `this` (effect pointer, same both sides), operator
    new(0x10), AddMessage(handler, node-or-NULL, FALSE).  The list nodes
    (next+0 / prev+4 / value+8, MFC shape both sides) are planted at the
    same deep-stack addresses.  Evaluation-order codegen drift inside the
    one new-expression `new CMessageAddEffect(effect->Copy(), ...)`: the
    exe (VC6) evaluates the ctor argument FIRST (Copy 0x55AC4A, then
    operator new 0x55AC51), ours (modern MSVC, [expr.new] sequencing)
    allocates FIRST (operator new 0x86D5C1) and calls Copy after,
    NULL-guarded (`je 0x86d5f9` at 0x86D5D5) -- both conforming orders;
    the only semantic difference is the undrivable NULL-malloc arm
    (waiver 10: the exe has already run Copy when it sees NULL, ours
    skips Copy).  The operator-new stub is inline_ok=True so both
    sides' compared call sequences reduce to the shared seams
    (gs, got, gp, iti, copy, am(, am), rs) -- the AddMessage count and
    order carry the walk shape; Copy itself stays compared (same
    position both sides).
4.  vtable dispatch: GetObjectType (slot 1) and GetPos (slot 7) run
    through a planted per-side vtable blob at the sprite (c431140
    doctrine; the exe's slots point at the dead-code pockets 0x431231 /
    0x431238 inside 0x431140's never-executed middle -- the same pockets
    c431140 hooks, ours' at the real methods); CGameEffect::Copy (slot 1)
    through a per-side blob at each effect (exe pocket 0x431233, ours the
    real method).  The Copy() result blob is mapped scratch, stored at
    node+0xC but never dereferenced.
5.  Type seam: both sides compare an image-initialized byte static --
    exe [0x84C507] (byte 0x31 in the image), ours
    ?TYPE_SPRITE@CGameObject@@2EB (byte 0x31, pefile-verified in
    c515210) -- the same constant both sides, nothing planted.  The miss
    set drives type 0x34.
6.  GetShare / ReleaseShare seam: raw VC6 thiscall orders
    [this, id, ta, &ppObj, -1] -> nargs 4, pop 16 and
    [this, id, ta, -1] -> nargs 3, pop 12; ta masked 0xFF both sides
    (the exe's mov cl re-derive vs ours' movzx produce the same byte);
    &ppObj masked 0 (the exe reuses a saved-register slot in its own
    frame, ours a [ebp-0x10] local) with the sprite delivered via
    'writes' to caller stack slot 2.  NO retry loop in this row (single
    GetShare); the fail arm exits WITHOUT ReleaseShare on both sides
    (exe 0x55ABB7 `jne 0x55acb8`, ours 0x86D576 `jne 0x86d656`).  ours
    initializes its ppObj local to 0 before the call, the exe's slot
    holds entry garbage -- the stub overwrites it before either side
    reads it.
7.  Status-byte seam: exe 0x85186C (SUCCESS) / 0x851873 (THREAD_ASYNCH),
    ours' map-resolved equivalents; planted 0/0 per side every build.  No
    SHARED/DENIED statics are read by this function.
8.  FeedBackImmuneToResource seam: cdecl, both callers clean their own 8
    bytes (exe `add esp,8` at 0x55AC06, ours at 0x86D62D) so the stub
    pops 0; arg0 (sprite) compares for real, arg1 (&m_sourceRes: exe
    owner+0x18A frozen, ours owner+0x1AC live) masked 0 -- the callee is
    stubbed at the boundary (its own ported function, own coverage) and
    the resource content is never read by DeliverStrike.
9.  ours' SEH frame: ours wraps the body in try/except (handler
    0xC34F64, cookie read [0xEB0600], fs:[0] link) -- every write it
    makes is 'stack'/'tib'-region and drops; the exe has a bare prologue.
    No faulting access is driven, so the handler never fires.
10. NULL-malloc arm undriven: the operator-new stub always succeeds, so
    the allocation-failure arm is not drivable; listing-verified
    identical on both sides (exe 0x55AC77 `xor eax,eax` still enqueues
    AddMessage(NULL, FALSE), ours 0x86D5F9 `xor esi,esi` the same).

Undriven: nothing else reachable is left out -- success with one and two
effects, the empty list (NULL head skips the walk), the immune arm
(feedback, no walk), the type miss (no GetPos/immune/walk, release kept),
and the share fail (no release) are all driven.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch exe-55ab80.txt)
EXE_ID = 0x5C           # CGameObject::m_id
EXE_HEAD = 0x82         # CProjectile::m_effectList head
EXE_SRCRES = 0x18A      # &owner->m_sourceRes
EXE_CHITIN_GAME = 0x1C54
EXE_HANDLER = 0x4980    # exe's inlined GetMessageHandler offset
EXE_ARRAY_OFF = 0x372C

CASE = {
    'name': 'IcewindCProjectileTargetMap::DeliverStrike',
    'short': 'DeliverStrike shares the target, copies the owner effects '
             'into CMessageAddEffect messages (immune targets get the '
             'resource feedback instead) and releases the share',
    'exe': 0x55AB80,
    'ours': ('map', '?DeliverStrike@IcewindCProjectileTargetMap@@AAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileTargetMap',
    'this_size': 0x34,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        # vtable slots 1 / 7: the exe's slots point into the dead-code
        # pockets inside 0x431140 (never executed by this row), ours' at
        # the real functions (waiver 4)
        'got_orig': 0x431231,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'gp_orig': 0x431238,
        'gp_ours': ('map', '?GetPos@CGameObject@@UAEAAVCPoint@@XZ'),
        'iti_orig': 0x536FC0,
        'iti_ours': ('map', '?IsTargetImmune@CProjectile@@QAEHPAVCGameSprite@@@Z'),
        'fb_orig': 0x4C4330,
        'fb_ours': ('map', '?FeedBackImmuneToResource@CGameEffect@@SAXPAVCGameSprite@@ABVCResRef@@@Z'),
        'copy_orig': 0x431233,
        'copy_ours': ('map', '?Copy@CGameEffect@@UAEPAV1@XZ'),
        'nw_orig': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'am_orig': 0x4F7500,
        'am_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STACK_LO
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic BLK blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)      # only [this+4] (owner) is read
    owner = blk_alloc(0x1C0)    # ids 0x5C/0x64, head 0x82/0x8C, srcRes
    game = blk_alloc(0x10)      # address-computed only on both sides
    padb = blk_alloc(0x100)     # parks ours' shifted chitin pointer
    chb = blk_alloc(0x2000)     # chitin base, spans chb+0x1C54 (waiver 1)
    pt = blk_alloc(0x8)         # GetPos() CPoint, derefed for real
    vt = blk_alloc(0x20)        # sprite vtable, slots 1 and 7
    vt_eff = blk_alloc(0x10)    # effect vtable, slot 1
    copyret = blk_alloc(0x10)   # Copy() result, stored never derefed
    b_tid = blk_alloc(4)        # targetId (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('tid', b_tid, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        id_rel = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        head_rel = layout.nested_offset(
            pdb, 'CProjectile', ('m_effectList', 'm_pNodeHead'))
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        hand_rel = \
            layout.our_offsets(pdb, 'CBaldurChitin')['m_cMessageHandler'][0]
        # ours' chitin pointer sits DELTA below the shared base so both
        # AddMessage receivers land on chb+EXE_HANDLER (waiver 1)
        chitin_addr = chb - (hand_rel - EXE_HANDLER)
    else:
        id_rel = EXE_ID
        head_rel = EXE_HEAD
        ch_game = EXE_CHITIN_GAME
        game_pad = 0
        chitin_addr = chb       # exe pins the shared base, no layout needed

    # message payload: target id (the compared GetShare/ReleaseShare arg)
    m.uc.mem_write(b_tid, pack('<I', inp['tid']))

    # chitin -> game chain: exe derefs chitin+0x1C54 at the shared base,
    # ours chitin'+m_pObjectGame below it; both slots planted (waiver 1)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin_addr))
    if side == 'ours':
        m.uc.mem_write(chitin_addr + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    # status byte constants (waiver 7)
    for nm, val in (('suc', 0), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    # deep-stack fixture addresses (waivers 2/3): far below the live
    # frames at ESP0, so every write they take drops from the compare
    SPRITE = STACK_LO + 0x40000     # span 0x5400 (m_posOld +0x5366)
    NODE = STACK_LO + 0x3F800       # the new'd CMessageAddEffect node(s)
    E1 = STACK_LO + 0x3F000         # the effects in the owner's list
    E2 = STACK_LO + 0x3F010

    # sprite: vtable (slots 1 and 7) + id at both offset pairs
    m.uc.mem_write(vt + 0x04, pack('<I', addrs['got_' + side]))
    m.uc.mem_write(vt + 0x1C, pack('<I', addrs['gp_' + side]))
    m.uc.mem_write(SPRITE, pack('<I', vt))
    m.uc.mem_write(SPRITE + 0x5C, pack('<I', 0x3001))
    m.uc.mem_write(SPRITE + id_rel, pack('<I', 0x3001))

    # owner: [this+4], id at both offset pairs, effect-list head at both
    # offset pairs; effects carry the per-side Copy vtable (slot 1)
    m.uc.mem_write(this + 4, pack('<I', owner))
    m.uc.mem_write(owner + 0x5C, pack('<I', 0x3002))
    m.uc.mem_write(owner + id_rel, pack('<I', 0x3002))
    m.uc.mem_write(vt_eff + 0x04, pack('<I', addrs['copy_' + side]))
    m.uc.mem_write(E1, pack('<I', vt_eff))
    m.uc.mem_write(E2, pack('<I', vt_eff))
    n = inp['n']
    if n:
        node1, node2 = NODE, NODE + 0x10
        m.uc.mem_write(node1, pack('<3I', node2 if n > 1 else 0, 0, E1))
        if n > 1:
            m.uc.mem_write(node2, pack('<3I', 0, node1, E2))
        m.uc.mem_write(owner + EXE_HEAD, pack('<I', node1))
        m.uc.mem_write(owner + head_rel, pack('<I', node1))

    # GetPos() result, derefed for real by both sides (waiver 2)
    m.uc.mem_write(pt, pack('<2I', 0x2A0, 0x2B1))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: masked 0xFF both sides; &ppObj: caller frame slot
          # differs, sprite delivered via writes (slot 2 = stack index 2)
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [SPRITE])], 'ret': 0}}
    if inp['gd'] != 'ok':
        gs['rets'] = list(inp['gd'])
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                # `this` = the sprite, same address both sides (waiver 2);
                # the return byte is the compared observable
                'arg_masks': [None],
                'default': {'ret': inp['typ']}})

    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': addrs['gp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                # CPoint& reference return -> shared blob both sides deref
                'default': {'ret': pt}})

    m.add_stub({'name': 'CProjectile::IsTargetImmune', 'kind': 'code',
                'addr': addrs['iti_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # this = owner, arg = sprite -- identical both sides
                'arg_masks': [None, None],
                'default': {'ret': inp['immune']}})

    m.add_stub({'name': 'CGameEffect::FeedBackImmuneToResource',
                'kind': 'code',
                'addr': addrs['fb_' + side], 'conv': 'cdecl',
                # both callers `add esp,8` themselves (waiver 8)
                'nargs': 2, 'pop': 0,
                # &m_sourceRes differs per side (0x18A vs 0x1AC), masked
                'arg_masks': [None, 0],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': addrs['copy_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                # `this` = the effect, same address both sides
                'arg_masks': [None],
                'default': {'ret': copyret}})

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                # both callers `add esp,4` themselves (waiver 3);
                # inline_ok: the allocator's position inside the
                # new-expression is compiler codegen drift (waiver 3),
                # dropped from both compared sequences
                'inline_ok': True,
                'nargs': 1, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': NODE}})

    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['am_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # `this` = the handler, one shared address via the chitin
                # shift (waiver 1); msg = the new node (or NULL), same
                # address both sides
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    return m


W = dict(tid=0x2001, gd='ok', typ=0x31, immune=0, n=1)

SETS = {
    # straight SUCCESS + one effect: GetShare, GetObjectType, GetPos,
    # IsTargetImmune, Copy, operator new, AddMessage, ReleaseShare
    'ok': dict(W),
    # immune target: feedback arm, no walk, ReleaseShare kept
    'immune': dict(W, immune=1),
    # non-sprite type: no GetPos / immune / walk, ReleaseShare kept
    'not-sprite': dict(W, typ=0x34),
    # fail code 2: exit without ReleaseShare (no retry loop in this row)
    'share-fail': dict(W, gd=[2]),
    # NULL effect-list head: walk skipped, ReleaseShare kept
    'empty': dict(W, n=0),
    # two effects: two Copy / new / AddMessage
    'two': dict(W, n=2),
}
