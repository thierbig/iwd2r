"""0x52F260 CProjectileSkullTrap::CProjectileSkullTrap -- the skull-trap and
glyph carrier ctor (vtable 0x84DD80, evidence docs/evidence/52F260.md;
DecodeProjectile types 96 "sklT"/"ShSkull" and 100 "glphwrdT"/"ShGlyph";
c574d50.py is the derived-ctor fixture this follows -- base ctor stubbed
both sides through its map name, every leaf store compared field-mapped).

Vanilla (exe body 0x52F260-0x52F5CF, `ret 0xC`): base ctor 0x52CCE0 with the
missile ref by value (the ctor itself takes both refs BY REFERENCE -- the
prologue's `mov edi,[esp+0x34]` then `[edi]`/`[edi+4]` pushes; the evidence
file's "by value" wording describes the decoder-side temp, see below);
nil CString sentinel into +0x4B4; leaf vtable 0x84DD80;
`operator_new(0xDA)` then CVidCell::CVidCell(explode ref, FALSE) -> +0x196;
SequenceSet(0) on the shadow and on the animation (0x7AE290 twice); the
empty fire sound through 0x78AD40 on +0x152; the mirror trio +0x1BE/+0x1C2/
+0x1C6 cleared; field_1D4 = 1 and field_1D8 = 1 (WORD); the speed doubled as
a native WORD (`shl dx,1`, +0x70); m_nType +0x4B2 = nType; the child-type
re-store +0x2A4 = 0x4E; m_strikesLeft +0x2A6 = 1; m_lingerPeriod +0x2AC =
100; m_bPreScan +0x2B0 = 1; then both explosion cells through the INLINED
CVidCell::SetResRef -- the CResHelper<CResCell,1000> block at cell+0xA4
(bLoading/bRes/cResRef, the compare 0x40F940, the empty arms 0x78ABB0
op=="" and 0x78AD40 op=), the out-of-line m_header.SetResRef 0x442990
(temp, 1, 0), the m_bCacheHeader arm (pRes-gated) and m_bDoubleSize
(cell+0xD6) = FALSE -- and each m_bExplodeCellNActive flag (+0x2F6/+0x3D4)
set from `ref != ""` (0x40F940/0x78AB40).

The five original sets (set1-set5) drive the ctor with BOTH refs EMPTY,
the row's stated shape: with `cNewResRef == ""` the CResHelper block takes
its pRes = NULL / cResRef = "" arm on both sides and 0x442990 early-outs on
its own equal compare -- no CDimm::GetResObject, no CRes::Request, no
resource demand, so nothing of the CResHelper chain had to be stubbed or
faked and the standing asm waiver for the inlined helper names
(docs/evidence/52F260.md parity_waiver) is exercised as written, not worked
around.

Second read (Task 259), whole listing 0x52F260-0x52F5CF against the source
again: same, no src change. The paragraph above was a gap, not a virtue: the
shape the game itself uses (both DecodeProjectile types carry real BAM
resrefs) never ran -- the compare, the CancelRequest call, GetResObject and
its found / missing arms, the m_bCacheHeader store were NOT TESTED. Sets 6-14
run them: CDimm::GetResObject, CRes::Request and CRes::CancelRequest stubbed
BOTH sides by map name (the ref BYTES behind the const reference, the type
1000 / 1100 and the warn flag compared; one CRes object per cell on the
compared heap lane so the m_bCacheHeader store into it is a final-state claim;
the cell's pRes and bLoading at entry seeded where the CancelRequest guard
needs them) and per set: found, missing, the CancelRequest arm, its two
skipping terms (old resource not loading, old ref empty), new == old, mixed
answers per call (call order cell 1 body, cell 1 header, cell 2 body, cell 2
header on both sides). The exe hands GetResObject a copy of the ref it made
on its stack, ours the argument itself: no alias here (both are the ctor's
own parameters), so that pointer slot is masked and the 8 bytes behind it
compared instead. Still not tested here: the real CDimm / CRes bodies (ours
takes locks the exe does not).

Ours (src/CProjectile.cpp:3455): the same store set through the family ILTs;
the base ctor (CResRef by value after 70b66941e) and the shadow CVidCell
ctor/SequenceSet are stubbed BOTH sides by map name -- the c574d50/c52e9f0
contract, so the forwarded ref dwords and the FALSE flag are compared on the
call record (the ctor's arg surface witness) -- while ours' CVidCell::SetResRef
runs REAL (the exe inlines it): its CResHelper compares compile to direct
8-byte comparisons in both images and its `= ""` reaches the CRT memset,
emulated here by the 'fill' stub action (the memset/copy family), because
the exe's VC6 CRT is statically linked and does the same stores inline.

Stub waivers, none hiding a semantic diff:
- base ctor, CVidCell ctor, SequenceSet stubbed BOTH sides: their bodies are
  other rows; the ctor's observable is the field stores plus these calls.
  operator_new is stubbed BOTH sides with action 'bump_new' (the shared
  deterministic block) so the 0xDA size compares as an argument and the
  stored +0x196 pointer normalizes to the same heap+0x0 on both sides.
- ours-only memset IAT stub, inline_ok: the zeroing the exe's static CRT
  does inline; 'fill' really zeroes, so the `= ""` stores (the fire sound,
  the helper refs) are real writes on both sides rather than a masked one.
- ours-only @__security_check_cookie@4 (our /GS; absent in VC6), inline_ok.

Layout: the exe's decoder operator-new size 0x4B8 is the member tail; ours
runs to 0x4EC (m_nType +0x4E4 / m_explodeSound +0x4E8, the +0x34 base drift
the 52F760/52E9F0 cases document), so this_size 0x4F0 covers both. Task-76b
layout rule: no member offset hard-coded here -- every seed and every
mapped member store comes from ctx['off'][side] (exe: frozen header comments,
ours: live build PDB).
"""

import struct

CASE = {
    'name': 'CProjectileSkullTrap::CProjectileSkullTrap',
    'short': 'CProjectileSkullTrap::ctor',
    'exe': 0x52F260,
    'ours': 'CProjectileSkullTrap::CProjectileSkullTrap',
    'convention': 'thiscall',
    'this_class': 'CProjectileSkullTrap',
    'this_size': 0x4F0,     # exe tail 0x4B8; ours' tail ends 0x4EC
    'members': ('m_shadow', 'm_animation', 'm_speed', 'm_fireSoundRef',
                'field_1BE', 'field_1C2', 'field_1C6', 'field_1D4',
                'field_1D8', 'm_nType', 'm_childProjectileType',
                'm_strikesLeft', 'm_lingerPeriod', 'm_bPreScan',
                'm_bExplodeCell1Active', 'm_explodeCell1',
                'm_bExplodeCell2Active', 'm_explodeCell2', 'm_explodeSound'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x52CCE0,
              'base_ours': ('map', '??0CProjectileExploding@@QAE@VCResRef@@@Z'),
              'newop_orig': 0x7FC95B,
              'newop_ours': ('map', '??2@YAPAXI@Z'),
              'vidctor_orig': 0x7ACE50,
              'vidctor_ours': ('map', '??0CVidCell@@QAE@VCResRef@@H@Z'),
              'seqset_orig': 0x7AE290,
              'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
              # ours-only /GS cookie check (inline_ok)
              'secchk_ours': ('map', '@__security_check_cookie@4'),
              # ours' `= ""` zeroes the ref through the CRT memset import (the
              # exe's VC6 static CRT does the same stores inline); the 8-byte
              # CResRef compares compile to direct comparisons in both images
              'memset_ours': ('import', 'memset'),
              # the CResHelper chain the NON-EMPTY refs reach (frozen names:
              # CDimm.cpp:1735, CRes.cpp:171, CRes.cpp:56)
              'gchitin_orig': 0x8CF6D8,
              'gchitin_ours': ('map', 'g_pChitin'),
              'gro_orig': 0x786DF0,
              'gro_ours': ('map',
                           '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
              'req_orig': 0x77E610,
              'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
              'cancel_orig': 0x77E370,
              'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)                 # zero-filled
    ref_a = blk_alloc(8)                   # cMissileRef bytes, shared layout
    ref_b = blk_alloc(8)                   # cExplodeRef bytes
    ntype = blk_alloc(4)                   # SHORT nType, pushed as a dword
    chitin = blk_alloc(0x400)              # g_pChitin: cDimm at +0x542
    oldres = blk_alloc(0x90)               # the cell's pRes at entry

    # Both sides take the two CResRefs BY REFERENCE and the SHORT on the
    # stack -- three dwords, `ret 0xC`.  (The exe's prologue settles it:
    # `mov edi,[esp+0x34]` is arg0 and the base call forwards `[edi]`/
    # `[edi+4]`, i.e. the ref is dereffed here and passed by value to the
    # base; the evidence file's "by value" note was the decoder's temp
    # dance, not this signature -- corrected with this case.)  So one
    # block layout drives both sides.
    blocks = [('a', ref_a, 8, 'ref'), ('b', ref_b, 8, 'ref'),
              ('type', ntype, 4, 'val')]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, blocks)
    # CDimm::GetResObject's results, on the compared heap lane: the
    # m_bCacheHeader store (res+0x7E) is a final-state claim.  One object
    # per cell (1 = cell 1, 2 = cell 2) so the two stores cannot hide
    # each other; a set's gro_rets lists the answer per call (0 = no such
    # resource in the game).
    fakeres = {1: m.preseed_heap(0x90, b'', 0),
               2: m.preseed_heap(0x90, b'', 0)}

    def seed(addr, fmt, *vals):
        m.uc.mem_write(addr, struct.pack(fmt, *vals))

    # The two refs are the set's bytes (empty in set1-set5: the no-demand
    # arm). set2 additionally seeds a non-empty fire sound and a non-empty
    # cell-1 resref -- the `m_fireSoundRef = ""` store and the cell compare
    # arm then run on real bytes (a skipped store or a wrong compare flips
    # the delta).
    seed(ref_a, '<8s', inp['missile'])
    seed(ref_b, '<8s', inp['explode'])
    seed(ntype, '<I', inp['nType'] & 0xFFFF)

    off = ctx['off'][side]
    # a side reading a wrong offset consumes unseeded zero instead
    seed(this + off['m_speed'], '<H', inp['speed'] & 0xFFFF)
    seed(this + off['m_animation'], '<I', ctx['sent']['vidcell'])
    seed(this + off['m_shadow'], '<I', ctx['sent']['shadow'])
    seed(this + off['m_fireSoundRef'], '<8s', inp['fire'])
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    # the cell's embedded CResHelper<CResCell> (bLoading/pRes/cResRef at
    # cell+0xA4/+0xA8/+0xAC): pRes and bLoading stay 0, the cResRef is the
    # seeded 8 bytes -- the set's OLD ref: empty in set1 and set3-set7 and
    # set13 (new == old == empty in set1 and set3-set5); set2's and set14's
    # non-empty old ref makes the helper compare unequal so the
    # pRes=NULL/`cResRef = ""` arm run (their CancelRequest arm skipped by
    # pRes == 0, the real condition); sets 8-12 give the old ref together
    # with the cell's pRes and bLoading at entry (below)
    cell1 = off['m_explodeCell1']
    if side == 'orig':
        cellresref = 0xAC        # exe: m_explodeCell1 + 0xAC == this+0x3A6
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        cellresref = layout.our_offsets(pdb, 'CVidCell')['cResRef'][0]
    seed(this + cell1 + cellresref, '<8s', inp['cellref'])
    # ... and the cell's pRes / bLoading at entry (cell+0xA8 / cell+0xA4 in
    # both images: ours' PDB 168/164): the CancelRequest guard's other terms
    if inp.get('cellres'):
        seed(this + cell1 + 0xA8, '<I', oldres)
        seed(this + cell1 + 0xA4, '<I', inp['cellload'])

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    # the resref-bytes witness: two dwords by value (exe) / the same two via
    # the reference (ours), both compared in full
    stub('CProjectileExploding::CProjectileExploding',
         addrs['base_' + side], 'thiscall', 2, 8, ret='ecx')
    # shared deterministic allocation: the 0xDA size compares as an argument
    # and the stored +0x196 pointer normalizes to heap+0x0 on both sides
    stub('operator new', addrs['newop_' + side], 'cdecl', 1, 0,
         action='bump_new')
    # CVidCell(CResRef by value, BOOL) -- the new-expression's value: a
    # ctor hands `this` back in EAX, so ret 'ecx' makes `m_shadow = new ...`
    # store the allocated block (ret 0 would make both sides' shadow NULL,
    # which is why the static-ctor contract here is the real one)
    stub('CVidCell::CVidCell', addrs['vidctor_' + side], 'thiscall', 3, 12,
         ret='ecx')
    # ECX = the shadow block (heap+0x0, the new-expression's ctor return)
    # then the animation sentinel -- BOTH compared, so a wrong m_shadow
    # store or a null new arm is a DIFF; the SHORT 0 arg compares
    stub('CVidCell::SequenceSet', addrs['seqset_' + side], 'thiscall', 1, 4,
         ret=1)
    if side == 'ours':
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, ret=0, inline_ok=True)
        # ours' `= ""` really zeroes the ref through the CRT (the exe's VC6
        # static CRT does the same stores inline)
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    # the CResHelper chain, stubbed BOTH sides by map name (their bodies
    # are other rows and ours' CDimm/CRes take the locks the exe does not):
    # GetResObject arguments compared in full (ref bytes, type, warn),
    # Request/CancelRequest receivers = the planted CRes blocks
    gro = {'name': 'CDimm::GetResObject', 'kind': 'code',
           'addr': addrs['gro_' + side], 'conv': 'thiscall', 'nargs': 3,
           'pop': 12, 'default': {'ret': 0},
           # `const CResRef&`: the exe points at its stack temp copy of the
           # argument, ours at the argument itself (no alias here: both are
           # the ctor's own parameters) -- the pointer slot is masked and
           # the 8 BYTES behind it compared
           'arg_masks': [None, 0, None, None],
           'arg_dwords': {1: [0, 4]}}
    if inp.get('gro_rets'):
        gro['rets'] = [fakeres.get(v, 0) for v in inp['gro_rets']]
    m.add_stub(gro)
    stub('CRes::Request', addrs['req_' + side], 'thiscall', 0, 0, ret=0)
    stub('CRes::CancelRequest', addrs['cancel_' + side], 'thiscall', 0, 0,
         ret=0)
    # ours' real CVidCell::SetResRef / CResHelper<...>::SetResRef COMDATs stay
    # REAL (the exe inlines them -- docs/evidence/52F260.md parity_waiver);
    # they take the same arms on real bytes, empty refs or not.
    return m


SETS = {
    # type 96 "sklT": the skull trap's travel/burst pair, WORD speed 0x100
    'set1-skulltrap': dict(missile=b'', explode=b'', fire=b'', cellref=b'',
                           nType=96, speed=0x100),
    # type 100 "glphwrdT"; a seeded fire sound and a seeded cell-1 resref
    # exercise the `= ""` store and the non-equal CResHelper compare arm
    'set2-glyph': dict(missile=b'', explode=b'', fire=b'EFF_P22A',
                       cellref=b'SPFLMARR', nType=100, speed=1),
    # SHORT -1 (nType is a native SHORT store) and the speed self-wrap
    'set3-type-max': dict(missile=b'', explode=b'', fire=b'', cellref=b'',
                          nType=0xFFFF, speed=-32768),
    # speed 0xFFFF << 1 = 0xFFFE: the missing-store detector, a skipped
    # shift leaves the seeded 0xFFFF
    'set4-speed-max': dict(missile=b'', explode=b'', fire=b'',
                           cellref=b'', nType=0, speed=0xFFFF),
    # decoder's nType 0x400/0x410 family values
    'set5-type-400': dict(missile=b'', explode=b'', fire=b'', cellref=b'',
                          nType=0x400, speed=0x2AAB),
    # ---- second read (Task 259): the NON-EMPTY refs, the shape the game
    # itself uses (both DecodeProjectile types carry real BAM resrefs).  The
    # five sets above never reach the CResHelper demand block: with `new ==
    # old == ""` its compare skips it.  Blocks: chitin/fakeres/oldres.
    # both refs real, every GetResObject answers a CRes: pRes = res,
    # bLoading = 1, CRes::Request, cResRef = new, for the cell and its
    # m_header (type 1100); m_bCacheHeader = (header ref == "") = 0
    'set6-refs-found': dict(missile=b'SKULLTRP', explode=b'SSKULL  ',
                            fire=b'', cellref=b'', nType=96, speed=0x100,
                            gro_rets=[1, 1, 2, 2]),
    # the BAM is not in the game: GetResObject -> NULL clears both helpers
    # (pRes 0, ref "") while the Active flags still follow `new != ""`
    'set7-refs-missing': dict(missile=b'SKULLTRP', explode=b'SSKULL  ',
                              fire=b'', cellref=b'', nType=100, speed=1,
                              gro_rets=[0, 0, 0, 0]),
    # the CancelRequest arm: the cell holds a loading res under another ref
    'set8-cancel-arm': dict(missile=b'SKULLTRP', explode=b'', fire=b'',
                            cellref=b'OLDRES  ', cellres=1, cellload=1,
                            nType=96, speed=0x100, gro_rets=[1, 1]),
    # CancelRequest then the request fails
    'set9-cancel-then-missing': dict(missile=b'SKULLTRP', explode=b'',
                                     fire=b'', cellref=b'OLDRES  ',
                                     cellres=1, cellload=1, nType=96,
                                     speed=0x100, gro_rets=[0, 0]),
    # pRes held but bLoading 0: the guard's third term skips CancelRequest
    'set10-res-not-loading': dict(missile=b'SKULLTRP', explode=b'',
                                  fire=b'', cellref=b'OLDRES  ',
                                  cellres=1, cellload=0, nType=96,
                                  speed=0x100, gro_rets=[1, 1]),
    # pRes held but the old ref empty: the guard's second term skips it
    'set11-res-empty-ref': dict(missile=b'SKULLTRP', explode=b'', fire=b'',
                                cellref=b'', cellres=1, cellload=1,
                                nType=96, speed=0x100, gro_rets=[1, 1]),
    # new == old (non-empty): the cell's own compare skips the whole block
    # (pRes/bLoading/cResRef untouched), m_header still demands
    'set12-same-ref': dict(missile=b'OLDRES  ', explode=b'', fire=b'',
                           cellref=b'OLDRES  ', cellres=1, cellload=1,
                           nType=96, speed=0x100, gro_rets=[1]),
    # per-call GetResObject answers: cell1 yes, its header no, cell2 no,
    # its header yes (call order and the two m_bCacheHeader stores)
    'set13-mixed': dict(missile=b'SKULLTRP', explode=b'SSKULL  ', fire=b'',
                        cellref=b'', nType=100, speed=0x40,
                        gro_rets=[1, 0, 0, 2]),
    # only the explode ref real, fire sound set: cell 1 clears, cell 2 demands
    'set14-explode-only': dict(missile=b'', explode=b'SSKULL  ',
                               fire=b'EFF_P22A', cellref=b'SPFLMARR',
                               nType=100, speed=7, gro_rets=[2, 2]),
}
