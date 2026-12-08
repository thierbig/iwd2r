"""0x46E130 CGameArea::ApplyEffectToSprites(pEffect&, bNotParty,
bMatchSpecific, nSpecific, pExclude) -- the effect-broadcast filter walk
(exe 0x46E130, ret 0x14; ours CGameArea.cpp:1849, post-fix build; evidence
docs/evidence/46e130.md).

Shape, verified instruction-by-instruction against both listings
(/tmp/task97-nsb9h/exe-46e130.txt and ours-528750.txt): walks m_lVertSort
(exe [this+0x996]) over NULL-terminated {+0 next, +8 id} nodes,
GetShare(id, THREAD_ASYNCH, &ppObj, INFINITE) on [this+0x234]+inline
add ecx,0x372c (ours real GetObjectArray with the same folded receiver --
GAME_SHIFT seed), SHARED/DENIED do-while retry, SUCCESS-gated
(share-fail continues WITHOUT a release), GetObjectType (+4) ==
TYPE_SPRITE 0x31 gates the dead check (exe reads byte [spr+0x838]
DIRECTLY; ours runs real GetBaseStats -> &m_baseStats then compares CCFH
field_294 at our own live offset; 0x5A4 + 0x294 = 0x838 reconciles the
exe side), and the FINDING of this row: the exe RELEASES THE VALIDATION
SHARE at 0x46e1c8 right after the dead check and takes a FRESH share per
filter (party, specific, exclude -- each with its own share-fail
continue-without-release arm); our pre-fix port held the one share
across all filters (fixed at CGameArea.cpp with unit test, commit
dda1ac213).  Party filter: bNotParty && GetCharacterPortraitNum(nId) !=
-1 (SHORT 0xffff compare) && m_gameSave.field_1AC != 0 (exe [game+0x43d8]
-- 0x422C + 0x1AC) then a SECOND GetShare; SP == 0 (dword
[chitin+0x96e] test) or m_idLocalPlayer == pObject->m_remotePlayerID
(exe [chitin+0x104c] vs [spr+0x62]) -> release + continue, otherwise
release + fall through.  Specific filter: THIRD GetShare;
GetAIType (+0x10) returns a POINTER to the embedded CAIObjectType and
the exe compares its payload BYTE at +0x13 with nSpecific (ours reads
its own live CAIObjectType::m_nSpecific offset off the same returned
pointer -- the fixture plants both bytes with the same value); mismatch
-> release + continue.  Exclude filter: FOURTH GetShare; plain pointer
compare pExclude == pObject -> release + continue.  Tail:
CMessageAddEffect(pEffect->Copy(), nId, nId) -- exe vtable-calls
pEffect->Copy (+4) then inlines the ctor stores {[0]=0x8487cc, +4/+8 =
nId, +0xc = the copy} into one 0x10 operator-new block (0x7fc95b,
NULL-arm skips the stores); ours calls the real ctor (vptr_norm
normalizes the divergent ctor vtable write; field stores converge) --
then AddMessage(pMessage, FALSE) on [g_pbaldur_chitin+0x4980].  Shared
release tails; loop on next.

Harness: GetShare/ReleaseShare/GetCharacterPortraitNum/AddMessage and
operator new are stubbed per side on the real entries; GetObjectType/
GetAIType are per-sprite fake-vtable pocket stubs at STUB_PAGE (both
sides dispatch the same +4/+0x10 slots); Copy is a pocket stub off the
arg pEffect's fake vtable (returns a fixed block address both sides).
GetObjectArray and GetBaseStats run REAL on ours (real calls are not
recorded).  ours' GetMessageHandler runs REAL (header-inline getter
reading [g_pbaldur_chitin+m_cMessageHandler]) so AddMessage's receiver
is masked (arg 0) as is GetCharacterPortraitNum's (exe receiver =
[chitin+0x1c54] = game, ours = the GAME_SHIFT-folded m_pGame seed).
Sprite objects live at fixed HEAP offsets (0x11040000 stride 0x5100,
planted after Machine.__init__ so they never enter the diff snapshots);
the game and chitin blobs live in AUX (never replayed/compared) --
BLK stays ~0x1d00 of the 0x8000 assert budget.  Per-side seeds absorb
the layout divergences: m_pGame exe +0x234 vs ours (layout), walk head
exe +0x996 vs ours m_lVertSort+4 (layout), dead flag exe [spr+0x838]
vs ours m_baseStats + CCFH field_294 (layout, nested), remote id exe
[spr+0x62] vs ours (layout), object-array base exe inline +0x372c vs
ours real GetObjectArray on m_cObjectArray (layout, GAME_SHIFT folded
into ours' m_pGame seed), arena exe [game+0x43d8] vs ours
m_gameSave.field_1AC (layout, per-side plants of the same value),
cNetwork exe +0x96e/+0x104c vs ours nested offsets (layout),
m_cMessageHandler exe +0x4980 vs ours (layout), AI payload byte exe
+0x13 vs ours (layout).  arg_masks: GetShare/ReleaseShare flag args
0xFF (BYTE read from each side's own image), AddMessage receiver and
GetCharacterPortraitNum receiver 0 (see above).  Statics SUCCESS=0,
SHARED=4, DENIED=5, THREAD_ASYNCH=1, TYPE_SPRITE=0x31 planted to BOTH
sides' addresses with identical values (the retry set drives the
do-while through SHARED and DENIED).  The exe's message new is stubbed
bump_new like ours', so no exe free list is planted (AddMessage itself
is stubbed -- nothing appends a list node on either side).

UNDROIVABLE, excluded: the operator-new NULL arm (bump_new never
returns NULL; both sides' NULL arms are the same skip-the-stores MSVC
pattern).  Neither listing carries a UTIL_ASSERT arm.  No divergence is
stepped around.

MEASURED (oracle emu, 2026-12-08): see docs/evidence/46e130.md.
"""

import struct

CASE = {
    'name': 'CGameArea::ApplyEffectToSprites',
    'short': 'CGameArea::ApplyEffectToSprites',
    'exe': 0x46E130,
    'ours': ('map',
             '?ApplyEffectToSprites@CGameArea@@QAEXPAVCGameEffect@@'
             'HHEPAVCGameObject@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0x1000,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,   # the CMessageAddEffect ctor writes a divergent
                         # vtable into the same 0x10 bump block
    'strings': [],
    'extra': {
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'relshare_orig': 0x599E70,
        'relshare_ours': ('map',
                          '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'portrait_orig': 0x5AF4E0,
        'portrait_ours': ('map',
                          '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shared_orig': 0x851870,
        'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'denied_orig': 0x851871,
        'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'tspr_orig': 0x84C507,
        'tspr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gpbaldur_orig': 0x8CF6DC,
        'gpbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

# exe literals, verified in /tmp/task97-nsb9h/exe-46e130.txt
EXE_M_PGAME = 0x234        # [this+0x234] -> CInfGame*
EXE_VERTSORT = 0x992       # m_lVertSort; head pointer read at +4
EXE_ARRAY_OFF = 0x372C     # inline add ecx,0x372c on m_pGame
EXE_SPR_REMOTE = 0x62      # CGameObject::m_remotePlayerID (exe)
EXE_SPR_DEAD = 0x838       # dead byte, read directly on the sprite
EXE_BSTATS = 0x5A4         # exe embedded stats member
EXE_CCFH_DEAD = 0x294      # exe stats field: 0x5A4 + 0x294 = 0x838
EXE_ARENA = 0x43D8         # game m_gameSave.field_1AC abs (0x422C + 0x1AC)
EXE_G_GAME_MEMBER = 0x1C54 # [chitin+0x1c54] = g_pBaldurChitin->m_pObjectGame
EXE_NET_SP = 0x96E         # chitin cNetwork.m_nServiceProvider (dword read)
EXE_NET_LOCAL = 0x104C     # chitin cNetwork.m_idLocalPlayer
EXE_MHANDLER = 0x4980      # chitin m_cMessageHandler (AddMessage receiver)
EXE_AI_SPEC = 0x13         # CAIObjectType::m_nSpecific payload byte
EXE_CHITIN_SZ = 0x4A00     # blob must cover +0x4980..+0x4984
EXE_GAME_SZ = 0x4B60       # blob must cover +0x43d8..+0x43dc
TYPE_SPRITE = 0x31

# ours' m_pGame seed folds the object-array offset: the exe hands
# game+0x372C to GetShare via `add ecx,0x372c`, ours via real
# GetObjectArray (lea ecx,[game + off(m_cObjectArray)]), so ours' seed is
# game + (0x372C - live offset).  Never a literal on the ours side.
GAME_SHIFT = EXE_ARRAY_OFF

# sprite objects on the heap, above any bump traffic (ours' bumps stay
# under 0x11001080: one 0x10-byte message block per queued message)
HEAP_SPRITES = 0x11040000
SPR_STRIDE = 0x5100

# fake vtable pockets at STUB_PAGE: per sprite i, slots 4i..4i+1 =
# GetObjectType +4 / GetAIType +0x10; slot 12 = the pEffect->Copy pocket
# (each sprite gets its own AI payload block so the per-sprite 'spec'
# config rides the pocket default).
VT_BASE = 0x800
VT_STRIDE = 0x10
COPY_SLOT = 12

IDS = (0x4002, 0x4003, 0x4004)


def _cfgs(inp):
    """Per-sprite config dicts with defaults, padded to three."""
    planted = inp.get('sprites', [])
    out = []
    for i in range(3):
        cfg = planted[i] if i < len(planted) else {}
        out.append({
            'dead': cfg.get('dead', 0),
            'typ': cfg.get('typ', TYPE_SPRITE),
            'remote': cfg.get('remote', 0x1111),
            'spec': cfg.get('spec', 0x99),
        })
    return out


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, HEAP_LO, HEAP_SZ, STUB_PAGE,
                         Machine, blk_alloc)
    from g2 import AUX_LO, AUX_SZ, AUX_PTR, aux_alloc

    if side == 'ours':
        import layout
        from pathlib import Path

        pdb = Path(pe.path).with_suffix('.pdb')
        o_area = layout.our_offsets(pdb, 'CGameArea')
        o_cobj = layout.our_offsets(pdb, 'CGameObject')
        o_cinf = layout.our_offsets(pdb, 'CInfGame')
        o_csave = layout.our_offsets(pdb, 'CGameSave')
        o_spr = layout.our_offsets(pdb, 'CGameSprite')
        o_ccfh = layout.our_offsets(pdb, 'CCreatureFileHeader')
        o_net = layout.our_offsets(pdb, 'CNetwork')
        o_baldur = layout.our_offsets(pdb, 'CBaldurChitin')
        o_ai = layout.our_offsets(pdb, 'CAIObjectType')
        off_mpgame = o_area['m_pGame'][0]
        off_head = o_area['m_lVertSort'][0] + 4
        off_remote = o_cobj['m_remotePlayerID'][0]
        off_bstats = layout.nested_offset(pdb, 'CGameSprite',
                                          ('m_baseStats',))
        off_ccfh_dead = o_ccfh['field_294'][0]
        off_objarray = o_cinf['m_cObjectArray'][0]
        off_arena = o_cinf['m_gameSave'][0] + o_csave['field_1AC'][0]
        off_net = layout.nested_offset(pdb, 'CChitin', ('cNetwork',))
        off_sp = off_net + o_net['m_nServiceProvider'][0]
        off_local = off_net + o_net['m_idLocalPlayer'][0]
        off_mh = o_baldur['m_cMessageHandler'][0]
        off_ai_spec = o_ai['m_nSpecific'][0]
        # every ours-side plant must land inside its block -- loud if the
        # PDB layout drifts past the fixture's sizes
        assert off_mpgame + 4 <= CASE['this_size']
        assert off_head + 4 <= CASE['this_size']
        assert off_bstats + off_ccfh_dead < SPR_STRIDE
        assert off_remote < SPR_STRIDE
        assert GAME_SHIFT - off_objarray + off_arena + 4 <= EXE_GAME_SZ
        assert max(off_sp, off_local, off_mh) + 4 <= EXE_CHITIN_SZ
        assert off_ai_spec < 0x40
    else:
        off_mpgame, off_head = EXE_M_PGAME, EXE_VERTSORT + 4
        off_remote, off_bstats, off_ccfh_dead = (EXE_SPR_REMOTE, EXE_BSTATS,
                                                 EXE_CCFH_DEAD)
        off_arena, off_sp, off_local = EXE_ARENA, EXE_NET_SP, EXE_NET_LOCAL
        off_mh, off_ai_spec = EXE_MHANDLER, EXE_AI_SPEC

    BLK_PTR[0] = BLK_LO
    AUX_PTR[0] = AUX_LO
    this = blk_alloc(0x1000)
    nodes = [blk_alloc(0xC) for _ in range(3)]   # {+0 next, +8 id}
    pays = [blk_alloc(0x40) for _ in range(3)]   # GetAIType payload blocks
    vtbls = [blk_alloc(0x20) for _ in range(3)]
    evtbl = blk_alloc(0x20)    # the pEffect fake vtable
    copy_ptr = blk_alloc(0x20) # the pEffect->Copy() result (fixed both sides)
    mh = blk_alloc(0x100)      # CMessageHandler object (stubbed receiver)
    ebuf = blk_alloc(0x20)     # pEffect (ref)
    bnp_buf = blk_alloc(4)     # bNotParty (val)
    bms_buf = blk_alloc(4)     # bMatchSpecific (val)
    ns_buf = blk_alloc(4)      # nSpecific (val, BYTE read)
    pe_buf = blk_alloc(4)      # pExclude (val, pointer compare)
    # game + chitin in AUX: read-only plants, never replayed or compared
    game = aux_alloc(EXE_GAME_SZ)
    chitin = aux_alloc(EXE_CHITIN_SZ)

    def vt(slot):
        return STUB_PAGE + VT_BASE + slot * VT_STRIDE

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pEffect', ebuf, 0x20, 'ref'),
                 ('bnp', bnp_buf, 4, 'val'),
                 ('bms', bms_buf, 4, 'val'),
                 ('nspec', ns_buf, 4, 'val'),
                 ('pExclude', pe_buf, 4, 'val')])
    m.uc.mem_map(AUX_LO, AUX_SZ)   # not pre-mapped by Machine (c44ba90)

    spr = [HEAP_SPRITES + i * SPR_STRIDE for i in range(3)]
    assert HEAP_SPRITES + 3 * SPR_STRIDE <= HEAP_LO + HEAP_SZ
    cfgs = _cfgs(inp)

    # --- this block: m_pGame seed + walk head
    game_seed = game + (GAME_SHIFT - off_objarray if side == 'ours' else 0)
    m.set_this(off_mpgame, struct.pack('<I', game_seed))
    m.set_this(off_head, struct.pack('<I',
                                     nodes[0] if inp.get('n', 0) > 0 else 0))

    # --- args
    m.uc.mem_write(ebuf, struct.pack('<I', evtbl))
    m.uc.mem_write(bnp_buf, struct.pack('<I', inp.get('bnp', 0)))
    m.uc.mem_write(bms_buf, struct.pack('<I', inp.get('bms', 0)))
    m.uc.mem_write(ns_buf, struct.pack('<I', inp.get('nspec', 0)))
    excl = inp.get('excl')
    key2spr = {'s1': spr[0], 's2': spr[1], 's3': spr[2]}
    m.uc.mem_write(pe_buf,
                   struct.pack('<I', key2spr[excl] if excl else 0))

    # --- walk nodes: NULL-terminated, id fixed to the node index
    n = inp.get('n', 0)
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < n else 0
        m.uc.mem_write(node, struct.pack('<IIi', nxt, 0, IDS[i]))

    # --- sprites (heap, planted post-init: never in the diff snapshots)
    assert EXE_BSTATS + EXE_CCFH_DEAD == EXE_SPR_DEAD
    for i in range(3):
        cfg = cfgs[i]
        m.uc.mem_write(spr[i], struct.pack('<I', vtbls[i]))
        # dead flag: the stats member is EMBEDDED on both sides -- ours'
        # real GetBaseStats returns &m_baseStats (spr+off_bstats) and the
        # exe inlined the identical read to [spr+0x838]
        m.uc.mem_write(spr[i] + off_bstats + off_ccfh_dead,
                       bytes([cfg['dead']]))
        m.uc.mem_write(spr[i] + off_remote, struct.pack('<I',
                                                        cfg['remote']))
        m.uc.mem_write(vtbls[i] + 0x04, struct.pack('<I', vt(4 * i + 0)))
        m.uc.mem_write(vtbls[i] + 0x10, struct.pack('<I', vt(4 * i + 1)))
        # AI payload: exe compares the BYTE at +0x13, ours at its own
        # live offset -- plant both with the same value
        m.uc.mem_write(pays[i] + EXE_AI_SPEC, bytes([cfg['spec']]))
        m.uc.mem_write(pays[i] + off_ai_spec, bytes([cfg['spec']]))

    # --- pEffect fake vtable: Copy at slot +4 (both sides dispatch +4)
    m.uc.mem_write(evtbl + 0x04, struct.pack('<I', vt(COPY_SLOT)))

    # --- chitin blob (AUX, read-only): object-game member, network
    # fields, message handler; both globals point at the same blob
    m.uc.mem_write(chitin + EXE_G_GAME_MEMBER, struct.pack('<I', game))
    m.uc.mem_write(chitin + off_sp, struct.pack('<I', inp.get('sp', 0)))
    m.uc.mem_write(chitin + off_local,
                   struct.pack('<I', inp.get('localid', 0x2222)))
    m.uc.mem_write(chitin + off_mh, struct.pack('<I', mh))
    m.uc.mem_write(addrs['gpchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gpbaldur_' + side], struct.pack('<I', chitin))

    # --- game blob (AUX, read-only): arena flag at each side's own
    # folded receiver address (ours' m_pGame seed = game + 0x50), same value
    m.uc.mem_write(game_seed + off_arena,
                   struct.pack('<I', inp.get('arena', 0)))

    # --- statics: SUCCESS=0 / SHARED=4 / DENIED=5 / THREAD_ASYNCH=1 /
    # TYPE_SPRITE=0x31, planted to BOTH sides with identical values
    m.uc.mem_write(addrs['suc_' + side], bytes([0]))
    m.uc.mem_write(addrs['shared_' + side], bytes([4]))
    m.uc.mem_write(addrs['denied_' + side], bytes([5]))
    m.uc.mem_write(addrs['ta_' + side], bytes([1]))
    m.uc.mem_write(addrs['tspr_' + side], bytes([TYPE_SPRITE]))

    # --- stubs
    sq = inp.get('sq', ())
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}  # BYTE flag (arg 2)
    if sq:
        gs['rets'] = [rc for rc, _k in sq]
        gs['rets_writes'] = [[(2, [key2spr[k]])] if k else []
                             for _rc, k in sq]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['relshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})  # BYTE flag
    pr = inp.get('portrait')
    ps = {'name': 'CInfGame::GetCharacterPortraitNum', 'kind': 'code',
          'addr': addrs['portrait_' + side], 'conv': 'thiscall',
          'nargs': 1, 'pop': 4, 'default': {'ret': 0xFFFF},
          'arg_masks': [0, None]}  # receiver: exe [chitin+0x1c54] vs ours
                                   # GAME_SHIFT seed
    if pr is not None:
        ps['rets'] = list(pr)
    m.add_stub(ps)
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 1},
                'arg_masks': [0, None, None]})  # receiver: ours runs the
                                                # real inline getter
    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': vt(COPY_SLOT), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': copy_ptr}})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new',
                'ret': 0, 'inline_ok': True})
    for i in range(3):
        m.add_stub({'name': 'CGameObject::GetObjectType s%d' % (i + 1),
                    'kind': 'code', 'addr': vt(4 * i + 0),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': cfgs[i]['typ']}})
        m.add_stub({'name': 'CGameObject::GetAIType s%d' % (i + 1),
                    'kind': 'code', 'addr': vt(4 * i + 1),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': pays[i]}})
    return m


# Per-set inputs.  sq = GetShare results in walk order (0 = SUCCESS hit,
# 2 = miss, 4 = SHARED retry, 5 = DENIED retry; the key names the sprite
# whose pointer is written through &ppObj, None writes nothing);
# portrait = GetCharacterPortraitNum results in call order (0xffff =
# not a party member); sprites[i] overrides per-sprite defaults
# (dead/typ/remote/spec); arena/sp/localid plant the party-gate state;
# excl = the pExclude pointer ('s1'/'s2'/'s3'/None).
SETS = {
    'empty': dict(n=0),
    'share-fail': dict(n=1, sq=((2, None),)),
    'retry': dict(n=1, sq=((4, 's1'), (5, 's1'), (0, 's1'))),
    'non-sprite': dict(n=1, sprites=[dict(typ=0x34)],
                       sq=((0, 's1'),)),
    'hidden': dict(n=1, sprites=[dict(dead=1)], sq=((0, 's1'),)),
    'party-arena-off': dict(n=1, bnp=1, portrait=(5,), arena=0,
                            sq=((0, 's1'),)),
    'party-nonmember': dict(n=1, bnp=1, portrait=(0xFFFF,),
                            sq=((0, 's1'),)),
    'party-remote-owned': dict(n=1, bnp=1, portrait=(5,), arena=1, sp=1,
                               sprites=[dict(remote=0x2222)],
                               sq=((0, 's1'), (0, 's1'))),
    'party-sp-off': dict(n=1, bnp=1, portrait=(5,), arena=1,
                         sq=((0, 's1'), (0, 's1'))),
    'party-other-owner': dict(n=1, bnp=1, portrait=(5,), arena=1, sp=1,
                              sq=((0, 's1'), (0, 's1'))),
    'party-share2-fail': dict(n=1, bnp=1, portrait=(5,), arena=1, sp=1,
                              sq=((0, 's1'), (2, None))),
    'specific-mismatch': dict(n=1, bms=1, nspec=7,
                              sprites=[dict(spec=9)],
                              sq=((0, 's1'), (0, 's1'))),
    'specific-match': dict(n=1, bms=1, nspec=7, sprites=[dict(spec=7)],
                           sq=((0, 's1'), (0, 's1'))),
    'exclude-hit': dict(n=1, excl='s1', sq=((0, 's1'), (0, 's1'))),
    'exclude-miss': dict(n=1, excl='s2', sq=((0, 's1'), (0, 's1'))),
    'exclude-null': dict(n=1, sq=((0, 's1'),)),
    'full-filters': dict(n=1, bnp=1, portrait=(5,), arena=1, sp=1,
                         bms=1, nspec=3, sprites=[dict(spec=3)],
                         excl='s3', sq=((0, 's1'),) * 4),
    'mixed-walk': dict(n=3, sprites=[dict(dead=1), dict(typ=0x34)],
                       sq=((0, 's1'), (0, 's2'), (0, 's3'))),
}
