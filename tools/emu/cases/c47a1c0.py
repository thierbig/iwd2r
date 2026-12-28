"""0x47A1C0 CGameArea::sub_47A1C0(this, id, pPoints, nPoints) -- the
search-bitmap sprite lookup (exe end 0x47A59D, ret 0xc; ours 0x53aa20,
listing /tmp/task-89-t3b5/o53aa20.txt; evidence docs/evidence/47a1c0.md).

Shape, verified instruction-by-instruction against the exe listing
/tmp/task-89-t3b5/x47A1C0.txt: builds an 11-arg CAIObjectType temp,
GetShare#1 (this = *(this+m_pGame)+0x372C) fails -> temp dtor, ret NULL;
GetAIType -> Set, GetVertListType == LIST_FRONT (else UtilAssert 0x232a
AND CONTINUE), GetPos, GetVertListPos -> root list; ReleaseShare#1;
walk fwd = [root+4] first then back = [root+0] (node layout +0 next-back,
+4 next-fwd, +8 id; next saved BEFORE GetShare; walk-node GetShare fail
-> loop head WITHOUT release); per node GetType == TYPE_SPRITE 0x31
(else shared release tail), three dword qualify fields at +0x50A6/AA/AE
nonzero, GetVertListPos nonzero, GetPos -> pt (x idiv 16, y idiv 12,
signed), m_animation at +0x50F0 non-NULL (NULL -> UtilAssert 0x82d then
NULL-VPTR FAULT), vtable+0x5C GetPersonalSpace -> BYTE, then
CSearchBitmap::sub_54A210(this+0x76C, &pt, ps, pPoints, nPoints);
al == 1 -> temp dtor, ret pObject; else shared release tail -> loop head.
Ours (src/CGameArea.cpp) is the faithful port: same 11-push ctor, same
vtable slots (+4/+10/+1C/+20/+24), same walk order and node layout, same
literals (0x31, LIST_FRONT, 16, 12), one exit-dtor per exit path; the
GetType-fail release is INLINED on ours where the exe jmps through the
shared tail -- identical observable calls in the same order.

Harness: GetShare/ReleaseShare/ctor/Set/temp-dtor/UtilAssert/sub_54A210
stubbed on both sides (per-side 'extra' addrs; ours' ILT thunks hook at
the resolved targets), the sprite's five vtable slots and the animation's
GetPersonalSpace slot are fake-vtable stubs at STUB_PAGE+0x800.. shared
by both sides, GetObjectArray and GetAnimation run REAL on ours (real
calls are not recorded).  Ours dispatches GetPersonalSpace as a DIRECT
call (non-virtual in our CGameAnimation, real body 0x4de420 behind ILT
0x412b20) where the exe vtable-dispatches +0x5C -- compiled-representation
divergence, ours' real entry is hooked under the SAME stub name (see
build()) with the this arg masked: the exe's m_animation is a POINTER
member at pobj+0x50F0 (seeded = anim) while ours' is an EMBEDDED
CGameAnimation (getter 0x5c56e0 returns &m_animation at pobj+0x4480) --
pointer-vs-embedded member owned by CGameSprite/CGameAnimation (Bart's
lane), the sub_47A1C0 port calls GetAnimation()->GetPersonalSpace()
faithfully on both sides.  Per-side seeds absorb the three layout divergences: m_pGame exe
+0x234 / ours +0x200 with GAME_SHIFT = 0x372C - 0x3690 = +0x9C folded
into ours' seed (exe inline `add ecx,0x372c` vs ours' real GetObjectArray
`lea eax,[ecx+0x3690]`, measured at 0x63c790 in the built exe), the
qualify fields exe
+0x50A6/AA/AE vs ours +0x4438/3C/40, and m_animation exe +0x50F0 vs ours
+0x4480.  Per-side plants absorb the pointer-vs-embedded
m_animation member (exe +0x50F0 pointer vs ours' embedded field, live
from the PDB); the qualify BOOL offsets and m_pGame are read LIVE from
the PDB (layout.our_offsets -- they have converged with the exe's
+0x50A6/AA/AE and +0x234, and must not be pinned).  arg_masks:
GetShare/ReleaseShare flag args 0xFF (BYTE read
from each side's own image, same value), sub_54A210's `this` masked 0
(m_search exe +0x76C vs ours' live offset), UtilAssert's four
source-position args masked 0 (different literals per side, cdecl
both).

Stubbed on purpose: the CAIObjectType temp dtor is ONE stub under one
name both sides -- the exe calls VC6's CString_Destruct (0x7FCC1A) on
the temp's embedded CString while ours calls the full ??1CAIObjectType
(0x4730C0) -- same source construct, divergent compiled representation,
and running ours' real dtor would require laying out the CAIObjectType
temp (known 64-vs-60-byte limitation).  Same for the ctor itself
(11 args, pop 0x2c): the temp is never laid out by either side.

UNDROIVABLE, excluded (the c46d140/c7adbc0 assert-arm pattern): two
shapes.  (1) The vertlist-assert continuation (GetVertListType !=
LIST_FRONT): the exe's cdecl UtilAssert RETURNS and the walk continues
(GetPos, GetVertListPos, ReleaseShare, empty walk, ret NULL); ours'
CUtil::UtilAssert is __declspec(noreturn) (src/CUtil.h:9-13 NOTE --
deliberate portability deviation; callers that must continue go through
a function pointer) so the compiled call site has NO continuation and
ours reaches its int3 once the stub returns.  Recorded as a documented
divergence, NOT copied (dropping noreturn is a project-wide
assert-semantics change, not this function's port) and NOT masked
(noreturn-stubbing both sides would hide the continuation difference,
which the brief forbids) -- no set pins it, the same shape as c46d140's
excluded assert arms; the UtilAssert stub stays wired as a tripwire.
(2) The NULL-animation arm (exe pobj+0x50F0 == 0): the exe asserts then
NULL-derefs the animation vptr and faults; ours reads its own seeded
field through the real accessor, so no matching fault can be produced
without hiding the exe fault behind harness seeding.  The walk's
qualifying path is covered by set3/set4 (hit through the fwd and back
arms), the release tails by set5/set6/set7, the mid-walk GetShare miss
by set8.

MEASURED (oracle emu, 2026-12-03): see docs/evidence/47a1c0.md.
"""

import struct

CASE = {
    'name': 'CGameArea::sub_47A1C0',
    'short': 'CGameArea::sub_47A1C0',
    'exe': 0x47A1C0,
    'ours': 'CGameArea::sub_47A1C0',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0x400,
    'members': ('m_pGame', 'm_search'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [],
    'extra': {
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releaseshare_orig': 0x599E70,
        'releaseshare_ours': ('map',
                              '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'caictor_orig': 0x40AE80,
        'caictor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'set_orig': 0x40B6E0,
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'caidtor_orig': 0x7FCC1A,
        'caidtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'search_orig': 0x54A210,
        'search_ours': ('map',
                        '?sub_54A210@CSearchBitmap@@QAEEABVCPoint@@EPBV2@G@Z'),
        'gps_ours': ('map', '?GetPersonalSpace@CGameAnimation@@QAEEXZ'),
        # ours' real CInfGame::GetObjectArray: ours calls the getter where
        # the exe inlines `add ecx,0x372c` -- hooked below to return the
        # SAME array address so the GetShare/ReleaseShare receivers compare
        # equal (c42f750 pattern).
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
    'returns': 'ptr',
}

# fake vtable slots, shared by both sides (STUB_PAGE kind 'code' hooks,
# VT_BASE onward to stay clear of the growing 'iat' magic range):
# sprite vtable +4 GetType, +10 GetAIType, +1C GetPos, +20 GetVertListPos,
# +24 GetVertListType; animation vtable +5C GetPersonalSpace.
VT_BASE = 0x800
VT_NAMES = ('CGameSprite::GetType', 'CGameObject::GetAIType',
            'CGameObject::GetPos', 'CGameObject::GetVertListPos',
            'CGameObject::GetVertListType',
            'CGameAnimation::GetPersonalSpace')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    from pathlib import Path
    import layout
    BLK_PTR[0] = BLK_LO
    # ours-side offsets LIVE from the PDB (layouts converge and move; never
    # pinned): m_pGame on CGameArea, the three qualify BOOLs and the
    # embedded m_animation on CGameSprite.  exe literals stay from the
    # original binary's listing (+0x234 m_pGame, +0x50A6/AA/AE, +0x50F0).
    pdb = Path(ctx['pdb'])
    ours_pgame = layout.our_offsets(pdb, 'CGameArea')['m_pGame'][0]
    spr = layout.our_offsets(pdb, 'CGameSprite')
    ours_q = (spr['m_active'][0], spr['m_activeAI'][0],
              spr['m_activeImprisonment'][0])
    ours_anim = spr['m_animation'][0]
    exe_q = (0x50A6, 0x50AA, 0x50AE)
    pobj_sz = max(0x50F0 + 4, ours_anim + 4)

    this = blk_alloc(0x400)
    game = blk_alloc(0x100)
    pobj = blk_alloc(pobj_sz)
    vtbl = blk_alloc(0x100)
    anim = blk_alloc(0x40)
    avtbl = blk_alloc(0x100)
    root = blk_alloc(0x10)        # +0 back, +4 fwd
    nA = blk_alloc(0x10)          # +0 next-back, +4 next-fwd, +8 id
    nB = blk_alloc(0x10)
    nC = blk_alloc(0x10)          # second node in one arm (link_f/link_b)
    pt = blk_alloc(8)             # the GetPos CPoint: +0 x, +4 y
    ppb = blk_alloc(4)            # pPoints arg (address pushed by 'ref')
    idb = blk_alloc(4)
    npb = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x400,
                [('id', idb, 4, 'val'),
                 ('pp', ppb, 4, 'ref'),
                 ('np', npb, 4, 'val')])

    px, py = inp.get('pt', (100, 200))
    # both hands of the derived GOA address end at game+0x372C: the exe
    # inlines `add ecx,0x372c` on m_pGame (+0x234), ours seeds the plain
    # game pointer and its hooked GetObjectArray returns game+0x372C.
    m.set_this(0x234 if side == 'orig' else ours_pgame,
               struct.pack('<I', game))
    m.uc.mem_write(idb, struct.pack('<i', inp.get('id', 0x65)))
    m.uc.mem_write(npb, struct.pack('<I', inp.get('npoints', 4)))
    # sprite object: vtable, three qualify dwords, m_animation
    m.uc.mem_write(pobj, struct.pack('<I', vtbl))
    qv = 1 if inp.get('qualify', True) else 0
    for off in (exe_q if side == 'orig' else ours_q):
        m.uc.mem_write(pobj + off, struct.pack('<I', qv))
    m.uc.mem_write(pobj + (0x50F0 if side == 'orig' else ours_anim),
                   struct.pack('<I', anim))
    m.uc.mem_write(anim, struct.pack('<I', avtbl))
    for slot, voff in enumerate((0x04, 0x10, 0x1C, 0x20, 0x24)):
        m.uc.mem_write(vtbl + voff,
                       struct.pack('<I', STUB_PAGE + VT_BASE + slot * 0x10))
    m.uc.mem_write(avtbl + 0x5C,
                   struct.pack('<I', STUB_PAGE + VT_BASE + 5 * 0x10))
    # vert-list root per chain: fwd = [root+4], back = [root+0]
    fwd, back = 0, 0
    chain = inp.get('chain', 'none')
    if 'F' in chain:
        fwd = nA
    if 'B' in chain:
        back = nB
    m.uc.mem_write(root, struct.pack('<II', back, fwd))
    nid = struct.pack('<III', 0, 0, inp.get('id', 0x65))
    m.uc.mem_write(nA, nid)
    m.uc.mem_write(nB, nid)
    if inp.get('link_f') or inp.get('link_b'):
        m.uc.mem_write(nC, struct.pack('<III', 0, 0,
                                       inp.get('id2', inp.get('id', 0x65) + 1)))
        # second round of the walk loop: exe advances the arm cursor
        # ([node+4] at 0x47a2f4, [node+0] at 0x47a45c) BEFORE GetShare and
        # re-enters the loop head; ours advances the POSITION inside
        # GetPrev/GetNext.  link_f chains nA into the fwd arm, link_b nB
        # into the back arm.
        m.uc.mem_write(nA + 4 if inp.get('link_f') else nB,
                       struct.pack('<I', nC))
    m.uc.mem_write(pt, struct.pack('<ii', px, py))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}  # BYTE flag (arg 1)
    if inp.get('share'):
        gs['rets'] = [0 if s == 'h' else 2 for s in inp['share']]
        gs['rets_writes'] = [[(2, [pobj])] if s == 'h' else []
                             for s in inp['share']]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})  # BYTE flag
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['caictor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # exe: VC6 CString_Destruct on the temp's embedded CString; ours: the
    # full CAIObjectType dtor.  One construct, one stub name, both sides.
    m.add_stub({'name': 'CAIObjectType temp dtor', 'kind': 'code',
                'addr': addrs['caidtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # NOT noreturn: the exe's assert returns and continues; ours' int3
    # continuation is the documented divergence (see docstring).
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'default': {'ret': 0},
                'arg_masks': [0, 0, 0, 0]})
    sr = {'name': 'CSearchBitmap::sub_54A210', 'kind': 'code',
          'addr': addrs['search_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {'ret': 0},
          # this masked: m_search exe +0x76C vs ours +0x748
          'arg_masks': [0, None, 0xFF, None, None]}
    if inp.get('search'):
        sr['rets'] = list(inp['search'])
    m.add_stub(sr)
    for slot, ret in enumerate((inp.get('gettype', 0x31), 5, pt, root,
                                inp.get('vertlisttype', 0), 9)):
        stub = {'name': VT_NAMES[slot], 'kind': 'code',
                'addr': STUB_PAGE + VT_BASE + slot * 0x10,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': ret}}
        if slot == 5:
            # this masked on BOTH sides: the exe's this is the seeded anim
            # object (loaded from the m_animation POINTER member), ours' is
            # the embedded field address -- pointer-vs-embedded member,
            # documented divergence (docstring + ours-side stub below).
            stub['arg_masks'] = [0]
        m.add_stub(stub)
    if side == 'ours':
        # ours' real CInfGame::GetObjectArray: the exe inlines
        # `add ecx,0x372c` on its m_pGame while ours calls the getter --
        # hook ours' entry to hand out the SAME array address so the
        # GetShare/ReleaseShare receiver args compare equal (c42f750
        # pattern; compiled-representation divergence, not masked input).
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': game + 0x372C}, 'inline_ok': True})
        # ours dispatches GetPersonalSpace as a DIRECT call (the exe
        # vtable-dispatches +0x5C through the seeded animation vtable):
        # ours' CGameAnimation declares it non-virtual, so MSVC emits
        # `call ILT -> 0x4de420` (real body, assert-then-int3 on its own
        # arms).  Hooking ours' real entry under the SAME stub name is a
        # compiled-representation divergence recorded here, not masked.
        # this is masked (arg 0): the exe loads the m_animation POINTER
        # member at pobj+0x50F0 (assert "m_animation != NULL", then
        # mov ecx,[edi]; mov eax,[ecx]; call [eax+0x5c]) so its this is
        # the seeded anim object; ours' CGameSprite declares an EMBEDDED
        # `CGameAnimation m_animation` (src/CGameSprite.h:968, annotated
        # 50EC) whose getter (0x5c56e0 `lea eax,[ecx+0x4480]; ret`) hands
        # the FIELD ADDRESS to a non-virtual callee.  Pointer-vs-embedded
        # member and virtual-vs-direct dispatch are CGameSprite/
        # CGameAnimation reconstruction properties (Bart's lane, not
        # editable from this case) -- the sub_47A1C0 port itself calls
        # GetAnimation()->GetPersonalSpace() faithfully on both sides.
        m.add_stub({'name': 'CGameAnimation::GetPersonalSpace',
                    'kind': 'code', 'addr': addrs['gps_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': 9}, 'arg_masks': [0]})
    return m


SETS = {
    # initial GetShare misses -> temp dtor, NULL
    'set1-share-miss': dict(share=['m'], chain='none'),
    # hit but the vert list is empty -> walk finds nothing, NULL
    'set2-empty-lists': dict(share=['h'], chain='none'),
    # fwd node: full qualify path, search hits -> ret pObject
    'set3-fwd-hit': dict(share=['h', 'h'], search=[1], chain='F', id=0x65),
    # same through the BACK arm
    'set4-back-hit': dict(share=['h', 'h'], search=[1], chain='B', id=0xC8),
    # both arms walked, search misses twice, three ReleaseShares -> NULL
    'set5-both-miss': dict(share=['h', 'h', 'h'], search=[0, 0],
                           chain='FB', id=0x11),
    # GetType != TYPE_SPRITE -> release tail, NULL
    'set6-type-fail': dict(share=['h', 'h'], chain='F', id=0x22,
                           gettype=0x30),
    # first qualify dword zero -> release path, NULL
    'set7-qualify-fail': dict(share=['h', 'h'], chain='F', id=0x33,
                              qualify=False),
    # walk-node GetShare misses mid-walk: no release, back arm proceeds
    'set8-mid-share-miss': dict(share=['h', 'm', 'h'], search=[1],
                                chain='FB', id=0x44),
    # negative CPoint exercises the signed idiv 16 / idiv 12
    'set9-negative-pt': dict(share=['h', 'h'], search=[0], chain='F',
                             id=0x55, pt=(-33, -49)),
    # extreme id and zero nPoints on the wire
    'set10-edge-args': dict(share=['h', 'h'], search=[1], chain='F',
                            id=0x7FFFFFFF, npoints=0),
    # SECOND ROUND of the walk loop (the old sets had one node per arm):
    # two FWD nodes -- nA search-miss (ReleaseShare, ebx empty -> loop
    # head) then nC share+hit -> ret pObject.  Decides the arm-A cursor
    # advance ([node+4]) and the loop-head re-entry.  search rets [0,1]
    # flip: first miss, then hit.
    'set11-second-fwd-hit': dict(share=['h', 'h', 'h'], search=[0, 1],
                                 chain='F', link_f=True, id=0x66, id2=0x67),
    # same through the BACK arm: nB search-miss then nC hit.  Decides the
    # arm-B advance ([node+0]) and ours' posNext==NULL-continue shape.
    'set12-second-back-hit': dict(share=['h', 'h', 'h'], search=[0, 1],
                                  chain='B', link_b=True, id=0x77, id2=0x78),
}
