"""0x46D7E0 CGameArea::GetAllInPoly -- walk the area's front vertex-sorted
list (and, when the BYTE flag arg is 1, the back list too), keep every
shared object whose position lies inside the arg polygon and passes the
sprite activity/animation gates, append its id to the arg CTypedPtrList,
release every share taken.

exe listing /tmp/t97d/exe46d7e0_fresh.asm (entry 0x46d7e0, ret 0x1c =
7 stack args, no return value); ours compiled at 0x52af00, same 7-arg
thiscall, ret 0x1c.  Deltas the fixture carries:

1. exe INLINES CGameObjectArray::GetObjectArray as `add ecx,0x372c`
   (the array is embedded in CInfGame at +0x372c; reads at 0x46d832 /
   0x46d94f / 0x46d992) while ours CALLS GetObjectArray then `mov
   ecx,eax` (0x52af3c-0x52af4a).  Fixture: plant [area+m_pGame] =
   arr_addr - 0x372c on BOTH sides (same m_pGame offset 0x234, probed
   live) so the exe's computed `this` == arr_addr == ours' stub
   return; ours' GetObjectArray stub is inline_ok (one-sided call
   ignored, stub still executes and hands back arr_addr).
2. exe reads the f294 gate DIRECTLY off the sprite ([spr+0x838]) and
   the DEAD-pair states DIRECTLY ([spr+0x920]/[spr+0x5bc]) while ours
   goes through GetBaseStats/GetDerivedStats stub returns (spr +
   live m_baseStats/m_derivedStats from the PDB).  Union-plant both
   sides' slots (exe offsets 0x838/0x920/0x5bc/0x50a6/0x50aa/0x50f0
   AND ours' live offsets) so both sides' reads land on the same
   values; ours' accessor stubs are inline_ok.
3. ours calls GetAboveGround DIRECTLY (ILT 0x406799) while the exe
   vcalls [animvt+0xbc] -- same callee, twin stub with the SAME name
   (c45bdd0 GetPersonalSpace precedent).  GetObjectType and GetPos
   are vtable calls on BOTH sides ([vt+4], [vt+0x1c]) -- stub-page
   addrs, no twin.
4. Keep-arm equivalence: the exe pushes [spr+0x5c] (the SPRITE's
   m_id) to AddTail while ours pushes the NODE's stored id (edi/ebp);
   the fixture plants node id == sprite m_id == inp['nid'], so the
   AddTail arg streams compare by value.
5. exe PtInRect through its IAT slot 0x8474f8, ours via
   ('import','PtInRect'); exe IsPtInPoly cdecl 0x7c0e40 (args pts, n,
   cpt -- the cpt is pushed FIRST), ours ILT 0x401feb same order.
   GetShare's OUT pointer lands in the REUSED terrain arg slot (exe
   lea [esp+0x28] over arg5 at 0x46d826, ours lea [ebp+0x18] at
   0x52af42) -- a stack write, so it matches no final_state region
   and is exempt; the flag byte is consumed before loop-2's OUT
   clobbers its slot the same way.  The stub masks the flag ARG VALUE
   (0xff) as in c505c00.

No UtilAssert stub: every set plants [spr+0x50f0] (exe) non-NULL, so
neither side's anim-NULL assert (exe 0x46d904 cold 0x844, ours the
same) is driven.  ReleaseShare fires on every non-miss exit (hit +
gate-fail skip + hit-keep); the share-miss arm (exe jne 0x46d95a /
0x46dad0) skips it on BOTH sides -- the call streams below encode
that.

'returns' is 'void'; the measured surface is the stub call streams
(GetShare/GOT/GetPos/PtInRect/IsPtInPoly/GetAboveGround/AddTail/
ReleaseShare per node, in exe arm order) plus the untouched window.

Expected verdict: EQUAL per set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::GetAllInPoly',
    'short': 'CGameArea::GetAllInPoly',
    'exe': 0x46D7E0,
    'ours': 'CGameArea::GetAllInPoly',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1000,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map',
                    '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        # ours-only: exe inlines GetObjectArray as add ecx,0x372c.
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'ptinrect_orig': 0x8474F8,
        'ptinrect_ours': ('import', 'PtInRect'),
        'ipp_orig': 0x7C0E40,
        'ipp_ours': ('map', '?IsPtInPoly@CVidPoly@@SAEPBVCPoint@@FABV2@@Z'),
        'atl_orig': 0x7FBE4E,
        'atl_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        # ours-only direct twin for the exe's [animvt+0xbc] vcall.
        'aga_ours': ('map', '?GetAboveGround@CGameAnimation@@QAEHXZ'),
        # ours-only inline_ok accessor stubs (exe reads the fields
        # directly off the sprite blob).
        'gbs_ours': ('map', '?GetBaseStats@CGameSprite@@QAEPAVCCreatureFileHeader@@XZ'),
        'gds_ours': ('map', '?GetDerivedStats@CGameSprite@@QAEPAVCDerivedStats@@XZ'),
        'gan_ours': ('map', '?GetAnimation@CGameSprite@@QAEPAVCGameAnimation@@XZ'),
        # The constants both sides compare against (exe frozen in-image
        # bytes 0x84c507/0x851873/0x85186c; ours resolved live).
        'spr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'succ_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
    },
    'returns': 'void',
}

# exe-offset slots on the sprite blob (frozen in-image offsets; ours'
# live offsets are probed from the PDB in build()).
EXE_OFF_ID = 0x5C
EXE_OFF_F294 = 0x838        # byte, == 1 -> release + skip (0x46d85f)
EXE_OFF_BASESTATE = 0x5BC   # dword, & 0x800 -> release (0x46da9e)
EXE_OFF_DERIVED = 0x920     # dword, & 0x800 -> release (0x46da9a)
EXE_OFF_ACTIVE = 0x50A6     # dword, == 0 -> release (0x46d8cf)
EXE_OFF_ACTIVEAI = 0x50AA   # dword, == 0 -> release (0x46d8d9)
EXE_OFF_ANIM = 0x50F0       # ptr to CGameAnimation (0x46d8f4)
EXE_OFF_FRONT = 0x996       # m_lVertSort head (MFC list node ptr)
EXE_OFF_BACK = 0x9B2        # m_lVertSortBack head
EXE_OFF_PGAME = 0x234       # m_pGame; exe adds 0x372c to reach the array

SB_SIZE = 0x5100


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    import layout
    pdb = Path(ctx['pdb'])
    ao = layout.our_offsets(pdb, 'CGameArea')
    so = layout.our_offsets(pdb, 'CGameSprite')
    ours_pgame = ao['m_pGame'][0]
    ours_front = ao['m_lVertSort'][0] + 4      # MFC head = member base + 4
    ours_back = ao['m_lVertSortBack'][0] + 4
    ours_oid = so['m_id'][0]
    ours_base = so['m_baseStats'][0]
    ours_derived = so['m_derivedStats'][0]
    ours_active = so['m_active'][0]
    ours_activeai = so['m_activeAI'][0]

    # 7 arg blocks (matches ret 0x1c): rect(ref), pts(ref), n(val),
    # aiobj(val, unread by BOTH sides), terrain(val, asserted non-NULL
    # then REUSED as GetShare's OUT -- stack, exempt), list(ref 0x1c),
    # flag(val BYTE).
    rect = blk_alloc(16)
    pts = blk_alloc(16)
    nv = blk_alloc(4)
    aiobj = blk_alloc(4)
    terrain = blk_alloc(4)
    lst = blk_alloc(0x1C)
    flag = blk_alloc(4)

    this_addr = blk_alloc(0x1000)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x1000,
                [('rect', rect, 16, 'ref'), ('pts', pts, 16, 'ref'),
                 ('n', nv, 4, 'val'), ('aiobj', aiobj, 4, 'val'),
                 ('terrain', terrain, 4, 'val'), ('list', lst, 0x1C, 'ref'),
                 ('flag', flag, 4, 'val')])

    # The constants both sides compare against -- TRUE values (exe
    # in-image 0x84c507/0x851873/0x85186c; ours planted because ours'
    # file image is not what the emu mapping shows).
    if side == 'orig':
        spr, ta, succ = 0x84C507, 0x851873, 0x85186C
    else:
        spr = addrs['spr_ours']
        ta = addrs['ta_ours']
        succ = addrs['succ_ours']
    m.uc.mem_write(spr, bytes([0x31]))
    m.uc.mem_write(ta, bytes([0]))
    m.uc.mem_write(succ, bytes([0]))

    m.set_arg('n', 0, struct.pack('<i', inp['n']))
    m.set_arg('aiobj', 0, struct.pack('<I', 0x11111111))
    m.set_arg('terrain', 0, struct.pack('<I', 0x22222222))
    m.set_arg('flag', 0, struct.pack('<I', inp['flag']))
    m.set_arg('rect', 0, struct.pack('<iiii', 0x33FFC0, 0x33FF80, 0x3400A0, 0x3400B0))
    m.set_arg('pts', 0, struct.pack('<8i', 0x33FFC0, 0x33FF80, 0x3400A0, 0x33FF80,
                                    0x3400A0, 0x3400B0, 0x33FFC0, 0x3400B0))

    gotv = STUB_PAGE + 0x00     # GetObjectType ([vt+4])
    posv = STUB_PAGE + 0x20     # GetPos ([vt+0x1c])
    agv = STUB_PAGE + 0x40      # GetAboveGround ([animvt+0xbc], exe vcall)

    # Preseeded heap, IDENTICAL order both sides: sprite vtable (+4
    # GetObjectType, +0x1c GetPos), anim vtable (+0xbc
    # GetAboveGround), animblob ([0] = anim vtable ptr), the
    # CGameObjectArray block the m_pGame plant resolves to, the sprite
    # object (union-planted fields, below), the CPoint GetPos hands
    # back, then the list nodes (front chain first, then back).
    ovt = bytearray(0x20)
    ovt[4:8] = struct.pack('<I', gotv)
    ovt[0x1C:0x20] = struct.pack('<I', posv)
    objvt = m.preseed_heap(0x20, bytes(ovt), 0)
    avt = bytearray(0xC0)
    avt[0xBC:0xC0] = struct.pack('<I', agv)
    animvt = m.preseed_heap(0xC0, bytes(avt), 0)
    animblob = m.preseed_heap(8, struct.pack('<I', animvt), 0)
    arr = m.preseed_heap(0x10, bytes(16), 0)
    sb = bytearray(max(SB_SIZE, ours_base + 0x298, ours_derived + 8,
                       ours_activeai + 8, ours_oid + 8))
    sb[0:4] = struct.pack('<I', objvt)
    f294 = 1 if inp['f294'] else 0
    bval = 0x800 if inp['base800'] else 0x40
    dval = 0x800 if inp['derived800'] else 0x40
    aval = inp['active']
    aival = inp['activeai']
    # Union-plant: exe-offset slots AND ours' live-offset slots, so
    # both sides' reads land on the same values wherever they look.
    sb[EXE_OFF_ID:EXE_OFF_ID + 4] = struct.pack('<i', inp['nid'])
    sb[ours_oid:ours_oid + 4] = struct.pack('<i', inp['nid'])
    sb[EXE_OFF_F294:EXE_OFF_F294 + 1] = bytes([f294])
    sb[ours_base + 0x294:ours_base + 0x295] = bytes([f294])
    sb[EXE_OFF_BASESTATE:EXE_OFF_BASESTATE + 4] = struct.pack('<I', bval)
    sb[ours_base + 0x18:ours_base + 0x1C] = struct.pack('<I', bval)
    sb[EXE_OFF_DERIVED:EXE_OFF_DERIVED + 4] = struct.pack('<I', dval)
    sb[ours_derived:ours_derived + 4] = struct.pack('<I', dval)
    sb[EXE_OFF_ACTIVE:EXE_OFF_ACTIVE + 4] = struct.pack('<I', aval)
    sb[ours_active:ours_active + 4] = struct.pack('<I', aval)
    sb[EXE_OFF_ACTIVEAI:EXE_OFF_ACTIVEAI + 4] = struct.pack('<I', aival)
    sb[ours_activeai:ours_activeai + 4] = struct.pack('<I', aival)
    sb[EXE_OFF_ANIM:EXE_OFF_ANIM + 4] = struct.pack('<I', animblob)
    spr = m.preseed_heap(len(sb), bytes(sb), 0)
    cpt = m.preseed_heap(8, struct.pack('<ii', inp['tx'], inp['ty']), 0)

    # List nodes: CNode = {pNext, pPrev, id} -- id == sprite m_id, so
    # ours' node-id AddTail push compares against the exe's
    # [spr+0x5c] push (delta 4 in the docstring).
    def node(nextp):
        return m.preseed_heap(12, struct.pack('<IIi', nextp, 0, inp['nid']), 0)

    n1, n2 = inp['n1'], inp['n2']
    front1 = front2 = 0
    if n1 >= 1:
        front1 = node(0)
    if n1 >= 2:
        front2 = node(0)
        m.uc.mem_write(front1, struct.pack('<I', front2))
    back1 = node(0) if n2 >= 1 else 0

    # this-window plants: m_pGame (exe computes arr_addr - 0x372c;
    # ours' GetObjectArray stub just returns arr_addr) and the MFC list
    # heads.  The exe's back head (0x9B2) overlaps ours' front head
    # (0x9B4) after the pack(2) fix, so plant the other side's offsets
    # first and this side's own last, then snapshot a canonical image for
    # the state compare (neither body writes these bytes on these sets).
    w = m.uc.mem_write
    plants = (
        (EXE_OFF_PGAME, struct.pack('<I', arr - 0x372C),
         ours_pgame, struct.pack('<I', arr - 0x372C)),
        (EXE_OFF_FRONT, struct.pack('<I', front1),
         ours_front, struct.pack('<I', front1)),
        (EXE_OFF_BACK, struct.pack('<I', back1),
         ours_back, struct.pack('<I', back1)),
    )
    own_last = (1, 0) if side == 'orig' else (0, 1)
    for which in own_last:
        for pl in plants:
            w(this_addr + pl[2 * which], pl[2 * which + 1])
    canon = bytearray(m.this_size)
    for which in (1, 0):
        for pl in plants:
            off, data = pl[2 * which], pl[2 * which + 1]
            canon[off:off + len(data)] = data
    m.this_init = bytes(canon)

    # GetShare (0x599a50): SUCCESS == 0 -> hit writes the sprite
    # through the OUT pointer (stack arg slot 2); miss ret 2, and
    # BOTH sides then skip ReleaseShare (exe 0x46d844 jne 0x46d95a).
    hit = {'ret': 0, 'writes': [(2, [spr])]}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'default': hit if inp['share'] == 'hit' else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}  # BYTE flag (raw arg 2)
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})
    if side == 'ours':
        # exe inlines this as add ecx,0x372c; ours calls it.  inline_ok
        # ignores the one-sided call record while the stub still runs
        # and hands GetShare its `this` (= arr_addr, see the plant).
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': arr}})
        # exe reads these sprite fields directly; ours goes through the
        # accessors -- inline_ok one-sided stubs returning the field
        # bases (spr + live PDB offsets).
        m.add_stub({'name': 'CGameSprite::GetBaseStats', 'kind': 'code',
                    'addr': addrs['gbs_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': spr + ours_base}})
        m.add_stub({'name': 'CGameSprite::GetDerivedStats', 'kind': 'code',
                    'addr': addrs['gds_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': spr + ours_derived}})
        m.add_stub({'name': 'CGameSprite::GetAnimation', 'kind': 'code',
                    'addr': addrs['gan_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': animblob}})
    # Per-node GetObjectType sequence: 3 vcalls per kept-checked node
    # (f294-skip and every release arm stop earlier -- unconsumed
    # entries are fine).
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': gotv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['ot']},
                'rets': [inp['ot']] * (3 * n1 + 3 * n2)})
    m.add_stub({'name': 'CGameSprite::GetPos', 'kind': 'code',
                'addr': posv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': cpt}})
    # call goes THROUGH an IAT slot on both sides (exe `call [0x8474f8]`;
    # ours dllimport `call [__imp__PtInRect@12]`) -- kind 'iat' rewrites
    # the slot to a STUB_PAGE magic and hooks there (c48c310 memset).
    m.add_stub({'name': 'PtInRect', 'kind': 'iat',
                'addr': addrs['ptinrect_' + side], 'conv': 'stdcall',
                'nargs': 3, 'pop': 12, 'default': {'ret': inp['ptinrect']}})
    m.add_stub({'name': 'CVidPoly::IsPtInPoly', 'kind': 'code',
                'addr': addrs['ipp_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'default': {'ret': inp['ptinpoly']}})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['atl_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # The exe vcalls GetAboveGround via [animvt+0xbc]; ours calls it
    # DIRECTLY at its real address -- same stub NAME so the call
    # streams compare (c45bdd0 GetPersonalSpace precedent).  `this` is
    # animblob at the SAME address both sides (deterministic preseed).
    m.add_stub({'name': 'CGameAnimation::GetAboveGround', 'kind': 'code',
                'addr': agv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['above']}})
    if side == 'ours':
        m.add_stub({'name': 'CGameAnimation::GetAboveGround', 'kind': 'code',
                    'addr': addrs['aga_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['above']}})
    return m


W = dict(n1=1, n2=0, flag=0, share='hit', f294=0, ptinrect=1, ptinpoly=1,
         active=1, activeai=1, above=1, derived800=False, base800=False,
         ot=0x31, nid=0xBEEF, tx=0x340044, ty=0x340034, n=2)

SETS = {
    # Both lists empty: no iterations, straight to ret.
    'empty': dict(W, n1=0),
    # GetShare misses (ret != SUCCESS) -> advance, NO ReleaseShare.
    'l1-miss': dict(W, share='miss'),
    # f294 == 1 on a sprite -> ReleaseShare + skip before GetPos.
    'l1-f294-skip': dict(W, f294=1),
    # PtInRect false -> ReleaseShare.
    'l1-ptinrect-false': dict(W, ptinrect=0),
    # Polygon test false -> ReleaseShare.
    'l1-ptinpoly-false': dict(W, ptinpoly=0),
    # m_active == 0 -> ReleaseShare (second GOT call stops the stream).
    'l1-inactive': dict(W, active=0),
    # m_activeAI == 0 -> ReleaseShare.
    'l1-inactive-ai': dict(W, activeai=0),
    # GetAboveGround 0 -> ReleaseShare after the anim gates.
    'l1-underground': dict(W, above=0),
    # Full happy path: sprite kept (AddTail) + ReleaseShare.
    'l1-sprite-keep': dict(W),
    # Non-sprite at every GOT call: all sprite gates skipped, kept.
    'l1-nonsprite-keep': dict(W, ot=5),
    # flag 0 with a NON-EMPTY back list: loop-2 never entered (no calls).
    'flag-gates-loop2': dict(W, n1=0, n2=1),
    # Back-list share miss -> advance, no ReleaseShare.
    'l2-miss': dict(W, n1=0, n2=1, flag=1, share='miss'),
    # Back-list sprite kept.
    'l2-sprite-keep': dict(W, n1=0, n2=1, flag=1),
    # Derived state has bit 0x800 -> ReleaseShare (exe 0x46da9a).
    'l2-derived-800': dict(W, n1=0, n2=1, flag=1, derived800=True),
    # Base state has bit 0x800 -> ReleaseShare (exe 0x46da9e).
    'l2-base-800': dict(W, n1=0, n2=1, flag=1, base800=True),
    # Both states set -> ReleaseShare (derived test fires first).
    'l2-both-800': dict(W, n1=0, n2=1, flag=1, derived800=True, base800=True),
    # Back-list non-sprite: kept via the early m_id push (exe 0x46da85).
    'l2-nonsprite-keep': dict(W, n1=0, n2=1, flag=1, ot=5),
    # Back-list underground -> ReleaseShare.
    'l2-underground': dict(W, n1=0, n2=1, flag=1, above=0),
    # Two front nodes, both kept: full stream x2 (AddTail id repeats).
    'l1-two-nodes-keep': dict(W, n1=2),
    # flag 1 with BOTH lists non-empty: loop-1 then loop-2 in one run.
    'both-loops-keep': dict(W, n1=1, n2=1, flag=1),
}
