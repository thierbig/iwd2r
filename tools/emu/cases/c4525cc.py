"""0x4525CC CGameAIBase::WaitAnimation() -- ACTION 323 WaitAnimation.

0x4525CC is NOT a function start: the address falls inside
CGameAIBase::ExecuteAction (0x44DC10), at the end of case 318
SetCreatureAreaFlag's clear-flag branch; the WaitAnimation work it
anchors is case 323's body at 0x4525EA-0x45262C, entered only through
the switch dispatch (parity waiver in docs/evidence/4525CC.md).  The
fork factored that body into the named helper WaitAnimation and the
marker audits keep the imprecise address, so this case drives the
ExecuteAction ENTRY (exe 0x44DC10, ours map ?ExecuteAction@CGameAIBase@@UAEFXZ)
with m_curAction.m_actionID = 0x143 planted, per the survey's
prescription.

exe case 323 (frozen disasm): xor edx,edx / mov dl,[0x84c507]
(TYPE_SPRITE) / mov ecx,ebx / push edx / call 0x45bdd0
GetTargetShareType (REAL code both sides -- the c45c030/c44dc10
fixture walks scca0 -> ot vcall -> OnList -> double SetTargetObject
join/keep on the planted vstubs); mov ebp,eax; test/je 0x4526f7 keeps
esi at the entry default -2 (ACTION_ERROR) and jumps STRAIGHT to the
SetLastActionReturn store (no release: ebp==0); else bShare
[esp+0x10]=1 at 0x452606, call 0x453180 = CGameSprite::GetSequence
(SHORT in ax), mov ecx,edi (&m_curAction), movsx esi,ax, call 0x41E180
= CAIAction::GetSpecifics (LONG in eax), then the MSVC boolean
sub/neg/sbb/and -2/inc == (seq==spec) ? 1 : -1 and jmp 0x44e1de into
the shared release dispatch (bShare -> ReleaseShare(id, TA, -1) then
the SLAR store).  ours: case 323 (src/CGameAIBase.cpp) calls the same
real GetTargetShareType then the factored helper
`pTarget->GetSequence() == m_curAction.GetSpecifics() ?
ACTION_INTERRUPTABLE : ACTION_DONE`; ACTION_INTERRUPTABLE is a named
static const SHORT = 1 (src/CGameAIBase.cpp:49), ACTION_DONE/-1 and
ACTION_ERROR/-2 are the same named constants (values pinned by the
c44dc10 runtime writes).

Both getters are out-of-line on BOTH sides (ours' map:
?GetSequence@CGameSprite@@QAEFXZ 0x5c8500,
?GetSpecifics@CAIAction@@QBEHXZ 0x46b1d0 -- LONG is ours' 32-bit int
typedef, hence the H), so both are stubbed at the real addresses and
the sets control seq/spec independently.  The m_curAction.m_specificID
field is still planted on both sides so an interception failure shows
up as an argument-stream DIFF, not a garbage comparison.

Geometry: identical to c44dc10 (this = CGameAIBase 0x59a window,
field_mapped; the m_curAction blob planted at the exe offset AND ours'
live nested offset; share object preseeded with id 0xBEEF at exe +0x5c
AND ours' live m_id, m_pArea 0x2a00 at exe +0x12 AND ours' live
m_pArea).  g2 seam for ReleaseShare/ReleaseDeny's this.  arg_masks:
OnList [0,0] (per-side lea addresses); scca0 slot 0 masked to 0 when
ours' nested m_acteeID offset diverges (per-side address, same field);
GetSpecifics this masked to 0 when ours' m_curAction top-level offset
diverges (it does not today); rs/rdn slot 2 at byte width (the
THREAD_ASYNCH stale-upper-bits divergence documented in c44dc10).

Per-set stub streams (the false-green check): resolved sets run
scca0, ot_obj, onl, stov, ot_obj, ot_this, stov, gseq, gspec, rs in
order -- a set stopping at scca0 means the fixture is wrong, not
EQUAL.  Reach: --verbose must show every claimed call in BOTH lists.

The compare's widths are DRIVEN (task 260): 0x452615 `movsx esi,ax`
reads only the low word of GetSequence's eax, sign-extended, and
0x45261D `sub esi,eax` takes the WHOLE specifics dword (GetSpecifics
returns LONG).  wa-negative-equal (seq 0x8000, spec 0xFFFF8000 ->
SLAR 1), wa-negative-differs (seq 0x8000, spec 0x8000 -> SLAR -1),
wa-seq-high-garbage (seq 0xDEAD0009, spec 9 -> SLAR 1: the stale high
word is ignored), wa-spec-high-word (seq 9, spec 0x10009 -> SLAR -1:
the specifics are not cut to a word).  All four EQUAL with the stores
above; they add no block (the arms are the same two).

exe-only arms NOT driven: every other switch arm of ExecuteAction
(c44dc10 covers 254/287/290/291/294/304/318/325/164/315/default and
the shared tails).

Expected verdict: EQUAL per set -- the only this-window store is
m_nLastActionReturn (field-mapped WORD: 1, -1, or -2 per set),
everything else is the stub raw-arg streams; 'void' return so the
epilogue eax noise is out of scope.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAIBase::WaitAnimation',
    'short': 'CGameAIBase::WaitAnimation (ExecuteAction arm 323)',
    # Interior address: the case is keyed at 0x4525CC (the TSV row and
    # the evidence document) but drives the ExecuteAction entry.
    'exe': 0x44DC10,
    'ours': 'CGameAIBase::ExecuteAction',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x59A,
    'members': (),
    'field_mapped': True,
    'extra': {
        'scca0_orig': 0x40CCA0,
        'scca0_ours': ('map',
                       '?sub_40CCA0@CAIObjectType@@QBEPAVCGameObject@@'
                       'PAVCGameAIBase@@H@Z'),
        'onl_orig': 0x4E6FB0,
        'onl_ours': ('map', '?OnList@CImmunitiesAIType@@QAEHABVCAIObjectType@@@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'rdn_orig': 0x59A010,
        'rdn_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'gseq_orig': 0x453180,
        'gseq_ours': ('map', '?GetSequence@CGameSprite@@QAEFXZ'),
        'gspec_orig': 0x41E180,
        'gspec_ours': ('map', '?GetSpecifics@CAIAction@@QBEHXZ'),
        # Frozen exe globals (in-image bytes) vs ours' named static
        # const BYTE globals resolved live from the map.
        'spr_orig': 0x84C507,
        'spr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

# exe m_curAction-relative offset of m_specificID: frozen disasm of
# CAIAction::GetSpecifics (0x41E180 `mov eax,[ecx+0xb6]`).
SP_X = 0xB6


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    import g2

    BLK_PTR[0] = BLK_LO
    g2.AUX_PTR[0] = g2.AUX_LO

    import layout
    pdb = Path(ctx['pdb'])
    off_id = layout.our_offsets(pdb, 'CGameObject')
    ab = layout.our_offsets(pdb, 'CGameAIBase')

    def nested(member):
        # nested_offset returns a plain byte offset (int).
        return layout.nested_offset(pdb, 'CGameAIBase',
                                    ('m_curAction', member))

    exe_off = ctx['off']['orig']
    cur_x = exe_off['m_curAction']
    cur_u = ab['m_curAction'][0]
    actee_u = nested('m_acteeID')
    sp_u = nested('m_specificID')

    this_addr = blk_alloc(0x59A)

    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x59A, [])

    # G2 seam: ReleaseShare/ReleaseDeny `this` = the game's
    # CGameObjectArray-owning CInfGame, SAME address both sides.
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None
    g2.plant_g2(m, side, addrs, game, chitin,
                {'tstop': 0, 'tcast': 0}, offs=offs)

    if side == 'orig':
        spr, ta = 0x84C507, 0x851873
    else:
        spr = addrs['spr_ours']
        ta = addrs['ta_ours']
    m.uc.mem_write(spr, bytes([0x31]))
    m.uc.mem_write(ta, bytes([0]))

    ot_this = STUB_PAGE + 0x00           # GetObjectType on this
    ot_obj = STUB_PAGE + 0x20            # GetObjectType on share obj
    stov = STUB_PAGE + 0x40              # SetTargetObject

    # Preseeded heap, IDENTICAL order both sides: this vtable (+4
    # GetObjectType, +0x70 SetTargetObject) and the share object
    # (vtable, id at exe +0x5c AND ours' live m_id, m_pArea at exe
    # +0x12 AND ours' live m_pArea).
    vt = bytearray(0x80)
    vt[4:8] = struct.pack('<I', ot_this)
    vt[0x70:0x74] = struct.pack('<I', stov)
    thisvt = m.preseed_heap(0x80, bytes(vt), 0)
    ovt = bytearray(0x20)
    ovt[4:8] = struct.pack('<I', ot_obj)
    objvt = m.preseed_heap(0x20, bytes(ovt), 0)
    sb = bytearray(max(0x70, off_id['m_id'][0] + 4,
                       off_id['m_pArea'][0] + 4))
    sb[0:4] = struct.pack('<I', objvt)
    sb[0x5C:0x60] = struct.pack('<i', inp['id'])
    sb[off_id['m_id'][0]:off_id['m_id'][0] + 4] = struct.pack('<i', inp['id'])
    sb[0x12:0x16] = struct.pack('<i', inp['area'])
    sb[off_id['m_pArea'][0]:off_id['m_pArea'][0] + 4] = \
        struct.pack('<i', inp['area'])
    spr = m.preseed_heap(len(sb), bytes(sb), 0)

    # this-window plants: vtable, the action selector and the
    # specifics dword at the exe offset AND ours' live nested offset
    # (dual plants, identical bytes), and id.  GetSequence and
    # GetSpecifics are stubbed, so the specifics plant only keeps an
    # interception failure honest (arg DIFF, not garbage-equals-garbage).
    w = m.uc.mem_write
    w(this_addr, struct.pack('<I', thisvt))
    w(this_addr + cur_x, struct.pack('<h', inp['action']))
    w(this_addr + cur_u, struct.pack('<h', inp['action']))
    w(this_addr + cur_x + SP_X, struct.pack('<I', inp['spec']))
    w(this_addr + cur_u + sp_u, struct.pack('<I', inp['spec']))
    w(this_addr + 0x5C, struct.pack('<i', inp['id']))
    w(this_addr + off_id['m_id'][0], struct.pack('<i', inp['id']))
    # Symmetric re-snapshot: Machine._build snaps the compare buffers
    # at construction, so both sides re-snapshot AFTER planting.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # Fixture-only masks when ours' layout diverges from the exe's
    # (per-side different ADDRESS, same semantic value).
    scca_masks = [0, None, None] if cur_u + actee_u != cur_x + 0x3E else None
    gspec_masks = [0] if cur_u != cur_x else None

    scca0 = {'name': 'CAIObjectType::sub_40CCA0', 'kind': 'code',
             'addr': addrs['scca0_' + side], 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'default': {'ret': spr}}
    if inp.get('scca_rets') is not None:
        scca0['rets'] = [0 if r == 0 else spr for r in inp['scca_rets']]
    if scca_masks:
        scca0['arg_masks'] = scca_masks
    m.add_stub(scca0)
    m.add_stub({'name': 'CImmunitiesAIType::OnList', 'kind': 'code',
                'addr': addrs['onl_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': inp['onlist']}})
    # THREAD_ASYNCH is a BYTE parameter: the exe xor-extends before the
    # push (0x451805-shape) while ours' codegen does `mov al,[x]` into
    # a dirty EAX, so the recorded upper 24 bits are stale garbage on
    # ours only.  Compare the argument at byte width (machine.py's
    # arg_masks purpose -- the c44dc10 finding).
    ta_mask = [None, None, 0xFF, None]
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': ta_mask,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rdn_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': ta_mask,
                'default': {'ret': 0}})
    gseq = {'name': 'CGameSprite::GetSequence', 'kind': 'code',
            'addr': addrs['gseq_' + side], 'conv': 'thiscall',
            'nargs': 0, 'pop': 0, 'default': {'ret': inp['seq']}}
    m.add_stub(gseq)
    gspec = {'name': 'CAIAction::GetSpecifics', 'kind': 'code',
             'addr': addrs['gspec_' + side], 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'default': {'ret': inp['spec']}}
    if gspec_masks:
        gspec['arg_masks'] = gspec_masks
    m.add_stub(gspec)
    m.add_stub({'name': 'CGameObject::GetObjectType(this)', 'kind': 'code',
                'addr': ot_this, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['this_ot']}})
    m.add_stub({'name': 'CGameObject::GetObjectType(obj)', 'kind': 'code',
                'addr': ot_obj, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['obj_ot']},
                'rets': list(inp['obj_rets'])})
    m.add_stub({'name': 'CGameAIBase::SetTargetObject', 'kind': 'code',
                'addr': stov, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side == 'orig':
        # VC6 CString release: the shared epilogue's stack-CString dtor
        # (0x7fcc1a) decrements the buffer refcount through the KERNEL32
        # IAT slot 0x847140; left unbound it jumps through file-image
        # junk into a neighbouring function's tail (0x4a37ea) and faults
        # in AddMessage.  ret 1 = "still shared", so the free path stays
        # dead and the dtor returns cleanly.  (c487d10 precedent; ours
        # has no InterlockedDecrement import -- the intrinsic inlines to
        # lock dec.)
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': 0x847140, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 1}})
    return m


W = dict(action=323, onlist=0, this_ot=5, obj_ot=0x31,
         obj_rets=[0x31, 0x31], scca_rets=None, area=0x2A00,
         spec=9, seq=9, id=0xBEEF)

SETS = {
    # Sequence matches specifics: (seq==spec) -> ACTION_INTERRUPTABLE
    # (1); the tail releases the share (bShare=1), SLAR(1).
    'wa-hit': dict(W),
    # Sequence differs -> ACTION_DONE (-1); same stream, SLAR(-1).
    'wa-done': dict(W, seq=11),
    # Share lookup NULL -> je 0x4526f7 keeps the entry default -2
    # (ACTION_ERROR) and skips the release (ebp==0): SLAR(-2), no
    # gseq/gspec/rs.
    'wa-notarget': dict(W, scca_rets=[0], obj_rets=[]),
    # 0x452615 `movsx esi,ax`: only the LOW WORD of GetSequence's eax
    # is read, sign-extended, and the 0x45261D `sub esi,eax` compares
    # it as a LONG with the WHOLE specifics dword.  Equal as negative
    # shorts -> INTERRUPTABLE.
    'wa-negative-equal': dict(W, seq=0x8000, spec=0xFFFF8000),
    # -32768 against +32768: same bits, different LONGs -> DONE.
    'wa-negative-differs': dict(W, seq=0x8000, spec=0x00008000),
    # Stale high word in eax is ignored by the movsx: 9 == 9.
    'wa-seq-high-garbage': dict(W, seq=0xDEAD0009, spec=9),
    # The specifics are not cut to a word: 9 != 0x10009 -> DONE.
    'wa-spec-high-word': dict(W, seq=9, spec=0x10009),
    # OnList immunity gate nonzero: the lookup hands back NULL through
    # its own release path -> ACTION_ERROR, no gseq/gspec/rs.
    'wa-immune': dict(W, onlist=1),
}
