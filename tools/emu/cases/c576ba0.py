"""0x576BA0 CProjectileDBFireball::AIUpdate() -- the delayed-blast
fireball's per-frame tick (exe 0x576BA0; ours CProjectile.cpp, evidence
docs/evidence/576BA0.md).  SEH frame; guard m_bExploded == 0 -> plain
CProjectileArea::AIUpdate and return; guard m_bBlasted == 1 -> the same;
else ++m_scanTimer, and on hitting 5: reset it, build a stack
CTypedPtrList<CPtrList, LONG*>, probe the area twice (GetAllInRange
around the stored vert-list position + GetAllInRangeBack around m_pos,
both radius 100 / CAIObjectType::ANYONE / m_terrainTable), and if any
target came back call CProjectileArea::OnArrival + set m_bBlasted;
always FrameAdvance through m_animation.

Round 2 (task 259, listing /tmp/w-p3-emu-w122/t259/576ba0.asm, whole
function read against CProjectile.cpp): same code both sides, case
deepened where it had been masked --
  * the probes' center& / terrain& pointers are still masked (per-side
    addresses), but their POINTEE dwords are now recorded (arg_dwords:
    m_pos left/top, the 16 bytes of m_terrainTable), planted with set
    specific patterns -- exe slot 0x1C == 0x41E1E0 `lea eax,[ecx+6]`
    (vftable 0x85099C+0x1C, dwords dumped) hands &m_pos, `lea edi,
    [esi+0xd0]` hands m_terrainTable; ours reads the same members;
  * FrameAdvance is proven VIRTUAL: the fake vtable's slot 0 points at a
    dedicated stub, the direct function address carries a second,
    differently named stub -- a direct call would record another name;
  * guards at other values: m_bExploded 2 (dword != 0), m_bBlasted 2
    (byte != 1 -- both scan and blast), timer wrap -1 -> 0, 5 -> 6,
    0 -> 1, and the hit test on count 1 / -1 / 0x7FFFFFFF.
Not compared: the teardown of the stack list (exe CObList dtor 0x7FB298
zeroes the fields and frees the node BLOCK chain 0x7FB7C8; ours' compat
CList::RemoveAll deletes the nodes one by one -- a deliberate compat
scheme, and all of it sits in the dropped stack lane).

Shape, verified instruction-by-instruction against the exe listing
(/tmp/task97-nsb9h/exe-576ba0.txt): the two area probes take the vert
position by VALUE -- exe runs `call [edx+0x1c]` (GetPos, slot 0x1C ==
0x41E1E0 `lea eax,[ecx+6]`) and `call [eax+0x20]` (GetVertListPos, slot
0x20 == 0x44CBA0 `mov eax,[ecx+0x16]`) through the REAL vftable
0x85099C planted at [this+0] on the orig side only (native code,
unrecorded both sides -> no call asymmetry; ours reads the members
directly, so ours never touches [this+0]).  The posVertList slot is
planted with the same magic value both sides so the recorded GAIR arg1
compares by value while probing each side's own member offset.  center&/
type&/terrain&/targets& are per-side addresses -- masked.  The stack
list is exe ctor 0x7FB239 / dtor 0x7FB298 stubbed inline_ok (ours
inlines both; the block size store and the RemoveAll walk stay in the
dropped stack lane either way), and the GetAllInRange/GetAllInRangeBack
stubs write the list state the exe's real code leaves behind -- vftable
dword at L+0 (exe 0x847B78 / ours' ?CTypedPtrList@VCPtrList@@PAH vftable
symbol), null head/tail, then the target count at L+0xC (the CPtrList
layout is byte-identical both sides: count at +0xC, verified from the
build PDB) -- so the count read [esp+0x18] drives the hit/empty branch
per side.  head/tail zeros keep ours' inline ~CList RemoveAll walk safe
(null head -> no-op).

Layout drift is the point of this row: ours' projectile chain drifts
progressively from the exe (header comments record EXE offsets, the
live PDB is ours' truth): m_bExploded exe 0x2B6 / ours 0x2D0, m_bBlasted
0x65E / 0x6A8, m_scanTimer 0x660 / 0x6AC, m_posVertList 0x16 / 0x18,
m_animation 0x192 / 0x1B4.  field_mapped=True bridges the WRITTEN
members (timer dword, m_bBlasted byte) in the write-seq and the state
replay -- exe 0x660/0x65E map to ours' 0x6AC/0x6A8 by member name --
so every set compares full EQUAL; read-only drift is invisible
because final_state replays only recorded writes.  m_pArea is shadowed
in ours' CProjectile (live 0x108) on top of the inherited
CGameObject::m_pArea (live 0x14; exe reads its single 0x12) -- the area
blob pointer is dual-planted at both ours offsets (which one the port
reads is then proven by the recorded GAIR receiver either way).
"""

import struct
from pathlib import Path

EXE_VFTABLE = 0x85099C           # CProjectileDBFireball vftable (orig only)
EXE_GETTER_POS = 0x41E1E0        # slot 0x1C: lea eax,[ecx+6] (== &m_pos)
EXE_GETTER_VERT = 0x44CBA0       # slot 0x20: mov eax,[ecx+0x16]
EXE_AIU = 0x56FAF0               # CProjectileArea::AIUpdate
EXE_OA = 0x56F410                # CProjectileArea::OnArrival (PARKED row)
EXE_GAIR = 0x46CD20              # CGameArea::GetAllInRange
EXE_GAIRB = 0x46D590             # CGameArea::GetAllInRangeBack
EXE_FA = 0x7ADFE0                # CVidCell::FrameAdvance
EXE_LIST_CTOR = 0x7FB239         # CPtrList ctor (COMDAT entry)
EXE_LIST_DTOR = 0x7FB298         # CObList/CPtrList dtor (COMDAT entry)
EXE_LIST_VT = 0x847B78           # CTypedPtrList<CPtrList,PAH> vftable
EXE_PAREA = 0x12                 # exe m_pArea
EXE_TERRAIN = 0xD0               # exe m_terrainTable[] (address, masked)
MAGIC_VERT = 0x5EED0007          # posVertList VALUE, planted identically

CASE = {
    'name': 'CProjectileDBFireball::AIUpdate',
    'short': 'delayed-blast fireball tick: exploded/blasted guards, '
             '5-frame scan timer, on expiry GetAllInRange + '
             'GetAllInRangeBack radius-100 probes and OnArrival + '
             'm_bBlasted when anything is hit, then FrameAdvance',
    'exe': 0x576BA0,
    'ours': ('map', '?AIUpdate@CProjectileDBFireball@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileDBFireball',
    'this_size': 0x700,          # exe extent 0x663, ours' live 0x6B0
    'members': ('m_bExploded', 'm_bBlasted', 'm_scanTimer',
                'm_posVertList', 'm_animation', 'm_terrainTable', 'm_pos'),
    'field_mapped': True,        # bridges the written members' drift
    'returns': 'void',
    'extra': {
        'aiu_orig': EXE_AIU,
        'aiu_ours': ('map', '?AIUpdate@CProjectileArea@@UAEXXZ'),
        'oa_orig': EXE_OA,
        'oa_ours': ('map', '?OnArrival@CProjectileArea@@UAEXXZ'),
        'gair_orig': EXE_GAIR,
        'gair_ours': ('map', '?GetAllInRange@CGameArea@@QAEXPAU__POSITION@@'
                      'ABVCPoint@@ABVCAIObjectType@@FPBEAAV?$CTypedPtrList@'
                      'VCPtrList@@PAH@@HH@Z'),
        'gairb_orig': EXE_GAIRB,
        'gairb_ours': ('map', '?GetAllInRangeBack@CGameArea@@QAEXABVCPoint@'
                       '@ABVCAIObjectType@@FPBEAAV?$CTypedPtrList@VCPtrList@'
                       '@PAH@@HHH@Z'),
        'fa_orig': EXE_FA,
        'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
        'vtl_ours': ('map', '??_7?$CTypedPtrList@VCPtrList@@PAH@@6B@'),
    },
}

# pos = m_pos (left, top), terr = the 16 bytes of m_terrainTable
W = dict(exploded=1, blasted=0, timer=2, count=0,
         pos=(0x11111111, 0x22222222),
         terr=(0x03020100, 0x07060504, 0x0b0a0908, 0x0f0e0d0c))
SETS = {
    'exploded-guard': dict(W, exploded=0),   # m_bExploded == 0 -> base tick
    'blasted-guard': dict(W, blasted=1),     # m_bBlasted == 1 -> base tick
    'no-scan': dict(W),                      # ++timer != 5 -> store only
    'scan-empty': dict(W, timer=4),          # probes return 0 targets
    'scan-hit': dict(W, timer=4, count=2),   # OnArrival + m_bBlasted = 1
    'exploded-two': dict(W, exploded=2, timer=4, count=3,
                         pos=(-5, 0x7fffffff), terr=W['terr'][::-1]),
    'blasted-two': dict(W, blasted=2, timer=4, count=1,
                        pos=(-2147483648, -1)),
    'timer-wrap': dict(W, timer=0xffffffff),  # -1 + 1 = 0, no scan
    'timer-zero': dict(W, timer=0),          # 0 + 1 = 1, no scan
    'timer-five': dict(W, timer=5),          # 5 + 1 = 6, no scan
    'scan-hit-one': dict(W, timer=4, count=1),
    'scan-hit-neg': dict(W, timer=4, count=-1,
                         pos=(0, 0), terr=(0, 0, 0, 0)),
    'scan-hit-max': dict(W, timer=4, count=0x7fffffff,
                         pos=(0x1234, 0x5678)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    FA_VSTUB = STUB_PAGE + 0x100     # fake vtable slot 0 target
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    area = blk_alloc(0x10)       # pointer only: GAIR/GAIRB receivers
    anim = blk_alloc(8)          # fake CVidCell: [anim] = anim+4 (vtable),
    #                              [anim+4] = FrameAdvance vtable stub
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # per-side member offsets: exe side from the header comment table,
    # ours from the live build PDB (ctx['off'] -- never literals)
    off = ctx['off'][side]
    exp_off = off['m_bExploded']
    blast_off = off['m_bBlasted']
    timer_off = off['m_scanTimer']
    pv_off = off['m_posVertList']
    anim_off = off['m_animation']

    # plants: guards and timer at each side's own (drifted) offsets --
    # the written ones bridge through field_map in the comparison
    m.uc.mem_write(this + exp_off, pack('<I', inp['exploded']))
    m.uc.mem_write(this + blast_off, bytes([inp['blasted']]))
    m.uc.mem_write(this + timer_off, pack('<I', inp['timer']))
    # stored vert-list position: same VALUE both sides, per-side offset
    m.uc.mem_write(this + pv_off, pack('<I', MAGIC_VERT))
    # center CPoint m_pos and the 16-byte m_terrainTable: set-specific
    # patterns, read back through the probes' arg_dwords (a wrong member
    # or offset reads the zeroed blob -> DIFF)
    m.uc.mem_write(this + off['m_pos'], pack('<ii', *inp['pos']))
    m.uc.mem_write(this + off['m_terrainTable'], pack('<4I', *inp['terr']))
    # m_animation -> the fake CVidCell
    m.uc.mem_write(this + anim_off, pack('<I', anim))
    m.uc.mem_write(anim, pack('<II', anim + 4, FA_VSTUB))
    # m_pArea: exe has one member at 0x12; ours SHADOWS it (CGameObject
    # 0x14 vs CProjectile 0x108) -- dual-plant both ours offsets so the
    # recorded GAIR/GAIRB receiver (unmasked) proves the load either way
    if side == 'orig':
        m.uc.mem_write(this + EXE_PAREA, pack('<I', area))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
        pj = layout.our_offsets(pdb, 'CProjectile')['m_pArea'][0]
        m.uc.mem_write(this + go, pack('<I', area))
        m.uc.mem_write(this + pj, pack('<I', area))
    # orig-only vftable at [this+0]: the two native getters run REAL
    # exe code through [edx+0x1c] / [eax+0x20] (unrecorded, so ours not
    # calling them is no asymmetry); ours never reads [this+0]
    if side == 'orig':
        m.uc.mem_write(this, pack('<I', EXE_VFTABLE))

    # guard / hit observables, RECORDED: the guard sets prove
    # CProjectileArea::AIUpdate fires, the others prove it does not;
    # scan-hit proves OnArrival fires
    m.add_stub({'name': 'CProjectileArea::AIUpdate', 'kind': 'code',
                'addr': addrs['aiu_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectileArea::OnArrival', 'kind': 'code',
                'addr': addrs['oa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})

    # the two area probes: receiver = the area blob (unmasked, proves the
    # m_pArea load); arg1 = the vert-list VALUE (unmasked, probes each
    # side's own member offset); center&/type&/terrain&/targets& are
    # per-side addresses (masked); range/flags unmasked.  The stub writes
    # the stack-list state the exe's real code leaves: vftable at L+0,
    # null head/tail, the target count at L+0xC (slot 5 / slot 4 --
    # stack_args exclude this).  All inside the dropped stack lane.
    vt = EXE_LIST_VT if side == 'orig' else addrs['vtl_ours']
    m.add_stub({'name': 'CGameArea::GetAllInRange', 'kind': 'code',
                'addr': addrs['gair_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32,
                'arg_masks': [None, None, 0, 0, None, 0, 0, None, None],
                'arg_dwords': {2: [0, 4], 5: [0, 4, 8, 12]},
                'default': {'ret': 0,
                            'writes': [(5, [vt, 0, 0, inp['count']])]},
                'inline_ok': True})
    m.add_stub({'name': 'CGameArea::GetAllInRangeBack', 'kind': 'code',
                'addr': addrs['gairb_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32,
                'arg_masks': [None, 0, 0, None, 0, 0, None, None, None],
                'arg_dwords': {1: [0, 4], 4: [0, 4, 8, 12]},
                'default': {'ret': 0,
                            'writes': [(4, [vt, 0, 0, inp['count']])]},
                'inline_ok': True})

    # FrameAdvance through the fake CVidCell: receiver = anim (unmasked,
    # proves the m_animation load).  The vtable slot 0 target is its own
    # stub; the function's own address carries a differently named one --
    # exe `call [eax]` (0x576CC0) and ours must both land on the slot
    # stub, a direct call would record the other name
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': FA_VSTUB, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'FrameAdvance-direct-call', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})

    # exe-only stack-list ctor/dtor: ours inlines both (the ctor's block
    # size store and the dtor's RemoveAll walk stay in the stack lane
    # with head/tail nulled by the stub writes above)
    if side == 'orig':
        m.add_stub({'name': 'CPtrList_Construct', 'kind': 'code',
                    'addr': EXE_LIST_CTOR, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CObList_Destruct', 'kind': 'code',
                    'addr': EXE_LIST_DTOR, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})

    return m
