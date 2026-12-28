"""0x44DC10 CGameAIBase::ExecuteAction() -- dispatch m_curAction.m_actionID
through the giant switch and drive the three share-consuming arms:
290 (attack the share target), 291 (attack the actee object), and
294 (equip the string item on the share target); the stat arms that
hold the share until the tail (287 SetHPPercent, 254 SetHP, 304 AddHP,
318 SetCreatureAreaFlag, 323 WaitAnimation); and the target-less arms
325 SetAreaFlags, 164 / 315 AddExperienceParty and the default arm.

exe: virtual void ExecuteAction() (?ExecuteAction@CGameAIBase@@UAEFXZ,
void return); entry ebx = this, edi = &this->m_curAction (this+0x476,
exe 0x44dc31 region) -- every CAIAction getter runs with ecx = edi, so
the getter offsets below are m_curAction-relative: 0x41E170 GetActee2
`lea eax,[ecx+0x7a]`; 0x41E180 GetSpecifics `mov eax,[ecx+0xb6]`;
0x41E190 GetSpecifics2 `mov eax,[ecx+0xba]`; 0x452B70 GetDest
`lea eax,[ecx+0xca]`; 0x41E1B0 GetString1 (SRET, hidden ptr in edx).
exe literals are frozen (disasm, /tmp/task103a).  Shared tail after
each arm (0x44e1de): test ebp (share target); NULL -> 0x4526f7 done;
bShare [S+0x10] nonzero -> 0x4526ce ReleaseShare(GetId(ebp), TA,
-1) through the inline chitin chain (mov ecx,[0x8cf6dc] ...), zero ->
ReleaseDeny(same args) at 0x59a010; then SetLastActionReturn(esi).
Error coalesce 0x451451 is `mov esi,-2; jmp 0x44e1de` -- the error
path goes THROUGH the release dispatch (share target released even on
error).  ACTION_DONE/ERROR are immediates in the exe (or esi,-1 /
mov esi,-2); ours reads named static const SHORT globals, resolved
live from the map (never literals).

Arms, from the listings: 290 (0x45176d): pTarget =
GetTargetShareType(TYPE_SPRITE) -> nonNULL sets bShare=1 ->
SpellHitEffect@CGameSprite(pTarget, GetDest(), 0, spec, spec2);
container fallback (0x4517b4) looks up TYPE_CONTAINER and calls
SpellHitEffect@CGameContainer(pTarget, pTarget->GetPos(),
pTarget->GetId(), spec, spec2) WITHOUT setting bShare (exe reads the
uninitialized slot in the tail; machine's stack is zero-filled, so
both sides see bShare=0 -> ReleaseDeny -- see expected-verdict note).
291 (0x451805): pTarget = GetTargetShareType(TYPE_SPRITE); bShare=1;
pActee = m_curAction.m_acteeID2.sub_40CB20(this, TYPE_SPRITE, 0)
(0x40cb20 stub, 3 args); pActee NULL or pActee->GetArea() NULL ->
0x451451 error (still releases pTarget); else
SpellHitEffect@CGameSprite(pTarget, pActee->GetPos(), pActee->GetId(),
spec, spec2) + ReleaseShare(GetId(pActee)) at 0x451dc9.  294
(0x451d40): pTarget = GetTargetShareType(TYPE_SPRITE); NULL -> ACTION_DONE
(0x44e1db `or esi,-1` falls into the dispatch, ebp==0 skips release);
else bShare=1; temp = GetString1(); XEquipItem(temp, spec, spec2).

GetTargetShareType (exe 0x45bdd0, REAL both sides, sibling traced in
c45c030) is entered with arg = the type byte read from the frozen
exe globals 0x84c507 (TYPE_SPRITE) / 0x84c502 (TYPE_CONTAINER):
scca0(&m_curAction.m_acteeID, this, 0) -> candidate; non-sprite (its
[vt+4] GetObjectType vs the global) -> join; sprite -> OnList
immunity gate; join STOs the candidate ([this vt+0x70]
SetTargetObject), refetches obj type (second ot call), mismatch ->
inline chitin ReleaseShare + STO(0) + ret 0; equal/0 -> blind gates
at 0x45bee8: gate#1 = [this vt+4] GetObjectType vs TYPE_SPRITE, FAIL
-> jne 0x45c01b = STO(candidate) AGAIN, keep.  Every set plants
this_ot=5 (not a sprite) so gate#1 fails -> keep, and the
portrait/generalState/grid gates behind it (c45c030's gcpn/anim/
CountSquares surface) stay dead -- no stubs needed for them.  The
keep path fires stov TWICE per successful lookup (join + 0x45c01b).

Geometry: this = CGameAIBase, 0x59a window (covers m_nLastActionReturn
at +0x592 exe / ours' live offset; this_class is set, so run.py
field-maps exe->ours member offsets and extends the block to ours'
max member end).  Plants at the m_curAction blob, exe offset AND
ours' live nested offset (layout.nested_offset from the PDB) on BOTH
sides -- ours' CGameAIBase top-level offsets verified equal to exe
(m_curAction 1142, m_nLastActionReturn 1426), but the nested
CAIAction members are compared, not assumed: when a nested offset
diverges the corresponding stub arg gets a fixture-only mask (same
semantic value, different per-side address -- the gcpn [0] precedent)
instead of hiding the difference.  actionID (SHORT) = the arm
selector; specificID/spec2 = 7/9 dwords (exe GetSpecifics/2 read
DWORDs at +0xb6/+0xba); dest = CPoint; m_string1 stays zeroed
(GetString1 is stubbed on both sides, nothing reads the slot).
Share object: vtable at [0], id 0xBEEF at exe +0x5c AND ours' live
m_id, m_pArea at exe +0x12 AND ours' live m_pArea (0x2a00, or 0 for
the area-null set -- read by the REAL GetArea on both sides: exe
0x40cb00 / ours map, [this+0x12]).

Stubs: sub_40CCA0 / sub_40CB20 / OnList / ReleaseShare / ReleaseDeny
/ both SpellHitEffect overloads / GetString1 / XEquipItem as code
hooks at the real addresses (ours reached at its map symbols);
GetObjectType (this and obj), SetTargetObject, GetPos as STUB_PAGE
vstubs planted into the preseeded vtables (thisvt +4/+0x70, objvt
+4/+0x1c).  arg_masks: OnList [0,0] (per-side lea addresses,
c45c030 precedent); GetString1 [None,0] -- this compares clean
(&m_curAction, equal offsets) but the hidden SRET ptr is a per-side
stack temp; scca0/cb20/sheff masks appear only if the live nested
offsets diverge.  GetString1 rets_writes [[(0, [cell])]] writes the
locked-CString data address THROUGH the hidden-ptr slot (machine
writes through stack_args[slot]; the resulting 'stack'-region write
drops out of the compare, strict=False), so XEquipItem's by-value
CString slot arrives as the same preseeded data-cell address on both
sides -- c410b40's locked-CString shape.  g2 seam (c580b30 rule) for
ReleaseShare/ReleaseDeny's `this` -- exe inline [[chitin]+0x1c54],
ours the ds accessor pair -- SAME game address both sides.

Stat arms, from the listings (task 260 read: every one of the 238
dispatch ids, the default arm and both tails ticked against ours; the
sets below are the ones that need no world beyond this fixture).
The share object doubles as the CGameSprite: its base stats block
(exe sprite+0x5a4: m_generalState +0x18, m_hitPoints word +0x1c,
m_flags +0x8), derived block (exe +0x920: m_generalState +0, STAT 1
max hit points +4) and the sequence word (exe +0x5348, 0x453180
`mov ax,[ecx+0x5348]`) are planted on the preseeded heap at each
side's live offsets (CGameSprite offsets + nested members from the
PDB).  preseed_heap blocks are in the state compare, so the stat
stores compare directly, and ReleaseShare's action echoes the hit
points / base flags as they are at release time.
254 SetHP (0x4506cb): NULL -> DONE; bShare=1 BEFORE the dead test
(STATE_DEAD 0x800 in the derived m_generalState -> DONE, share still
released); max = GetAtOffset(1); `spec <= max` is SIGNED (jle) -> hp =
spec, also at equality and for a negative spec (-16 lands as 0xfff0);
else hp = max through a second GetAtOffset.  304 AddHP (0x45074b):
NULL -> DONE; bShare; dead -> DONE; `hp + spec >= max` (jge) -> max,
else hp = (short)(spec + (short)hp).  318 SetCreatureAreaFlag
(0x452575): NULL -> 0x451451 error with NO bShare; bShare=1; spec2 !=
0 -> base m_flags |= spec, else &= ~spec; DONE.  323 WaitAnimation
(0x4525ea): NULL -> ACTION_ERROR; bShare=1; sequence == spec ->
ACTION_INTERRUPTABLE (1, the action stays queued), else DONE.
325 SetAreaFlags (0x45262c): spec2 1 / 2 / 3 -> `and` / `or` / `xor`
DWORD [GetArea()->GetHeader()+0xc] with spec (0x452650 / 0x45267c /
0x4526a5; GetArea 0x40cb00 `mov eax,[ecx+0x12]` and GetHeader
0x68bff0 `mov eax,ecx` are real code on both sides, ours' flags
offset comes from the PDB); any other spec2 leaves the flags; ALWAYS
ACTION_ERROR (esi untouched = entry default -2).  The area header is
a 0x40-byte preseeded block, this->m_pArea (exe +0x12 / ours' live
m_pArea) points at it.  164 / 315: AddExperienceParty(spec, FALSE,
FALSE / TRUE) -> DONE.  Default (0x4526aa):
sError.Format("Error: Action number: %d not implemented" [0x8a7f04],
(SHORT)GetActionID()) -> ACTION_ERROR.  The exe calls CString::Format
0x7faee8 as cdecl (this, literal, movsx id; caller-cleaned); ours
inlines the compat Format template (0x4f8300..0x4f831f) into the
variadic cdecl FormatPrintf with the SAME three stack words, so one
cdecl stub per side compares the literal and the sign-extended id.

exe-only arms NOT driven: the other ~225 switch arms (they need the
game world: areas, inventories, spells, messages); arm 290's
container fallback with nonzero bShare garbage (exe reads an
uninitialized stack slot -- undefined behaviour ours never copies;
machine zero-fill makes both sides take the ReleaseDeny arm, which is
the documented-ours behaviour); the pTarget-NULL probes of arms other
than 254 / 294 (DONE) / 304 (DONE) / 318 / 323 (ACTION_ERROR).

Per-set stub streams (the false-green check): sprite sets run
scca0, ot_obj, onl, stov, ot_obj, ot_this, stov before the arm body
-- if a set's list stops at scca0 the fixture is wrong, not EQUAL.
Reach: --verbose must show every claimed call in BOTH call lists.

Precedents: c45c030 (this exact GetTargetShareType fixture, vstub
pattern, g2 seam, symmetric this_init re-snapshot), c410b40
(rets_writes-through-stack-arg, locked CString), c405f60 (live
our_offsets dual plants).

Expected verdict: EQUAL per set -- the only this-window store is
m_nLastActionReturn (field-mapped; 0, 1 (323 playing), -2 or -1 per
set); the stat arms also store the hit points word or the base flags
dword of the sprite block and 325 the area header flags dword (all
preseeded-heap writes, in the compare); everything else is the stub
raw-arg streams; 'void' return so the exe's /GS epilogue eax noise is
out of scope.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAIBase::ExecuteAction',
    'short': 'CGameAIBase::ExecuteAction',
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
        'cb20_orig': 0x40CB20,
        'cb20_ours': ('map',
                      '?sub_40CB20@CAIObjectType@@QBEPAVCGameObject@@'
                      'PAVCGameAIBase@@EH@Z'),
        'onl_orig': 0x4E6FB0,
        'onl_ours': ('map', '?OnList@CImmunitiesAIType@@QAEHABVCAIObjectType@@@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'rdn_orig': 0x59A010,
        'rdn_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'sheffsp_orig': 0x7624F0,
        'sheffsp_ours': ('map',
                         '?SpellHitEffect@CGameSprite@@QAEFPAVCGameAIBase@@'
                         'ABVCPoint@@HIH@Z'),
        'sheffct_orig': 0x482040,
        'sheffct_ours': ('map',
                         '?SpellHitEffect@CGameContainer@@QAEFPAVCGameAIBase@@'
                         'ABVCPoint@@HIH@Z'),
        'gs1_orig': 0x41E1B0,
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'xeq_orig': 0x7625F0,
        'xeq_ours': ('map', '?XEquipItem@CGameSprite@@QAEFVCString@@HH@Z'),
        'aep_orig': 0x5C0BB0,
        'aep_ours': ('map', '?AddExperienceParty@CInfGame@@QAEHIEE@Z'),
        # The default arm's sError.Format: the exe calls MFC's variadic
        # cdecl Format(LPCTSTR, ...) with `this` pushed first (3 stack
        # args, caller-cleaned).  Ours inlines the compat CString::Format
        # template (the map's out-of-line ??$Format@F@ copy 0x4E58F0 is
        # NOT what ExecuteAction calls: 0x4F8300..0x4F831F is the inlined
        # body) and lands in the variadic cdecl FormatPrintf(fmt, ...)
        # with the SAME shape: push id; push fmt; push &sError; call
        # 0x411AF4 -> 0x98A0B0; add esp,0x10.
        'fmt_orig': 0x7FAEE8,
        'fmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        # Frozen exe globals (in-image bytes) vs ours' named static
        # const BYTE globals resolved live from the map.
        'spr_orig': 0x84C507,
        'spr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'cont_orig': 0x84C502,
        'cont_ours': ('map', '?TYPE_CONTAINER@CGameObject@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

# exe m_curAction-relative offsets: frozen disasm of the CAIAction
# getters (0x41E170 lea +0x7a, 0x41E180 +0xb6, 0x41E190 +0xba,
# 0x452B70 lea +0xca).
A2_X, SP_X, SP2_X, DST_X = 0x7A, 0xB6, 0xBA, 0xCA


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

    # exe top-level offsets come from the header set run.py resolved
    # (this_class); ours from the live PDB.  Equal -> strict compare,
    # divergent -> fixture-only mask on that stub's this.
    exe_off = ctx['off']['orig']
    cur_x = exe_off['m_curAction']
    cur_u = ab['m_curAction'][0]
    act_u = nested('m_actionID')
    actee_u = nested('m_acteeID')
    a2_u = nested('m_acteeID2')
    sp_u = nested('m_specificID')
    sp2_u = nested('m_specificID2')
    dst_u = nested('m_dest')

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
        spr, cont, ta = 0x84C507, 0x84C502, 0x851873
    else:
        spr = addrs['spr_ours']
        cont = addrs['cont_ours']
        ta = addrs['ta_ours']
    m.uc.mem_write(spr, bytes([0x31]))
    m.uc.mem_write(cont, bytes([0x11]))
    m.uc.mem_write(ta, bytes([0]))

    ot_this = STUB_PAGE + 0x00           # GetObjectType on this
    ot_obj = STUB_PAGE + 0x20            # GetObjectType on share obj
    stov = STUB_PAGE + 0x40              # SetTargetObject
    posv = STUB_PAGE + 0x60              # GetPos

    # Preseeded heap, IDENTICAL order both sides: this vtable (+4
    # GetObjectType, +0x70 SetTargetObject), share-object vtable (+4
    # GetObjectType, +0x1c GetPos), the share object (vtable, id at
    # exe +0x5c AND ours' live m_id, m_pArea at exe +0x12 AND ours'
    # live m_pArea), the CPoint the GetPos stub hands back, and the
    # locked-CString substrate for GetString1's SRET cell (value =
    # data offset +12 after the VC6 CStringData header).
    vt = bytearray(0x80)
    vt[4:8] = struct.pack('<I', ot_this)
    vt[0x70:0x74] = struct.pack('<I', stov)
    thisvt = m.preseed_heap(0x80, bytes(vt), 0)
    ovt = bytearray(0x20)
    ovt[4:8] = struct.pack('<I', ot_obj)
    ovt[0x1C:0x20] = struct.pack('<I', posv)
    objvt = m.preseed_heap(0x20, bytes(ovt), 0)
    sb = bytearray(max(0x70, off_id['m_id'][0] + 4,
                       off_id['m_pArea'][0] + 4))
    sb[0:4] = struct.pack('<I', objvt)
    sb[0x5C:0x60] = struct.pack('<i', inp['id'])
    sb[off_id['m_id'][0]:off_id['m_id'][0] + 4] = struct.pack('<i', inp['id'])
    sb[0x12:0x16] = struct.pack('<i', inp['area'])
    sb[off_id['m_pArea'][0]:off_id['m_pArea'][0] + 4] = \
        struct.pack('<i', inp['area'])
    # SetHPPercent (287) reads and writes the sprite's own stats: the base
    # (exe 0x453190) and derived (0x4531A0) blocks, each at its side's offset.
    # Same for SetHP (254) / AddHP (304), and SetCreatureAreaFlag (318)
    # (base m_flags dword, exe base+8) and WaitAnimation (323) (exe
    # 0x453180 GetSequence `mov ax,[ecx+0x5348]`).
    hp_at = flags_at = seq_at = None
    if 'hp' in inp or 'flags' in inp or 'seq' in inp:
        if side == 'orig':
            base, deriv, seq = 0x5A4, 0x920, 0x5348
            gs_b, hp_b, gs_d, max_d, fl_b = 0x18, 0x1C, 0x0, 0x4, 0x8
        else:
            so = layout.our_offsets(pdb, 'CGameSprite')
            base, deriv = so['m_baseStats'][0], so['m_derivedStats'][0]
            seq = so['m_nSequence'][0]
            no = lambda *q: layout.nested_offset(pdb, 'CGameSprite', q)
            gs_b = no('m_baseStats', 'm_generalState') - base
            hp_b = no('m_baseStats', 'm_hitPoints') - base
            fl_b = no('m_baseStats', 'm_flags') - base
            gs_d = no('m_derivedStats', 'm_generalState') - deriv
            max_d = no('m_derivedStats', 'm_nMaxHitPoints') - deriv
        sb.extend(bytes((max(len(sb), seq + 4, 0x2000)) - len(sb)))
        struct.pack_into('<I', sb, base + gs_b, 0)
        struct.pack_into('<I', sb, deriv + gs_d, inp.get('state', 0))
        struct.pack_into('<h', sb, deriv + max_d, inp.get('maxhp', 0))
        if 'hp' in inp:
            struct.pack_into('<h', sb, base + hp_b, inp['hp'])
            hp_at = base + hp_b
        if 'flags' in inp:
            struct.pack_into('<I', sb, base + fl_b, inp['flags'])
            flags_at = base + fl_b
        if 'seq' in inp:
            struct.pack_into('<h', sb, seq, inp['seq'])
            seq_at = seq
    spr = m.preseed_heap(len(sb), bytes(sb), 0)
    # SetAreaFlags (325): this->GetArea()->GetHeader()->m_flags.  The exe's
    # GetHeader (0x68BFF0) is `mov eax,ecx; ret` (flags at area+0xc); ours
    # returns &m_header.  Real code on both sides.
    if 'areaflags' in inp:
        hdr = bytearray(0x40)
        struct.pack_into('<I', hdr, 0xC, inp['areaflags'])
        if side == 'ours':
            fo = layout.our_offsets(pdb, 'CGameArea')['m_header'][0] + \
                layout.our_offsets(pdb, 'CAreaFileHeader')['m_flags'][0]
            struct.pack_into('<I', hdr, fo, inp['areaflags'])
        aflags_at = m.preseed_heap(len(hdr), bytes(hdr), 0) + 0xC
    else:
        aflags_at = None
    cpt = m.preseed_heap(8, struct.pack('<ii', 0x60, 0x70), 0)
    cdata = inp['cstr']
    blob = struct.pack('<iii', -1, len(cdata), len(cdata)) + cdata + b'\x00'
    cell = m.preseed_heap(len(blob), blob, 0) + 12

    # this-window plants: vtable, the m_curAction blob at the exe
    # offset AND ours' live nested offset (dual plants, identical
    # bytes -- per-side reads land on the same values), and id.
    w = m.uc.mem_write
    w(this_addr, struct.pack('<I', thisvt))
    w(this_addr + cur_x, struct.pack('<h', inp['action']))
    w(this_addr + cur_u, struct.pack('<h', inp['action']))
    for xo, uo, val in ((SP_X, sp_u, inp['spec']),
                        (SP2_X, sp2_u, inp['spec2'])):
        w(this_addr + cur_x + xo, struct.pack('<I', val))
        w(this_addr + cur_u + uo, struct.pack('<I', val))
    dx, dy = inp['dest']
    w(this_addr + cur_x + DST_X, struct.pack('<ii', dx, dy))
    w(this_addr + cur_u + dst_u, struct.pack('<ii', dx, dy))
    w(this_addr + 0x5C, struct.pack('<i', inp['id']))
    w(this_addr + off_id['m_id'][0], struct.pack('<i', inp['id']))
    if aflags_at is not None:
        # this->m_pArea = the header block (exe +0x12 AND ours' live offset).
        w(this_addr + 0x12, struct.pack('<I', aflags_at - 0xC))
        w(this_addr + off_id['m_pArea'][0], struct.pack('<I', aflags_at - 0xC))
    # Symmetric re-snapshot: Machine._build snaps the compare buffers
    # at construction, so both sides re-snapshot AFTER planting.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # Fixture-only masks when ours' nested CAIAction layout diverges
    # from the exe's (per-side different ADDRESS, same semantic value).
    # cb20 slot 2 (BYTE type param) gets the byte-width mask too: the
    # exe xor-extends before pushing TYPE_SPRITE (0x451805
    # `xor eax,eax; mov al,[0x84c507]`) while ours pushes stale upper
    # bits from a bare `mov al`.
    scca_masks = [0, None, None] if cur_u + actee_u != cur_x + 0x3E else None
    cb20_masks = [0, None, 0xFF, None] if cur_u + a2_u != cur_x + A2_X \
        else [None, None, 0xFF, None]
    sheff_masks = [None, 0, None, None, None] \
        if cur_u + dst_u != cur_x + DST_X else None

    scca0 = {'name': 'CAIObjectType::sub_40CCA0', 'kind': 'code',
             'addr': addrs['scca0_' + side], 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'default': {'ret': spr}}
    if inp.get('scca_rets') is not None:
        scca0['rets'] = [0 if r == 0 else spr for r in inp['scca_rets']]
    if scca_masks:
        scca0['arg_masks'] = scca_masks
    m.add_stub(scca0)
    cb20 = {'name': 'CAIObjectType::sub_40CB20', 'kind': 'code',
            'addr': addrs['cb20_' + side], 'conv': 'thiscall',
            'nargs': 3, 'pop': 12, 'default': {'ret': spr}}
    if cb20_masks:
        cb20['arg_masks'] = cb20_masks
    m.add_stub(cb20)
    m.add_stub({'name': 'CImmunitiesAIType::OnList', 'kind': 'code',
                'addr': addrs['onl_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': inp['onlist']}})
    # THREAD_ASYNCH is a BYTE parameter: the exe xor-extends before the
    # push (0x451805-shape) while ours' codegen does `mov al,[x]` into an
    # EAX that still holds the object-array pointer, so the recorded
    # upper 24 bits are stale garbage on ours only.  Compare the
    # argument at byte width (machine.py's arg_masks purpose).
    ta_mask = [None, None, 0xFF, None]
    rs = {'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
          'addr': addrs['rs_' + side], 'conv': 'thiscall',
          'nargs': 3, 'pop': 12, 'arg_masks': ta_mask,
          'default': {'ret': 0}}
    if hp_at is not None or flags_at is not None:
        # The hit points / base flags as they are when the target is
        # released (the preseed heap is in the state compare too).
        def _rs_action(mach, raw):
            rec = ['0x%x' % raw[1], '0x%x' % (raw[2] & 0xFF), '0x%x' % raw[3]]
            if hp_at is not None:
                rec.append(('hit points',
                            struct.unpack('<h', mach.uc.mem_read(spr + hp_at, 2))[0]))
            if flags_at is not None:
                rec.append(('base flags',
                            struct.unpack('<I', mach.uc.mem_read(spr + flags_at, 4))[0]))
            return 0, rec
        rs['action'] = _rs_action
    m.add_stub(rs)
    m.add_stub({'name': 'CInfGame::AddExperienceParty', 'kind': 'code',
                'addr': addrs['aep_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    # Default arm's Format: compared by CONTENT (format literal + the
    # sign-extended id); exe `movsx eax,ax` vs ours' `cwde` in the inlined
    # template (see CASE['extra']).
    def _fmt_action(mach, raw):
        aid = struct.unpack('<h', struct.pack('<H', raw[2] & 0xFFFF))[0]
        return 0, ['fmt ' + mach._cstr_at(raw[1]), ('action id', aid)]
    m.add_stub({'name': 'CString::Format', 'kind': 'code',
                'addr': addrs['fmt_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'action': _fmt_action})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rdn_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': ta_mask,
                'default': {'ret': 0}})
    sheff = {'name': 'CGameSprite::SpellHitEffect', 'kind': 'code',
             'addr': addrs['sheffsp_' + side], 'conv': 'thiscall',
             'nargs': 5, 'pop': 20, 'default': {'ret': 0}}
    if sheff_masks:
        sheff['arg_masks'] = sheff_masks
    m.add_stub(sheff)
    sheff_ct = {'name': 'CGameContainer::SpellHitEffect', 'kind': 'code',
                'addr': addrs['sheffct_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 20, 'default': {'ret': 0}}
    if sheff_masks:
        sheff_ct['arg_masks'] = sheff_masks
    m.add_stub(sheff_ct)
    m.add_stub({'name': 'CAIAction::GetString1', 'kind': 'code',
                'addr': addrs['gs1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # this = &m_curAction (equal offsets, compares clean);
                # the hidden SRET ptr is a per-side stack temp -- mask
                # it and hand back the same locked-CString cell via
                # rets_writes through the slot (c410b40 shape).
                'arg_masks': [None, 0],
                'default': {'ret': 0},
                'rets_writes': [[(0, [cell])]]})
    m.add_stub({'name': 'CGameSprite::XEquipItem', 'kind': 'code',
                'addr': addrs['xeq_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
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
    m.add_stub({'name': 'CGameSprite::GetPos', 'kind': 'code',
                'addr': posv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': cpt}})
    return m


W = dict(action=290, onlist=0, this_ot=5, obj_ot=0x31,
         obj_rets=[0x31, 0x31], scca_rets=None, area=0x2A00,
         spec=7, spec2=9, dest=(0x60, 0x70), id=0xBEEF, cstr=b'AXE1')

SETS = {
    # Arm 290, sprite share kept: sheff_sp(pTarget, &dest, 0, 7, 9),
    # tail releases the share (bShare=1), SLAR(0).
    'a290-sprite-hit': dict(W),
    # Arm 290 container fallback: sprite lookup NULL (STO(0) twice),
    # container lookup keeps, sheff_ct fires; the exe never stores
    # bShare in this arm -- both sides read the machine's zero fill ->
    # ReleaseDeny in the tail (documented-ours behaviour for the exe's
    # uninitialized-slot read).
    'a290-container': dict(W, scca_rets=[0, 'spr'], obj_rets=[0x11, 0x11],
                           obj_ot=0x11),
    # Arm 291 happy path: pActee = cb20(spr), area ok, sheff_sp with
    # pActee's pos/id, actee release + share release (rs twice).
    'a291-hit': dict(W, action=291),
    # Arm 291, pActee->GetArea() NULL -> error coalesce 0x451451
    # (esi=-2) which falls INTO the release dispatch: share still
    # released, SLAR(-2), no sheff.
    'a291-area-null': dict(W, action=291, area=0),
    # Arm 294 happy path: GetString1 SRET fills the locked CString
    # cell, XEquipItem(temp, 7, 9), tail releases the share, SLAR(0).
    'a294-hit': dict(W, action=294),
    # Arm 294, share lookup NULL -> STO(0) twice -> ACTION_DONE
    # (esi=-1) straight through the dispatch with ebp==0: SLAR(-1),
    # no release, no xeq.
    'a294-notarget': dict(W, action=294, scca_rets=[0], obj_rets=[]),
    # Arm 287 (SetHPPercent): the products of two floats are exact on the
    # x87 stack, so 35 percent of 100 truncates to 34.
    'a287-max-35': dict(W, action=287, spec=35, spec2=0, hp=10, maxhp=100, state=0),
    'a287-max-50': dict(W, action=287, spec=50, spec2=0, hp=10, maxhp=80, state=0),
    'a287-already-above': dict(W, action=287, spec=35, spec2=0, hp=35, maxhp=100, state=0),
    'a287-current-35': dict(W, action=287, spec=35, spec2=1, hp=100, maxhp=120, state=0),
    'a287-over-100': dict(W, action=287, spec=250, spec2=0, hp=10, maxhp=57, state=0),
    'a287-negative': dict(W, action=287, spec=0xFFFFFFFB, spec2=1, hp=40, maxhp=57, state=0),
    'a287-dead': dict(W, action=287, spec=50, spec2=0, hp=1, maxhp=57, state=0x800),
    # Arm 254 (SetHP, 0x4506CB): specifics > max -> the max (read a second
    # time at 0x450728), else the specifics as a word; dead target untouched.
    'a254-clamp': dict(W, action=254, spec=150, hp=10, maxhp=100, state=0),
    'a254-set': dict(W, action=254, spec=30, hp=10, maxhp=100, state=0),
    'a254-equal': dict(W, action=254, spec=100, hp=10, maxhp=100, state=0),
    'a254-negative': dict(W, action=254, spec=0xFFFFFFF0, hp=10, maxhp=100, state=0),
    'a254-dead': dict(W, action=254, spec=30, hp=10, maxhp=100, state=0x800),
    'a254-notarget': dict(W, action=254, scca_rets=[0], obj_rets=[]),
    # Arm 304 (AddHP, 0x45074B): hp + specifics >= max -> the max, else the
    # truncated word sum; dead target untouched.
    'a304-add-clamp': dict(W, action=304, spec=20, hp=90, maxhp=100, state=0),
    'a304-add': dict(W, action=304, spec=20, hp=50, maxhp=100, state=0),
    'a304-equal': dict(W, action=304, spec=20, hp=80, maxhp=100, state=0),
    'a304-negative': dict(W, action=304, spec=0xFFFFFFF6, hp=50, maxhp=100, state=0),
    'a304-dead': dict(W, action=304, spec=20, hp=50, maxhp=100, state=0x800),
    'a304-notarget': dict(W, action=304, scca_rets=[0], obj_rets=[]),
    # Arm 318 (SetCreatureAreaFlag, 0x452575): specifics2 selects OR / AND NOT
    # of the base m_flags; no target -> error without releasing.
    'a318-flag-set': dict(W, action=318, spec=0x11, spec2=1, hp=10, maxhp=100,
                          state=0, flags=0xF0),
    'a318-flag-clear': dict(W, action=318, spec=0x11, spec2=0, hp=10, maxhp=100,
                            state=0, flags=0xF0),
    'a318-notarget': dict(W, action=318, scca_rets=[0], obj_rets=[]),
    # Arm 323 (WaitAnimation, 0x4525EA): sequence == specifics keeps the
    # action running (interruptable), anything else ends it.
    'a323-playing': dict(W, action=323, spec=7, spec2=0, seq=7),
    'a323-finished': dict(W, action=323, spec=7, spec2=0, seq=8),
    'a323-notarget': dict(W, action=323, scca_rets=[0], obj_rets=[]),
    # Arm 325 (SetAreaFlags, 0x45262C): specifics2 1/2/3 = AND / OR / XOR on
    # the area header flags, other values leave them; always an error return.
    'a325-and': dict(W, action=325, spec=0x0F0F0F0F, spec2=1, areaflags=0x12345678),
    'a325-or': dict(W, action=325, spec=0x0F0F0F0F, spec2=2, areaflags=0x12345678),
    'a325-xor': dict(W, action=325, spec=0x0F0F0F0F, spec2=3, areaflags=0x12345678),
    'a325-noop': dict(W, action=325, spec=0x0F0F0F0F, spec2=4, areaflags=0x12345678),
    # Arms 164 / 315: AddExperienceParty(specifics, FALSE, FALSE / TRUE).
    'a164-xp': dict(W, action=164, spec=250),
    'a315-xp-cr': dict(W, action=315, spec=250),
    # Default arm (0x4526AA): Format("... %d not implemented", id), error.
    'adefault-unknown': dict(W, action=400),
}
