"""0x5765F0 CProjectileArea8507C8::ApplyToTargets(std::list<LONG>&)
(evidence docs/evidence/5765F0.md; scratch listings
/tmp/{exe,ours}-5765f0.txt, all addresses listing-verified).

Shape (both sides, arm-for-arm identical): entry GetShare(this->
m_sourceId, ta, &ppOwner, -1); status != SUCCESS -> re-derive the
chitin chain and ReleaseShare(m_sourceId), done.  Owner GetObjectType
()!=TYPE_SPRITE -> same release-and-done.  Else walk the shared list:
per node GetShare(node->id, ta, &ppObj, -1) -- exe writes ppObj2 over
the list& ARGUMENT slot (lea ecx,[esp+0x18]), ours over [ebp+8], the
same pushed-arg slot -> symmetric 'arg:lid' tuples; ppOwner lives in
an exe saved-ECX push slot / ours [ebp-4] local, both 'stack'.  Fail
status -> bail WITHOUT releasing.  GetObjectType()!=TYPE_SPRITE ->
ReleaseShare(node->id), advance.  Else the allegiance gate sub_5852A0
(ppObj2, ppOwner) == 1 -> apply: virtual [this]->CreateSecondary
(slot +0x98) with node->id, then ReleaseShare(node->id), and the
apply EXITS the loop (single strike); gate != 1 -> release + advance.
Empty list -> epilogue with no release (the owner's share stays).

Everything except the two status statics is REAL code on both sides:
the gate sub_5852A0 (exe 0x5852A0 / ours 0x871320 via ILT 0x410F87)
runs for real -- it calls GetAIType (vtable slot 4, +0x10) on both
sprites, reads the allegiance byte at [&ret+4], and returns TRUE iff
(va<=A && vb>=B) || (va>=B && vb<=A) against the planted cutoff
statics A=[EA_GOODCUTOFF] B=[EA_EVILCUTOFF] (exe 0x847C3B/0x847C42,
ours 0xC47AC7/0xC47ACE).  Only GetShare/ReleaseShare (real addresses,
ours via its 1-instruction ILT thunks), the per-sprite GetObjectType/
GetAIType stubs (STUB_PAGE pockets, planted vtable slots, identical
addresses both sides) and the CreateSecondary apply stub are scripted.

Fixture: this carries the owner vtable ([this]->+0x98) and
m_sourceId = 0x4001 planted at each side's own offset (exe literal
0x72 = src/CProjectile.h:42 m_sourceId; ours live PDB offset, waiver
1).  NSPR = 4 sprite blobs with per-sprite vtables; per-sprite SEPARATE
GetObjectType/GetAIType stubs with fixed default returns make the
scripting order-independent (the gate's chain-2 path re-calls
GetAIType(a) before (b)).  One shared std::list<LONG>: VC6 sentinel
circular nodes {_Next@0,_Prev@4,value@8} identical to ours' node
shape; the list OBJECT differs (exe _Head @LISTB+4, ours _Myhead
@LISTB+0 -- waiver 2), both slots planted to the sentinel.  GetShare
scripts (code, sprite) pairs: 'rets' carries the status codes,
'rets_writes' delivers the sprite pointer to the &ppObj slot (stack
index 2), exhausted per call -- entry call delivers the owner
('s1'), loop calls deliver per set.  Chitin chain per side:
exe [0x8CF6DC]->[+0x1C54] then game+0x372C receivers; ours
g_pBaldurChitin -> GetObjectGame ([chitin+m_pObjectGame]) ->
GetObjectArray (game+m_cObjectArray) with game_pad =
0x372C - live m_cObjectArray so both sides land on the same
computed-never-dereferenced receiver (c405A10 doctrine).

Waivers: (1) m_sourceId exe literal 0x72 vs ours live 0x7C (+0xA,
the family shift) -- same member, planted per side; (2) VC6
std::list head slot +4 vs ours +0, shared nodes; (3) the loop's
TYPE_SPRITE compare is an exe IMMEDIATE 0x31 vs ours' static
[0xC56483] -- both images already hold 0x31, nothing planted; (4)
status/gate statics planted per side (suc=0, ta=0, A=0x10, B=0x50;
runtime-initialized in the real images); (5) ppObj1 slot exe
saved-ECX push vs ours [ebp-4] local -- machine 'stack' region,
dropped; (6) ours reaches gs/rs through ILT thunks the exe lacks.

SETS cover: happy path with gate TRUE via chain 1; TRUE via chain 2
(swapped allegiances); gate FALSE (release + advance, no apply, no
CreateSecondary); two-node double apply (apply exits the loop each
time); mixed node (apply on node 1, allegiance-miss release on
node 2); entry GetShare deny (release of m_sourceId only); entry
type miss (owner not a sprite); empty list (no release at all);
loop GetShare deny (bail without release); loop type miss (release
of the node id, advance, clean end).

Second read (whole listing 0x5765F0-0x576770 against
src/CProjectile.cpp:4715: same, call for call, branch for branch): no
set above walks past the first node (an apply exits the loop), so the
'walk*' sets go round two and three -- gate FALSE, FALSE, TRUE (two
plain releases, then CreateSecondary on the third id); FALSE on all
three (clean end, the owner's share stays); chain 2 on the third node;
a type miss then an apply; GetShare denied on the third node after two
releases (the bail releases nothing more).

NOT TESTED: the bodies of GetShare / ReleaseShare / CreateSecondary /
GetObjectType / GetAIType (stubs; statuses, sprite pointers and types
are scripted per call); more than three nodes; the gate's own edges
(sub_5852A0 has its own case, c5852a0.py).
"""

import struct
from pathlib import Path

# exe-side frozen literals (listing-verified; evidence 5765F0.md)
EXE_ID = 0x72            # CProjectile::m_sourceId (src/CProjectile.h:42)
EXE_CHITIN_GAME = 0x1C54  # CBaldurChitin::m_pObjectGame exe offset
EXE_ARRAY_OFF = 0x372C    # CInfGame::m_cObjectArray exe offset

# STUB_PAGE pockets, identical addresses both sides (planted vtables)
OFF_APPLY = 0x100
NSPR = 4                  # sprites: the owner + up to three targets
OFF_GOT = (0x110, 0x114, 0x118, 0x11C)
OFF_GV = (0x120, 0x124, 0x128, 0x12C)

CASE = {
    'name': 'CProjectileArea8507C8::ApplyToTargets',
    'short': 'CProjectileArea8507C8::ApplyToTargets',
    'exe': 0x5765F0,
    'ours': ('map',
             '?ApplyToTargets@CProjectileArea8507C8@@UAEXAAV?$list@HV?$'
             'allocator@H@std@@@std@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map',
                    '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'ga_orig': 0x847C3B,
        'ga_ours': ('map', '?EA_GOODCUTOFF@CAIObjectType@@2EB'),
        'gb_orig': 0x847C42,
        'gb_ours': ('map', '?EA_EVILCUTOFF@CAIObjectType@@2EB'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vt_this = blk_alloc(0x100)
    vts = [blk_alloc(0x40) for _ in range(NSPR)]
    sprs = [blk_alloc(0x10) for _ in range(NSPR)]
    pays = [blk_alloc(0x10) for _ in range(NSPR)]
    listb = blk_alloc(0x10)
    sent = blk_alloc(0xC)
    n = inp['n']
    nodes = [blk_alloc(0xC) for _ in range(n)]
    game = blk_alloc(0x10)
    chb = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('lid', listb, 4, 'ref')])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        id_rel = layout.our_offsets(pdb, 'CProjectile')['m_sourceId'][0]
        ch_game = \
            layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        id_rel = EXE_ID
        ch_game = EXE_CHITIN_GAME
        game_pad = 0

    # owner vtable: [this] -> slot 38 (+0x98) CreateSecondary;
    # per-sprite vtables: slot 1 (+4) GetObjectType, slot 4 (+0x10)
    # GetAIType; sprite blobs point at their vtables; allegiance
    # payload bytes at [pay+4]
    m.uc.mem_write(this, pack('<I', vt_this))
    m.uc.mem_write(vt_this + 0x98, pack('<I', STUB_PAGE + OFF_APPLY))
    for i in range(NSPR):
        m.uc.mem_write(vts[i] + 0x04, pack('<I', STUB_PAGE + OFF_GOT[i]))
        m.uc.mem_write(vts[i] + 0x10, pack('<I', STUB_PAGE + OFF_GV[i]))
        m.uc.mem_write(sprs[i], pack('<I', vts[i]))
        m.uc.mem_write(pays[i] + 4, bytes([inp['ea%d' % (i + 1)]]))

    # the owner id the entry call shares (waiver 1: per-side offsets)
    m.uc.mem_write(this + id_rel, pack('<I', inp['oid']))

    # the shared std::list<LONG>: circular sentinel + value nodes,
    # identical node shape both sides; head slot differs (waiver 2)
    for i, nd in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < n else sent
        prv = nodes[i - 1] if i else sent
        m.uc.mem_write(nd, pack('<IIi', nxt, prv, inp['ids'][i]))
    m.uc.mem_write(sent, pack('<IIi',
                              nodes[0] if n else sent,
                              nodes[-1] if n else sent, 0))
    m.uc.mem_write(listb + 0, pack('<I', sent))   # ours _Myhead
    m.uc.mem_write(listb + 4, pack('<I', sent))   # exe VC6 _Head

    # chitin -> game chain (waiver 4 notes); both sides end at the
    # same computed-never-dereferenced game+0x372C receiver
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chb))
    if side == 'ours':
        m.uc.mem_write(chb + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    # planted status/gate statics, identical per side (waiver 4)
    for nm, val in (('suc', 0), ('ta', 0), ('ga', 0x10), ('gb', 0x50)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    # GetShare: scripted (code, sprite) pairs; the sprite pointer is
    # delivered to the &ppObj slot (stack index 2), the slot's own
    # address is masked to 0 (caller frame slots differ per side)
    key2spr = {'s%d' % (i + 1): sprs[i] for i in range(NSPR)}
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': [c for c, k in inp['sq']],
                'rets_writes': [[(2, [key2spr[k]])] if k else []
                                for c, k in inp['sq']]})

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    for i in range(NSPR):
        m.add_stub({'name': 'CGameObject::GetObjectType[%d]' % (i + 1),
                    'kind': 'code', 'addr': STUB_PAGE + OFF_GOT[i],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None],
                    'default': {'ret': inp['typ%d' % (i + 1)]}})
        m.add_stub({'name': 'CGameObject::GetAIType[%d]' % (i + 1),
                    'kind': 'code', 'addr': STUB_PAGE + OFF_GV[i],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None],
                    'default': {'ret': pays[i]}})

    m.add_stub({'name': 'CProjectileArea::CreateSecondary', 'kind': 'code',
                'addr': STUB_PAGE + OFF_APPLY, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {}})
    return m


W = dict(n=1, ids=(0x4002,), oid=0x4001,
         sq=((0, 's1'), (0, 's2')),
         typ1=0x31, typ2=0x31, typ3=0x31, typ4=0x31,
         ea1=0x60, ea2=8, ea3=0x30, ea4=0x30)

SETS = {
    # happy path: allegiance gate TRUE via chain 1 (target good vs
    # owner evil), CreateSecondary(node id) then ReleaseShare, exit
    'ok': dict(W),
    # gate TRUE via chain 2 (target evil vs owner good); the gate
    # re-calls GetAIType(a) then (b) -- per-sprite defaults absorb it
    'gate-chain2': dict(W, ea2=0x60, ea1=8),
    # both allegiances inside neither window: gate FALSE -> plain
    # release + advance, NO CreateSecondary
    'gate-false': dict(W, ea2=0x30, ea1=0x30),
    # two nodes, both applied (each apply exits its iteration)
    'two-apply': dict(W, n=2, ids=(0x4002, 0x4003),
                      sq=((0, 's1'), (0, 's2'), (0, 's2'))),
    # node 1 applies, node 2 is allegiance-missed -> released, clean end
    'mixed': dict(W, n=2, ids=(0x4002, 0x4003),
                  sq=((0, 's1'), (0, 's2'), (0, 's3'))),
    # entry share denied: ReleaseShare(m_sourceId) only, list untouched
    'entry-fail': dict(W, sq=((2, None),)),
    # owner is not a sprite: same release-and-done
    'entry-typmiss': dict(W, typ1=0x34, sq=((0, 's1'),)),
    # empty list: epilogue with NO release of the owner share
    'empty': dict(W, n=0, ids=(), sq=((0, 's1'),)),
    # loop share denied: bail WITHOUT releasing, nothing else
    'loop-fail': dict(W, sq=((0, 's1'), (2, None))),
    # node target not a sprite: ReleaseShare(node id), advance, end
    'loop-typmiss': dict(W, typ2=0x34, sq=((0, 's1'), (0, 's2'))),
    # --- second read: the loop walked past its first node in no set
    # above (an apply exits it), so these go round two and three ---
    # three nodes, the gate FALSE on the first two and TRUE on the third:
    # two plain releases, then CreateSecondary on the third id
    'walk3-false-false-true': dict(W, n=3, ids=(0x4002, 0x4003, 0x4004),
                                   sq=((0, 's1'), (0, 's2'), (0, 's3'),
                                       (0, 's4')),
                                   ea2=0x30, ea3=0x30, ea4=8),
    # three nodes, the gate FALSE on all of them: three releases and the
    # clean end, which leaves the owner share alone
    'walk3-all-false': dict(W, n=3, ids=(0x4002, 0x4003, 0x4004),
                            sq=((0, 's1'), (0, 's2'), (0, 's3'), (0, 's4')),
                            ea2=0x30, ea3=0x30, ea4=0x30),
    # chain 2 on the third node (owner good, third target evil)
    'walk3-chain2-third': dict(W, n=3, ids=(0x4002, 0x4003, 0x4004),
                               sq=((0, 's1'), (0, 's2'), (0, 's3'),
                                   (0, 's4')),
                               ea1=8, ea4=0x60),
    # node 1 is not a sprite (released), node 2 applies
    'walk2-typmiss-then-apply': dict(W, n=2, ids=(0x4002, 0x4003),
                                     sq=((0, 's1'), (0, 's2'), (0, 's3')),
                                     typ2=0x34, ea3=8),
    # two releases, then the third GetShare is denied: the bail without
    # a release of it or of the owner
    'walk3-fail-third': dict(W, n=3, ids=(0x4002, 0x4003, 0x4004),
                             sq=((0, 's1'), (0, 's2'), (0, 's3'),
                                 (2, None)),
                             ea2=0x30, ea3=0x30),
}
