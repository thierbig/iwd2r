"""0x57A670 CProjectile850DDC::DeliverEffects(this) -- the cone's area
delivery (evidence docs/evidence/57A670.md).

Exe 0x57A670 (thiscall): bounding rect of m_corners[4]; local CPtrList
found (CPtrList_Construct 10, CObList_Destruct) filled by
m_pArea->GetAllInPoly(rect, m_corners, 4, CAIObjectType::ANYONE,
m_pArea->m_visibleTerrainTable, found, TRUE) (0x46D7E0). Walks the list:
id == m_sourceId skipped; GetShare(id, THREAD, &pObject, -1) miss ->
continue (no release); if (GetObjectType() & TYPE_AIBASE) &&
m_pArea->CheckLOS(m_ptSource, pObject->GetPos(), m_terrainTable, FALSE)
(0x46A820): walk m_effectList head (+0x82), per effect Copy() (vtable
slot 1) -> operator_new(0x10) -> inline CMessageAddEffect {vtable 0x8487CC,
+8 source id, +4 target id, +0xC copy} -> CMessageHandler::AddMessage
(g_pBaldurChitin+0x4980, msg, FALSE) (0x4F7500); ReleaseShare(id, THREAD,
-1) (0x599E70). m_bDelivered = TRUE (+0x332).

Ours (src/CProjectileSingleTarget.cpp:1071) is the same body at the drift;
field_map bridges m_corners/m_pArea/m_sourceId/m_effectList/m_ptSource/
m_terrainTable/m_bDelivered. Fixture seams: fake pObject vtable
(STUB_PAGE GetObjectType/GetPos), fake effect vtable (Copy), the
GetAllInPoly stub writes the found-list header {dummy, head, tail, count}
into the caller's stack list (nodes live at shared BLK addresses; both
walks see the same ids); its stack/list/terrain/ANYONE pointers are
masked while count and flag compare. Copy, operator new, AddMessage
(handler receiver shared via chitin+0x4980 and ours' GetMessageHandler
stub returning the same address), GetShare/ReleaseShare, CheckLOS and
GetObjectType/GetPos all compare. returns 'void'.

Second read (2026-12-29), same body as ours (src/CProjectileSingleTarget
.cpp:1075), no src change.  CASE GAPS closed: the rect handed to
GetAllInPoly was masked to a constant, so none of the 20 nested min/max
arms (0x57a6a8-0x57a794) ever compared -> it is an arg_dwords lane now
(left, top, right, bottom) and sets K-P take every path, R the equal and
negative edges.  m_ptSource was never seeded and both CPoint pointers of
CheckLOS were masked -> seeded, pointee lanes (set W2).  operator new
answered a deep-stack address, so the message node's four stores fell in
the dropped 'stack' region, and ours' ctor call was a no-op stub whose
arguments nothing compared against (the exe inlines the ctor) ->
operator new is a heap bump ('bump_new', vptr_norm), ours' REAL
CMessageAddEffect ctor runs and the node's fields compare through the
write stream (+4 target, +8 source, +0xC the Copy).  The sets that
deliver read EQUAL(state,layout), not EQUAL(layout), and that is ours'
compiler, not the body: ours' ctor keeps CMessage::CMessage as a call
(its base-vptr store is one write the exe's inlining elides) and stores
m_effect before the derived vptr, so the node's write ORDER differs by
that; the final node is the same.  GetAllInPoly, GetShare, GetObjectType and CheckLOS take
scripted per-call answers: J reaches source-skip / hit / share-miss (no
release) / non-AI / LOS-fail / LOS-ok in ONE walk with two effects
(ebx holds m_sourceId inside the effect loop and is reloaded from the
frame each round).  U: GetAllInPoly's call flips the low byte of
m_sourceId (both the skip compare and the message re-read it).  J2:
CheckLOS answers 0x100 / 0x80000000 / 2 (test eax, eax: all true); J3:
GetShare answers 0x100 (low byte 0 = SUCCESS, `and eax, 0xff` at
0x57a84d) then 0x201 (miss, no release).  S:
operator new answers NULL on the second effect (0x57a8e6 -> AddMessage
(NULL, FALSE) on both sides).  NOT TESTED: nothing is left out on
purpose.
"""

import struct
from pathlib import Path

EXE_OFF = {'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54, 'handler': 0x4980}
OURS_OFF = {}

CASE = {
    'name': 'CProjectile850DDC::DeliverEffects',
    'short': 'Projectile850DDC::deliver',
    'exe': 0x57A670,
    'ours': ('map', '?DeliverEffects@CProjectile850DDC@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile850DDC',
    'this_size': 0x360,
    'members': ('m_corners', 'm_sourceId', 'm_pArea', 'm_effectList',
                'm_ptSource', 'm_terrainTable', 'm_bDelivered'),
    'field_mapped': True,
    'extra': {
        'gip_orig': 0x46D7E0,
        'gip_ours': ('map',
                     '?GetAllInPoly@CGameArea@@QAEXABVCRect@@PAVCPoint@@FABVC'
                     'AIObjectType@@PBEAAV?$CTypedPtrList@VCPtrList@@PAH@@E@Z'),
        'los_orig': 0x46A820,
        'los_ours': ('map', '?CheckLOS@CGameArea@@QAEHABVCPoint@@0PBEE@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'copy_orig': 0x431233,
        'copy_ours': ('map', '?Copy@CGameEffect@@UAEPAV1@XZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'am_orig': 0x4F7500,
        'am_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'gmh_ours': ('map', '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'dels_ours': ('map', '??3@YAXPAX@Z'),
        'pctl_orig': 0x7FB239,
        'odl_orig': 0x7FB298,
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
    'returns': 'void',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x500)
    pobj = blk_alloc(0x80)
    objvt = blk_alloc(0x40)
    cpt = blk_alloc(8)
    effvt = blk_alloc(0x20)
    copyret = blk_alloc(0x20)
    # found-list nodes at shared BLK addresses
    nnodes = len(inp['ids'])
    nodes = [blk_alloc(0x10) for _ in range(nnodes)]
    for i, node in enumerate(nodes):
        m = None
        nxt = nodes[i + 1] if i + 1 < nnodes else 0
        # filled after Machine? need uc; write later
    chb = blk_alloc(0x2000)
    game = blk_alloc(0x10)
    p = struct.pack
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < nnodes else 0
        m.uc.mem_write(node, p('<IIi', nxt, 0, inp['ids'][i]))

    # effects in this->m_effectList (common node/effect blocks)
    neff = inp.get('neff', 0)
    effblks = [blk_alloc(0x80) for _ in range(neff)]
    effnodes = [blk_alloc(0x10) for _ in range(neff)]
    m.uc.mem_write(effvt + 4, p('<I', STUB_PAGE + 0x300))
    for i in range(neff):
        m.uc.mem_write(effblks[i], p('<I', effvt))
        nxt = effnodes[i + 1] if i + 1 < neff else 0
        m.uc.mem_write(effnodes[i], p('<III', nxt, 0, effblks[i]))

    if side == 'orig':
        off = dict(EXE_OFF)
    else:
        import layout
        off = dict(OURS_OFF, gchitin=addrs['gchitin_ours'],
                   game_in_chitin=layout.our_offsets(
                       Path(pe.path).with_suffix('.pdb'),
                       'CBaldurChitin')['m_pObjectGame'][0])
    o = ctx['off'][side]
    def O(n):
        return o[n]
    # seed corners/source/area/terrain/effect-list
    cx = inp.get('cx', (0, 0, 100, 100))
    m.set_this(O('m_corners'), p('<8i', *cx))
    m.set_this(O('m_sourceId'), p('<i', inp['source']))
    m.set_this(O('m_ptSource'), p('<ii', inp.get('sx', 30), inp.get('sy', 40)))
    m.set_this(O('m_pArea'), p('<I', area))
    if neff:
        base = O('m_effectList')
        m.uc.mem_write(this + base + 4, p('<I', effnodes[0]))
        m.uc.mem_write(this + base + 8, p('<I', effnodes[neff - 1]))
        m.uc.mem_write(this + base + 0xC, p('<I', neff))
    m.set_this(O('m_bDelivered'), b'\x00')

    m.uc.mem_write(chb and (off['gchitin']), p('<I', chb))
    if side == 'orig':
        m.uc.mem_write(chb + off['game_in_chitin'], p('<I', game))
    else:
        m.uc.mem_write(chb + off['game_in_chitin'], p('<I', game))
    handler_addr = chb + 0x4980

    # fake pObject vtables
    for s in range(0, 0x40, 4):
        m.uc.mem_write(objvt + s, p('<I', {4: STUB_PAGE + 0x100,
                                           0x1C: STUB_PAGE + 0x200}.get(s, 0xDEADBEEF)))
    m.uc.mem_write(pobj, p('<I', objvt))
    m.uc.mem_write(cpt, p('<ii', inp.get('px', 10), inp.get('py', 20)))

    # GetAllInPoly writes list header at &found (stack arg slot 5):
    # [dummy, head, tail, count]
    lh = [0, nodes[0] if nodes else 0, nodes[-1] if nodes else 0, nnodes]
    gip = {'name': 'CGameArea::GetAllInPoly', 'kind': 'code',
           'addr': addrs['gip_' + side], 'conv': 'thiscall',
           'nargs': 7, 'pop': 28,
           'arg_masks': [0, 0, 0, None, 0, 0, 0, None],
           # the bounding rect's four longs (left, top, right, bottom)
           'arg_dwords': {1: [0, 4, 8, 12]},
           'default': {'writes': [(5, lh)], 'ret': 0}}
    if inp.get('srcflip') is not None:
        # the call moves the low byte of m_sourceId: the skip compare and
        # the message's source id must both read the member again
        gip['flips'] = [{'nth': 1, 'addr': this + o['m_sourceId'],
                         'val': inp['srcflip']}]
    m.add_stub(gip)
    m.add_stub({'name': 'CGameArea::CheckLOS', 'kind': 'code',
                'addr': addrs['los_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, 0, None, 0, None],
                # &m_ptSource and the CPoint GetPos handed back: x, y
                'arg_dwords': {1: [0, 4], 2: [0, 4]},
                'rets': inp.get('loss'),
                'default': {'ret': inp.get('los', 1)}})
    share_ok = inp.get('share_rc', 0) == 0
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                'rets': inp.get('rcs'),
                'default': ({'writes': [(2, [pobj])], 'ret': 0} if share_ok
                            else {'ret': inp.get('share_rc', 2)})})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'rets': inp.get('typs'),
                'default': {'ret': inp.get('typ', 1)}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + 0x200, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': cpt}})
    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': STUB_PAGE + 0x300, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': copyret}})
    # a heap node (its four stores compare); 'newnull' = the 1-based call
    # that answers NULL (the exe's je 0x57a8e6 arm, ours' ctor guard)
    newspec = {'name': 'operator new', 'kind': 'code',
               'addr': addrs['new_' + side], 'conv': 'cdecl',
               'nargs': 1, 'pop': 0, 'arg_masks': [None],
               'inline_ok': True, 'action': 'bump_new'}
    if inp.get('newnull'):
        cnt = [0]

        def newact(mach, raw):
            cnt[0] += 1
            if cnt[0] == inp['newnull']:
                return 0, None
            ptr = mach._bump(raw[0])
            mach.uc.mem_write(ptr, b'\0' * raw[0])
            mach._rec_write_bytes(ptr, b'\0' * raw[0])
            return ptr, None
        newspec['action'] = newact
    m.add_stub(newspec)
    if side == 'ours':
        # ours' CMessageAddEffect ctor runs for real (the exe inlines it)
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
        m.add_stub({'name': 'CPtrList::CPtrList', 'kind': 'code',
                    'addr': addrs['pctl_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
        m.add_stub({'name': 'CObList::~CObList', 'kind': 'code',
                    'addr': addrs['odl_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['am_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(ids=[0x2001], source=0x1000, cx=(0, 0, 100, 0, 100, 100, 0, 100),
                neff=1, share_rc=0, typ=1, los=1, px=10, py=20, sx=30, sy=40)
    base.update(kw)
    return base


SETS = {
    'A-one-target': _s(),
    'B-two-targets': _s(ids=[0x2001, 0x2002]),
    'C-source-skip': _s(ids=[0x1000, 0x2001]),
    'D-empty-list': _s(ids=[]),
    'E-share-miss': _s(share_rc=2),
    'F-non-ai-target': _s(typ=2),
    'G-los-fail': _s(los=0),
    'H-no-effects': _s(neff=0),
    'I-two-effects': _s(neff=2),
    # second read
    'J-mixed-walk': _s(ids=[0x1000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005],
                       neff=2, rcs=[0, 2, 0, 0, 0], typs=[1, 2, 1, 1],
                       loss=[0, 1]),
    'J2-los-truthy': _s(ids=[0x2001, 0x2002, 0x2003],
                        loss=[0x100, 0x80000000, 2]),
    'J3-share-rc-byte': _s(ids=[0x2001, 0x2002], rcs=[0x100, 0x201]),
    'K-rect-a': _s(cx=(10, 10, 0, 0, 5, 5, 7, 7)),
    'L-rect-b': _s(cx=(0, 0, 10, 10, 5, 5, 7, 7)),
    'M-rect-c': _s(cx=(10, 10, 20, 20, 0, 0, 7, 7)),
    'N-rect-d': _s(cx=(0, 0, 10, 10, 20, 20, 30, 30)),
    'O-rect-e': _s(cx=(10, 10, 30, 30, 0, 0, 20, 20)),
    'P-rect-f': _s(cx=(30, 30, 20, 20, 10, 10, 0, 0)),
    'Q-rect-g': _s(cx=(10, 0, 0, 10, 5, 30, 7, 20)),
    'R-rect-equal-neg': _s(cx=(-5, -5, -5, -5, -5, -5, -5, -5),
                           ids=[-7, -5, 0x7FFFFFFF], source=-5),
    'S-new-null-2nd': _s(neff=2, newnull=2),
    'U-source-flip': _s(ids=[0x1000, 0x1099, 0x2001], srcflip=0x99),
    'W-neg-source-ids': _s(ids=[-2, -7, 0x7FFFFFFF], source=-2),
    'W2-pt-source': _s(sx=-300, sy=0x7FFFFFFF, px=-1, py=-2),
}
