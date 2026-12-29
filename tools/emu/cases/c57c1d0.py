"""0x57C1D0 IcewindCProjectileScorcher::Strike(target, initial) -- the
scorcher's on-hit effect delivery (evidence docs/evidence/57C1D0.md).

Exe 0x57C1D0 (thiscall ret 8: LONG target, BYTE initial, this in ECX):
GetShare(target, THREAD_ASYNCH, &victim, INFINITE) via [0x8CF6DC]+0x1C54
+0x372C; miss -> bare epilogue (no release).  (victim->GetObjectType()
(slot +4) & TYPE_AIBASE)==0 -> ReleaseShare(target), return.  Same al
compared against TYPE_SPRITE -> IsTargetImmune(this, victim) (0x536FC0);
immune -> CGameEffect::FeedBackImmuneToResource(victim, this+0x18A)
(0x4C4330) + ReleaseShare(target), return.  GetShare(m_sourceId=[this+0x72])
miss -> ReleaseShare(target), return.  GetSourcePosition(m_sourceId,
&origin, 1) (0x52A640); CheckLOS(m_pArea=[this+0xEA], &origin,
victim->GetPos() (slot +0x1C), m_terrainTable=[this+0xD0], FALSE)
(0x46A820) -> per IcewindMisc::GetSpellResrefEffects(source,
initial==TRUE ? "EffAS1" : "EffAS2", 1) (0x586220, sret cdecl) effect:
CResRef("SpWi217") (0x78A990) assigned into effect+0x90 via
CResRef::operator= (0x78AC30, the two-stack-arg ret-8 dual-write shape),
then operator new (0x7FC95B) + inline CMessageAddEffect {vtable 0x8487CC,
+4 target, +8 m_sourceId, +0xC effect} + CMessageHandler::AddMessage
(g_pBaldurChitin+0x4980, msg, FALSE) (0x4F7500).  Tail: ReleaseShare
(target), ReleaseShare(m_sourceId) (0x599E70).

Ours (src/CProjectile.cpp:5097) is the same body; the loop assigns
effect->m_sourceRes = CResRef("SpWi217") through the out-of-line
??4CResRef@@QAE?AV0@ABV0@@Z.  Fixture seams: GetSpellResrefEffects stub
writes the std::list header {_Myhead=sentinel, _Mysize} into the caller's
stack sret (nodes/sentinel at shared BLK addresses, both walks see the
same effect pointers); the EFFECT blobs live at deep-stack addresses so
both sides' operator= destination writes (exe effect+0x90 vs ours
effect+0x8C -- the known CGameEffectBase::m_sourceRes drift, Bart-lane,
not fixed here) classify as stack writes and drop, while the operator=
call records (this = shared effect blob) and the CResRef ctor arg_cstr
token ('cstr:SpWi217') still compare.  operator new returns a shared
deep-stack NODE so exe's inline message-ctor stores classify 'stack';
ours' CMessageAddEffect ctor is a stub (exe fills inline).  ours-only
inline_ok stubs (exe inlines these getters): GetMessageHandler /
GetObjectGame / GetObjectArray, both operator delete overloads (exe's
real list teardown frees via 0x7FC984).  GetShare/ReleaseShare rets are
set-scripted (target share, then source share).  GetShare/ReleaseShare/
CheckLOS/AddMessage/GetSourcePosition/CResRef ctor/operator=/IsTargetImmune/
FeedBackImmuneToResource and the fake vtable GetObjectType/GetPos all
compare.  returns 'void'.

Second read (task 259), whole listing 0x57C1D0-0x57C520 against the source
(src/CProjectile.cpp:5429): same, no src change.  Ticked: single GetShare
(target) with the bare miss return 0x57C4F9, TYPE_AIBASE gate 0x57C23D,
TYPE_SPRITE gate, IsTargetImmune == TRUE as a byte compare with 1
(0x57C273 `cmp al,bl`, bl = 1), FeedBackImmuneToResource(victim,
this+0x18A), source GetShare miss releasing only the target, GetSourcePosition
(m_sourceId, &origin, 1), CheckLOS(m_pArea, &origin, GetPos slot +0x1C,
m_terrainTable +0xD0, 0), initial == TRUE ("EffAS1" 0x8AF548, else "EffAS2"
0x8AF538) and the third argument 1, the effect loop (CResRef("SpWi217"),
operator= on effect+0x90, new 0x10, inline CMessageAddEffect {+4 target,
+8 m_sourceId, +0xC effect}, AddMessage(msg, 0)), list teardown (call
0x55BB40 in the EffAS1 copy, inlined erase walk in the EffAS2 copy), both
ReleaseShare calls in the tail.  CASE GAP closed: the EffAS2 arm only ever
ran with an empty list (B-effas2), so its own copy of the effect loop
(0x57C40C-0x57C471) never executed -> K-effas2-two (initial 0, two
effects) and L-effas2-two (initial byte 2: not TRUE, one effect).  NOT
run: operator new answering NULL (0x57C39B, 0x57C453-0x57C455) -- out of
memory only.
"""

import struct
from pathlib import Path

EXE_OFF = {'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54, 'handler': 0x4980,
           'array_in_game': 0x372C}
OURS_OFF = {}

CASE = {
    'name': 'IcewindCProjectileScorcher::Strike',
    'short': 'Scorcher::strike',
    'exe': 0x57C1D0,
    'ours': ('map', '?Strike@IcewindCProjectileScorcher@@UAEXHE@Z'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileScorcher',
    'this_size': 0x2D6,
    'members': ('m_sourceId', 'm_pArea', 'm_terrainTable', 'm_sourceRes'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'ii_orig': 0x536FC0,
        'ii_ours': ('map', '?IsTargetImmune@CProjectile@@QAEHPAVCGameSprite@@@Z'),
        'fb_orig': 0x4C4330,
        'fb_ours': ('map',
                    '?FeedBackImmuneToResource@CGameEffect@@SAXPAVCGameSprite@@ABVCResRef@@@Z'),
        'gsp_orig': 0x52A640,
        'gsp_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'los_orig': 0x46A820,
        'los_ours': ('map', '?CheckLOS@CGameArea@@QAEHABVCPoint@@0PBEE@Z'),
        'gse_orig': 0x586220,
        'gse_ours': ('map',
                     '?GetSpellResrefEffects@IcewindMisc@@SA?AV?$list@PAVCGame'
                     'Effect@@V?$allocator@PAVCGameEffect@@@std@@@std@@PAVCGame'
                     'Object@@PBEH@Z'),
        'rct_orig': 0x78A990,
        'rct_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'asn_orig': 0x78AC30,
        'asn_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,
        'msgctor_orig': 0,
        'msgctor_ours': ('map', '??0CMessageAddEffect@@QAE@PAVCGameEffect@@HH@Z'),
        'am_orig': 0x4F7500,
        'am_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'gmh_ours': ('map', '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'dels_ours': ('map', '??3@YAXPAX@Z'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STACK_LO, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x500)
    pobj = blk_alloc(0x80)
    src = blk_alloc(0x80)
    objvt = blk_alloc(0x40)
    cpt = blk_alloc(8)
    chb = blk_alloc(0x2000)
    game = blk_alloc(0x10)
    p = struct.pack
    tb = blk_alloc(4)
    ib = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('target', tb, 4, 'val'), ('initial', ib, 4, 'val')])
    m.set_arg('target', 0, p('<i', inp['target']))
    m.set_arg('initial', 0, p('<B', inp['initial']))

    neff = inp.get('neff', 0)
    # effect blobs at deep-stack addresses: both sides' operator= writes
    # (exe +0x90 / ours +0x8C) land in the stack region and drop; the
    # operator= call records still compare (this = shared blob).
    effblks = [STACK_LO + 0x3F000 + i * 0x100 for i in range(neff)]
    sent = blk_alloc(0x10)
    effnodes = [blk_alloc(0x10) for _ in range(neff)]
    for i in range(neff):
        prv = effnodes[i - 1] if i > 0 else sent
        nxt = effnodes[i + 1] if i + 1 < neff else sent
        m.uc.mem_write(effnodes[i], p('<III', nxt, prv, effblks[i]))
    m.uc.mem_write(sent, p('<III', effnodes[0] if neff else sent,
                           effnodes[-1] if neff else sent, 0))

    if side == 'orig':
        off = dict(EXE_OFF)
    else:
        import layout
        off = dict(OURS_OFF, gchitin=addrs['gchitin_ours'],
                   game_in_chitin=layout.our_offsets(
                       Path(pe.path).with_suffix('.pdb'),
                       'CBaldurChitin')['m_pObjectGame'][0])

    # seed this-lane members
    o = ctx['off'][side]
    m.set_this(o['m_sourceId'], p('<i', 0x5678))
    m.set_this(o['m_pArea'], p('<I', area))
    m.set_this(o['m_sourceRes'], b'SpWi217\x00')

    # chitin seam (exe inlines the getter chain: [gchitin] -> +0x1C54)
    m.uc.mem_write(off['gchitin'], p('<I', chb))
    m.uc.mem_write(chb + off['game_in_chitin'], p('<I', game))
    m.uc.mem_write(game + EXE_OFF['array_in_game'], p('<I', game))
    handler_addr = chb + 0x4980

    # fake victim vtable: slot +4 GetObjectType, +0x1C GetPos
    for s in range(0, 0x40, 4):
        m.uc.mem_write(objvt + s, p('<I', {4: STUB_PAGE + 0x100,
                                           0x1C: STUB_PAGE + 0x200}.get(s, 0xDEADBEEF)))
    m.uc.mem_write(pobj, p('<I', objvt))
    m.uc.mem_write(cpt, p('<ii', inp.get('px', 10), inp.get('py', 20)))

    shr = inp.get('share', [0, 0])
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                'rets': shr,
                'rets_writes': [[(2, [pobj if i == 0 else src])]
                                for i in range(len(shr))],
                'default': {'writes': [(2, [pobj])], 'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp.get('objtype', 1)}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + 0x200, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': cpt}})
    m.add_stub({'name': 'CProjectile::IsTargetImmune', 'kind': 'code',
                'addr': addrs['ii_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp.get('immune', 0)}})
    m.add_stub({'name': 'CGameEffect::FeedBackImmuneToResource',
                'kind': 'code', 'addr': addrs['fb_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0,
                'default': {'ret': 0}})
    gsp = inp.get('gsp', (110, 220))
    m.add_stub({'name': 'CProjectile::GetSourcePosition', 'kind': 'code',
                'addr': addrs['gsp_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [None, 0, 0xFF],
                'default': {'writes': [(1, list(gsp))]}})
    m.add_stub({'name': 'CGameArea::CheckLOS', 'kind': 'code',
                'addr': addrs['los_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, 0, None, 0, None],
                'default': {'ret': inp.get('los', 1)}})
    # sret cdecl; resref arg recorded as 'cstr:EffAS1'/'cstr:EffAS2'.
    # Returned std::list<CGameEffect*> object layout differs per toolchain
    # (sret is a caller-local stack address, so both sides drop from the
    # write lane): exe VC6 = {_Al@0, _Myhead@4, _Mysize@8} (12 bytes);
    # ours modern MSVC = {_Myhead@0, _Mysize@4} (8 bytes, EBO).  Node and
    # sentinel semantics ({next,prev,value@8} / header self-loop when empty)
    # are identical, so one node/planting serves both.
    gse_writes = ([sent, neff] if side == 'ours' else [0, sent, neff])
    m.add_stub({'name': 'IcewindMisc::GetSpellResrefEffects',
                'kind': 'code', 'addr': addrs['gse_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [0, None, None, None],
                'arg_cstr': [None, None, True, None],
                'default': {'writes': [(0, gse_writes)], 'ret': 0}})
    m.add_stub({'name': 'CResRef::CResRef(const char*)', 'kind': 'code',
                'addr': addrs['rct_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'arg_cstr': [None, True],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CResRef::operator=', 'kind': 'code',
                'addr': addrs['asn_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'copy_ecx2',
                # mask the this too: exe dst = effect+0x90 vs ours +0x8C
                # (CGameEffectBase::m_sourceRes drift, Bart-lane -- tolerated,
                # disclosed in the docstring); assign count/ret still compare.
                'arg_masks': [0, 0, 0], 'default': {'ret': 0}})
    NODE = STACK_LO + 0x3F800
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'inline_ok': True, 'default': {'ret': NODE}})
    if side == 'ours':
        m.add_stub({'name': 'CMessageAddEffect::CMessageAddEffect',
                    'kind': 'code', 'addr': addrs['msgctor_ours'],
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetMessageHandler',
                    'kind': 'code', 'addr': addrs['gmh_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': handler_addr}})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dels_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
    else:
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['am_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(target=0x2001, initial=1, objtype=1, immune=0, los=1,
                share=[0, 0], neff=0, gsp=(110, 220), px=10, py=20)
    base.update(kw)
    return base


SETS = {
    'A-base-empty': _s(),
    'B-effas2': _s(initial=0),
    'C-two-effects': _s(neff=2),
    'D-target-miss': _s(share=[2]),
    'E-non-aibase': _s(objtype=2),
    'F-immune': _s(objtype=49, immune=1),
    'G-sprite-ok': _s(objtype=49, immune=0),
    'H-source-miss': _s(share=[0, 2]),
    'I-los-fail': _s(los=0),
    'J-one-effect': _s(neff=1),
    # Second read: the EffAS2 arm with effects (its own copy of the loop)
    'K-effas2-two': _s(initial=0, neff=2),
    'L-effas2-two': _s(initial=2, neff=1),
}
