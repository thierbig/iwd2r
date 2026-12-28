"""CGameAIBase::EvaluateStatusTrigger (exe 0x453840) - BOOL(const CAITrigger&).

Commit-1 arms (dispatch + number-only compares):
- 0x4023 True: return TRUE (direct return through the local dtors).
- 0x4030 / 0x40C8 False, HasInnateAbility: bResult = FALSE.
- unknown id: 0x4001 is below the exe dispatch byte table 0x45B0C4
  (which indexes 0x400A-0x40F7 into jump table 0x45AE40) and 0x40F8 is
  one past its end -- both fall into the default arm, FALSE.
- 0x4010/11/12 HP/HPGT/HPLT: GetTriggerSprite (vtable slot 0x29, byte
  offset 0xA4) yields the cause sprite; NULL leaves through the exe's
  early epilogue 0x45AB7A (FALSE, nothing released).  Otherwise
  GetBaseStats()->m_hitPoints (SHORT at base+0x1C) vs GetSpecifics().
- 0x4044/45/46 CheckStat/GT/LT: GetDerivedStats()->GetAtOffset((SHORT)
  GetInt1()) -- int1 = STAT_MAXHITPOINTS (1); the exe movsx-reads the
  member (m_nMaxHitPoints at derived+4, byte- or word-wide -- the
  planted SHORT makes both widths agree), ours' switch returns the
  member.  Compare vs GetSpecifics().
- 0x4027 Delay: field_54C % GetSpecifics() <= field_550 (this-object
  fields only, no sprite).
- 0x4047/48/49 RandomNum/GT/LT: m_randValue % GetSpecifics() + 1 vs
  m_specific2 (+0x46).  NOTE: a range of 0 divides by zero, as in the
  original -- never planted.

Geometry: this = CGameAIBase, 0x59a window (field_54C 0x54C, field_550
0x550, m_randValue 0x584).  The const CAITrigger& arrives as a stack
arg; the prologue copy ctor (CAITrigger triggerCopy(trigger)) runs REAL
on both sides, so the incoming trigger is dual-planted at the pack(2)
offsets pinned by CAITrigger.h's static_asserts (m_triggerID +0,
m_specificID +2, m_specific2 +0x46) and m_string1/m_string2 (+0x4E,
+0x52) stay NULL so the copy ctor does no CString work.

GetTriggerSprite is a STUB_PAGE vstub planted at thisvt+0xA4 on BOTH
sides (ours' vtable layout equals the exe's, c44dc10 precedent); it
always answers ret 0 like the real 0x45D050 (bNoRelease stays FALSE),
and rets_writes plants the sprite pointer through the ppSprite stack
slot -- or NULL for the not-found sets (the "found" key flips it, which
is the control-flow-driving flip of this fixture).  Found sets hit the
release tail: pObject->GetId() (non-virtual, exe +0x5c / ours live
m_id) then CGameObjectArray::ReleaseShare via the inline chitin chain
-- the g2 seam plants chitin+game so both sides hand the stub the SAME
game pointer; THREAD_ASYNCH is compared at byte width because ours'
codegen leaves stale upper bits on the pushed byte (ta_mask).

Sprite block: vtable-less (commit-1 arms only NULL-check the pointer,
read GetId, and call the direct GetBaseStats/GetDerivedStats getters);
id, hit points and max hit points are dual-planted at the exe offsets
AND ours' live PDB offsets so both sides read the same values and the
preseeded final state compares byte-for-byte.

Stub streams: sprite sets run gts (+ rs in the tail) before the arm
body; dispatch-only sets (true/false/unknown/delay/rand) call no stub
at all.  Reach: --verbose must show gts in every sprite set on BOTH
sides, rs only in the found ones.

Commit-2 arms (string-scope Global family) -- sets with a `text` key
take a different fixture path:
- 0x400F/34/35 Global/GlobalGT/GlobalLT: triggerCopy.m_string1 is
  copied by the prologue (CString machinery intercepted at entry by
  lib_model.Lib, cstring group -- the copy ctor 0x7FC98F, operator=
  0x7FCD07/0x7FCD57, MakeUpper 0x7FD0F0, Left 0x7FAA72, Right 0x7FA9F6
  are HELPERS entries on both sides), MakeUpper'd, split Left(6) /
  Right(len-6) into sScope/sName.
  - GLOBAL: g_pBaldurChitin global 0x8CF6DC -> game at +0x1C54 ->
    GetVariables 0x453090 -> FindKey virtual `call [edx+4]` (vars_model
    stubs it both sides).  Found: EQ inlines the value read
    ([var+0x28], exe 0x4031a6 == ours' member read; CVariable::
    m_intValue is static_assert-pinned at 0x28 both sides),
    GT/LT call CVariable::GetIntValue 0x45B600 real (trivial getter on
    the planted var).  Compare vs GetSpecifics 0x41E1F0 (trivial
    getter on trig+2, real both sides).  Miss: EQ tests spec==0, GT
    spec<0, LT spec>0 (a missing variable reads as 0).
  - LOCALS: GetObjectType virtual slot +4 (STUB_PAGE vstub objpage
    planted as the slot CONTENT on both sides -- ours declares it
    virtual at the same slot, CGameObject.h:51) answers the planted
    type byte; not TYPE_SPRITE -> FALSE tail.  Otherwise
    GetLocalVariables 0x45B770 (exe body is `mov eax,[ecx+0x72b2]`)
    -> FindKey -> same compares.

The text fixture moves `this` to a lib big_block (0x7300): the LOCALS
arm needs a locals pointer at this+0x72B2, far outside the 0x59a
window, and big-block writes are excluded from the compared state.
Known variables: game DOOR=5, game NEG=-3, locals DOOR=6 (KNOWN).
The type byte is TYPE_SPRITE or one less (locals-notsprite); the
locals pointer is planted only for sprite sets.  m_string1 gets a
lib.new_chars(text) buffer overriding the locked empty cell (the
prologue copy runs the intercepted CString path, which records
nothing: its destinations are stack locals).

Commit-3 arms (numeric stat families, same GetTriggerSprite shape as
HP; all planted in the same sprite block, new SETS entries only plus
two dual plants):
- 0x4014/15/16 Morale/MoraleGT/MoraleLT: the base morale BYTE
  (exe base+0x264 movzx, ours m_morale) vs the LOW BYTE of the
  specifics; unsigned compares (eq / sbb-neg gt / sbb-neg lt).  A null
  sprite leaves through the early epilogue (0x45AB7A) -- the found=0
  shape is already covered by hp-notfound/stat-notfound.
- 0x402C/2D/2E HPPercent/HPPERCENTLT/HPPercentGT: sign-extended base
  m_hitPoints * 100 (lea x5 twice + shl 2) / derived m_nMaxHitPoints,
  signed idiv; hpperc sets pin hp=41 max=82 -> percent 50 exactly,
  plus one negative set (hp=-41 -> -50) for the signed divide.
- 0x4037/38 StateCheck/NotStateCheck: the specifics mask AND the
  derived m_generalState dword (exe `and esi,[eax]` at 0x4553b3, ours
  the same dword read), != 0 vs == 0.  Planted state 0x11; masks 0x1
  (hit), 0x2 (miss), 0x10 (hit for the not-arm false).

Commit-4 arms (Reaction family, GetReaction REAL both sides):
- 0x403C/D/E Reaction/ReactionGT/ReactionLT: GetTriggerSprite fetch
  (same shape as HP), then GetReaction(this, pSprite) runs REAL (exe
  0x45D560 / ours // 0x45D560): reaction = m_reactionRoll (this+0x590)
  + charisma table + reputation table, BYTE.  The arm posts
  FeedBack(29, reaction, 0, 0, -1, 0, 0) (CGameSprite::FeedBack
  0x7349A0, stubbed both sides, pop 28) and compares reaction vs
  GetSpecifics (eq / setg / setl).  Fixture: aiType blob with
  m_nEnemyAlly = EA_GOODCUTOFF (30, not EA_PC -> the reputation band
  comes from the sprite's planted derived m_nReputation; no game
  m_nReputation read) and m_nClassMask = 0 (ranger branch
  short-circuits; NOTE the exe re-calls GetAIType at 0x45D64F inside
  that branch while ours reads the saved reference -- unreached with
  mask 0).  Both rule tables are planted IN-BOUNDS at the game blob
  (exe CInfGame+0, disasm 0x45D5BD; ours game+plant_g2 game_pad
  +m_ruleTables) as 20x1 arrays whose m_pArray entries all point at
  ONE locked CString cell per table ("2" charisma / "3" reputation;
  refs=-1, nAllocLength=0x80 keeps GetBuffer(128) in place, and the
  exe's inlined GetAtLong only reads m_pchData) -- the fixture game
  never ran the CRuleTables ctor that Loads the real tables, so the
  out-of-bounds default path must stay unreached.  reaction =
  roll(10) + 2 + 3 = 15.  The sprite block gains a vtable (slot +0x10
  only, GetAIType vstub answering the aiType blob; slot-content page
  shared by both sides) and derived m_nCHR 13 / m_nReputation 15
  (dual offsets -- ours' live offsets equal the exe's here).  A null
  sprite leaves through the early epilogue (found=0 set).

Precedents: c44dc10 (sister dispatcher, g2 seam, dual plants,
symmetric this_init re-snapshot), c401bd0 (stack-arg 'val' cell),
c410b40 (rets_writes through a stack-arg slot), c45ede0 (Lib+Vars
construction order: dummy-this Machine, Lib, big_block this,
m.this_addr reassign, Vars with KNOWN + area names).

Expected verdict: EQUAL per set -- the only this-window bytes are the
planted fields; the return value (TRUE/FALSE) is the compared output.
"""

import struct
from pathlib import Path

import lib_model
import vars_model

CASE = {
    'name': 'CGameAIBase::EvaluateStatusTrigger',
    'short': 'CGameAIBase::EvaluateStatusTrigger',
    'exe': 0x453840,
    'ours': 'CGameAIBase::EvaluateStatusTrigger',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x59A,
    'members': (),
    'field_mapped': True,
    'extra': {
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        # Frozen exe globals (in-image bytes) vs ours' named globals
        # resolved live from the map.
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # Reaction arms: CGameSprite::FeedBack (exe 0x7349A0, void
        # thiscall (WORD, int, int, int, int, int, int) -> pop 28).
        'fb_orig': 0x7349A0,
        'fb_ours': ('map', '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z'),
        # NumCreature arms: CGameArea::GetAllInRange -- the 7-arg
        # const CPoint& overload (LONG* list element mangles PAH; the
        # 8-arg POSITION overload is a different symbol).  ours via the
        # map; GetCount is orig-side only (ours inlines compat GetCount).
        'gair_orig': 0x46D140,
        'gair_ours': ('map',
                      '?GetAllInRange@CGameArea@@QAEXABVCPoint@@ABVCAIObject'
                      'Type@@FPBEAAV?$CTypedPtrList@VCPtrList@@PAH@@HH@Z'),
        'gc_orig': 0x45B200,
        # Party arms (0x4042 PartyHasItem / 0x4043 InParty): GetShare
        # (0x4042's resolver loop AND 0x4043's unchecked portrait
        # share), the two CGameSprite item finders, and
        # CAIObjectType::OfType (the InParty match test).  The overflow
        # scan's GetSize 0x799E80 / GetAt 0x65F8F0 run REAL on both
        # sides against the planted 0x14-byte CTypedPtrArray blob (no
        # stub), so they need no alias here.
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'fip_orig': 0x71D310,
        'fip_ours': ('map', '?FindItemPersonal@CGameSprite@@QAEFABVCString@@HH@Z'),
        'fib_orig': 0x722530,
        'fib_ours': ('map', '?FindItemBags@CGameSprite@@QAEFABVCString@@HH@Z'),
        'oft_orig': 0x40AFE0,
        'oft_ours': ('map', '?OfType@CAIObjectType@@QBEHABV1@HH@Z'),
        # ours-only: CString::ReleaseBuffer (header fixup), see the
        # stub comment in build().
        'rb_ours': ('map', '?ReleaseBuffer@CString@@QAEXH@Z'),
        # NumDead arms (0x4071-0x4073): the arm builds
        # DEAD_GLOBAL_PREFIX + GetString1() before the FindKey.  The
        # prefix is a CRT-initialized global CString (raw zeros in both
        # images -- static initializers never run in the emu), so the
        # fixture plants a real MFC blob behind each side's cell: exe
        # 0x8D1408 frozen, ours' class static via the map.
        'dp_orig': 0x8D1408,
        'dp_ours': ('map', 'CGameAIBase::DEAD_GLOBAL_PREFIX'),
        # Object arms (Range/See/Detect/Exists/Dead/IsActive): the cause
        # resolvers stubbed both sides (c44dc10 pattern), SeeTarget, the
        # Range-TRUE setter, the IsActive family, Orderable, CheckLOS,
        # and the real GetPos both sides (exe 0x41E1E0 `lea eax,[ecx+6]`
        # -- the image folds GetPos AND CAIObjectType::GetCause into one
        # body; ours keeps separate symbols, both real from the
        # vtable +0x1C slot).
        'gpos_orig': 0x41E1E0,
        'gpos_ours': ('map', '?GetPos@CGameObject@@UAEAAVCPoint@@XZ'),
        'scca0_orig': 0x40CCA0,
        'scca0_ours': ('map',
                       '?sub_40CCA0@CAIObjectType@@QBEPAVCGameObject@@'
                       'PAVCGameAIBase@@H@Z'),
        'scb20_orig': 0x40CB20,
        'scb20_ours': ('map',
                       '?sub_40CB20@CAIObjectType@@QBEPAVCGameObject@@'
                       'PAVCGameAIBase@@EH@Z'),
        'sd0f0_orig': 0x40D0F0,
        'sd0f0_ours': ('map',
                       '?sub_40D0F0@CAIObjectType@@QBEPAVCGameObject@@'
                       'PAVCGameAIBase@@H@Z'),
        'seentgt_orig': 0x44DAC0,
        'seentgt_ours': ('map', '?SeeTarget@CGameAIBase@@QAEHPAVCGameObject@@H@Z'),
        's4530f0_orig': 0x4530F0,
        's4530f0_ours': ('map', '?sub_4530F0@CGameAIBase@@QAEXABVCAIObjectType@@@Z'),
        's45b6e0_orig': 0x45B6E0,
        's45b6e0_ours': ('map', '?sub_45B6E0@CGameAIBase@@QAEXABVCAIObjectType@@@Z'),
        # CAIObjectType::NOONE: the exe's literal 0x8C7708 (const, file
        # image) vs ours' runtime-constructed class static -> per-side
        # sentinel, so the address the function pushes compares by name.
        'noone_ours': ('map', '?NOONE@CAIObjectType@@2V1@B'),
        'sndact_orig': 0x4C9670,
        'sndact_ours': ('map', '?IsActive@CGameSound@@QAEHXZ'),
        'spact_orig': 0x45B760,
        'spact_ours': ('map', '?GetActive@CGameSprite@@QAEHXZ'),
        'tgact_orig': 0x45B950,
        'tgact_ours': ('map', '?sub_45B950@CGameTrigger@@QAEHXZ'),
        'ord_orig': 0x728460,
        'ord_ours': ('map', '?Orderable@CGameSprite@@QAEHH@Z'),
        'los_orig': 0x46A820,
        'los_ours': ('map', '?CheckLOS@CGameArea@@QAEHABVCPoint@@0PBEE@Z'),
        # Text arms: Vars needs the chitin global too (same address as
        # chitin_*; its write happens later in build, so it wins in the
        # text sets, which never reach the release tail) and Lib needs
        # the CString/CRT/operator-new stub keys.
        **vars_model.EXTRA,
        **lib_model.extra('cstring', 'crt_str', 'mem', 'mem_ours'),
    },
    'returns': 'u32',
}

# (list, NAME) -> value.  'DOOR'/'NEG'/'MISS' are the Right(6) of the
# set names GLOBALDOOR/GLOBALNEG/GLOBALMISS (MakeUpper is a no-op on
# them).  GLOBALMISS is deliberately not in the table.
KNOWN = {('game', 'DOOR'): 5, ('game', 'NEG'): -3, ('locals', 'DOOR'): 6,
         # Commit-7 GlobalTimer arms (0x403F/0x4040/0x4041/0x40E3):
         # TIMER/LATER/NOW straddle the default gmsec 63000 (below /
         # above / exactly at), NEG=-3 re-proves the unsigned compare
         # (0xFFFFFFFD is never below 63000), and the MYAREA sets reach
         # AR1000's own list after the area-header rename.
         ('game', 'TIMER'): 50000, ('game', 'LATER'): 70000,
         ('game', 'NOW'): 63000, ('area:AR1000', 'TIMER'): 50000,
         # Commit-8 NumDead arms (0x4071-0x4073): the lookup name is the
         # concatenation "_DEAD" + string1, so these keys are spelled
         # with the prefix.  GOBLIN/TROLL/HAG straddle the compares
         # (equal 5 / above 12 / negative -3); "_DEADMISSING" is
         # deliberately absent (the per-arm miss tails).
         ('game', '_DEADGOBLIN'): 5, ('game', '_DEADTROLL'): 12,
         ('game', '_DEADHAG'): -3}

# exe offsets, frozen (header comments / c44dc10 disasm).
F54C_X, F550_X, RND_X = 0x54C, 0x550, 0x584
S_ID_X = 0x5C                       # CGameObject::m_id
S_BASE_X = 0x5A4                    # CGameSprite::GetBaseStats 0x453190
S_HP_X = S_BASE_X + 0x1C            # m_baseStats.m_hitPoints
S_MORALE_X = S_BASE_X + 0x264       # m_baseStats.m_morale /* 0264 */
S_DERIV_X = 0x920                   # CGameSprite::GetDerivedStats 0x4531A0
DS_MAXHP_X = S_DERIV_X + 0x4        # CDerivedStats::m_nMaxHitPoints /* 0004 */
DS_GSTATE_X = S_DERIV_X + 0x0       # CDerivedStats::m_generalState /* 0000 */
# int1 param value for the CheckStat arm (ours' CDerivedStats.h:64).
STAT_MAXHITPOINTS = 1
# Commit-4 (Reaction family) exe offsets, frozen (header comments and
# the GetReaction disasm).
S_DS_CHR_X = S_DERIV_X + 0x5E       # CDerivedStats::m_nCHR /* 005E */
S_DS_REP_X = S_DERIV_X + 0x74       # CDerivedStats::m_nReputation /* 0074 */
ROLL_X = 0x590                      # CGameAIBase::m_reactionRoll /* 0590 */
RULES_X = 0x0                       # CInfGame::m_ruleTables (0x45D5BD +0x20)
RT_CH_X = 0x0                       # CRuleTables::m_tReactionModCharisma
RT_REP_X = 0x24                     # CRuleTables::m_tReactionModReputation
C2_PARR_X = 0x18                    # C2DArray::m_pArray
C2_SX_X = 0x20                      # C2DArray::m_nSizeX
C2_SY_X = 0x22                      # C2DArray::m_nSizeY
AITYPE_EA_X = 0x4                   # CAIObjectType::m_nEnemyAlly (0x45D58E)
AI_ENEMYALLY = 30                   # CAIOBJECTTYPE_EA_GOODCUTOFF (not EA_PC)
FEEDBACK_ID = 29                    # the arm's FeedBack id (word ds:0x85C0EC)
AI_CELL_CH = b'2\x00'               # charisma table payload -> +2
AI_CELL_RP = b'3\x00'               # reputation table payload -> +3
# Commit-5 (Level + NumCreature families) exe offsets, frozen (header
# comments and the 0x457A98/0x455237 arm disasms; GetClassMaskLevel
# 0x447950 walks m_classMask bits against m_nClassLevels).
DS_CLMASK_X = S_DERIV_X + 0x42      # CDerivedStats::m_classMask /* 0042 */
DS_CLV_X = S_DERIV_X + 0x47         # CDerivedStats::m_nClassLevels /* 0047 */
NCLASS = 11                         # CAIOBJECT_CLASS_MAX (CAIObjectType.h)
LEVEL_MASK_ARG = 0xFFF              # the arm's GetClassMaskLevel argument
AREA_X = 0x12                       # CGameObject::m_pArea /* 0012 */
GAIR_X = 0x46D140                   # CGameArea::GetAllInRange (7-arg overload)
GCOUNT_X = 0x45B200                 # CPtrList::GetCount `mov eax,[ecx+0xC]`
# CPtrList::m_nCount sits at +0xC on BOTH sides: the exe disasm above
# reads [ecx+0xC] and compat/mfc_list.h pins ours to the same MFC member
# order (vptr, m_pNodeHead, m_pNodeTail, m_nCount) -- one shared constant,
# not an ours-side literal.
NC_COUNT_OFF = 0xC
# Commit-6 (Time family) exe offset, frozen: CInfGame::m_worldTime at
# 0x1B78 -- GetWorldTimer 0x453010 is `lea eax,[ecx+0x1B78]; ret`, and
# src/CInfGame.h carries the `/* 1B78 */ CTimerWorld m_worldTime` member
# with the matching static_assert (citing exe 0x59CC84).  CTimerWorld::
# m_gameTime sits at +0 on both sides (CTimerWorld.h static_assert ==
# 0x00).  GetCurrentHour 0x45B500 and the band predicates read the exe's
# initialized .data constants (0x84EC0C/D/E = 15/60/5 bytes, 0x84EC10 =
# 108000, bands 0x84EC1C/24/2C/34 = 27000/31500/94500/99000 -- all equal
# to ours' TIMESCALE_*/TIME_* constants).
WT_X = 0x1B78


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    import g2

    BLK_PTR[0] = BLK_LO
    g2.AUX_PTR[0] = g2.AUX_LO

    import layout
    pdb = Path(ctx['pdb'])
    off_id = layout.our_offsets(pdb, 'CGameObject')
    ab = layout.our_offsets(pdb, 'CGameAIBase')
    so = layout.our_offsets(pdb, 'CGameSprite')
    off_sprite_locals = so['m_pLocalVariables'][0]

    def nested(*q):
        return layout.nested_offset(pdb, 'CGameSprite', q)

    # exe frozen offsets AND ours' live offsets, both computed in every
    # build so every field is dual-planted and the preseeded state is
    # byte-identical across sides.
    f54c_x, f54c_u = F54C_X, ab['field_54C'][0]
    f550_x, f550_u = F550_X, ab['field_550'][0]
    rnd_x, rnd_u = RND_X, ab['m_randValue'][0]
    to = layout.our_offsets(pdb, 'CAITrigger')
    t_id_x, t_id_u = 0x00, to['m_triggerID'][0]
    t_spec_x, t_spec_u = 0x02, to['m_specificID'][0]
    t_i2_x, t_i2_u = 0x46, to['m_specific2'][0]
    s_id_x, s_id_u = S_ID_X, off_id['m_id'][0]
    s_hp_x, s_hp_u = S_HP_X, nested('m_baseStats', 'm_hitPoints')
    s_mor_x, s_mor_u = S_MORALE_X, nested('m_baseStats', 'm_morale')
    s_max_x, s_max_u = DS_MAXHP_X, nested('m_derivedStats', 'm_nMaxHitPoints')
    s_chr_x, s_chr_u = S_DS_CHR_X, nested('m_derivedStats', 'm_nCHR')
    s_rep_x, s_rep_u = S_DS_REP_X, nested('m_derivedStats', 'm_nReputation')
    roll_x, roll_u = ROLL_X, ab['m_reactionRoll'][0]
    ai_ea_u = layout.our_offsets(pdb, 'CAIObjectType')['m_nEnemyAlly'][0]
    rt = layout.our_offsets(pdb, 'CRuleTables')
    c2 = layout.our_offsets(pdb, 'C2DArray')
    s_gs_x, s_gs_u = DS_GSTATE_X, nested('m_derivedStats', 'm_generalState')
    # Commit-5: Level trio (classMask + m_nClassLevels in the derived
    # stats blob, which IS the sb sprite block) and NumCreature trio
    # (m_pArea on this -- exe +0x12, ours' live CGameObject offset).
    s_clmask_x, s_clmask_u = DS_CLMASK_X, nested('m_derivedStats',
                                                 'm_classMask')
    s_clv_x, s_clv_u = DS_CLV_X, nested('m_derivedStats', 'm_nClassLevels')
    area_x, area_u = AREA_X, off_id['m_pArea'][0]

    trig = blk_alloc(0x56)   # sizeof(CAITrigger) == 0x56 (pack(2))
    targ = blk_alloc(4)      # cell carrying the const CAITrigger& value

    text = inp.get('text')
    if text:
        # String arms get a dummy in-window this first; Lib/big_block
        # below replaces it (c45ede0 order).
        m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(0x10), 0x10,
                    [('pTrigger', targ, 4, 'val')])
    else:
        this_addr = blk_alloc(0x59A)
        m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x59A,
                    [('pTrigger', targ, 4, 'val')])

    # G2 seam: the release tail's ReleaseShare `this` (the game's
    # CGameObjectArray-owning CInfGame), SAME address both sides.  Text
    # sets skip it: g2's aux region IS Lib's ARENA (both 0x13000000), and
    # Vars below replants chitin/game itself -- the release tail only
    # walks g_pBaldurChitin -> game (ReleaseShare is a stub that never
    # dereferences), so Vars' planting covers it too.
    if not text:
        m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
        chitin = g2.aux_alloc(g2.CHITIN_SZ)
        game = g2.aux_alloc(g2.GAME_SZ)
        offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None
        # game_pad: ours' game object sits game+pad (the self-
        # referential array trick keeps one blob for both sides).
        game_pad, _ = g2.plant_g2(m, side, addrs, game, chitin,
                                  {'tstop': 0, 'tcast': 0}, offs=offs)
        # CTimerWorld::m_gameTime (CTimerWorld+0) inside CInfGame's
        # embedded world timer: exe game+WT_X, ours game+game_pad+<live
        # m_worldTime>.  The whole Time chain then runs REAL on both
        # sides with no stubs: g_pBaldurChitin -> GetObjectGame 0x40CB10
        # -> GetWorldTimer 0x453010 -> GetCurrentHour 0x45B500 / IsDay
        # 0x45B540 / IsDusk 0x45B5D0 / IsNight 0x45B570 / IsDawn
        # 0x45B5A0 (the exe image's .data constants carry the band
        # boundaries; nothing in any arm writes the timer, so the aux
        # region stays exempt from the state compare).
        wt_u = layout.our_offsets(pdb, 'CInfGame')['m_worldTime'][0]
        assert game_pad + wt_u + 4 <= g2.GAME_SZ, hex(game_pad + wt_u)
        for gu in (game + WT_X, game + game_pad + wt_u):
            m.uc.mem_write(gu, struct.pack('<I', inp['gmsec'] & 0xFFFFFFFF))
    # THREAD_ASYNCH byte (release tail reads it; exe and ours images hold
    # different file values, so plant it on both sides regardless).
    m.uc.mem_write(addrs['ta_' + side], bytes([0]))

    if text:
        # Text fixture (c45ede0 order): Lib allocates the big-block arena,
        # `this` moves to a 0x7300 big block, Vars plants the game
        # globals (chitin ptr at the gbaldur global, game ptr at
        # chitin+0x1C54).  Vars resolves ours-side offsets from the PDB
        # itself (object.type -> CGameObject::m_objectType, sprite.locals
        # -> CGameSprite::m_pLocalVariables), matching the frozen exe
        # dict on the orig side.
        lib = lib_model.Lib(m, side, addrs)
        this_addr = lib.big_block(0x7300)
        m.this_addr = this_addr
        game = vars_model.Vars(lib, pe, addrs, KNOWN, ('AR1000', 'AR2000'))
        # Commit-7 GlobalTimer arms read the world timer after the
        # FindKey hit: exe GetObjectGame 0x40CB10 -> GetWorldTimer
        # 0x453010 (`lea eax,[ecx+0x1B78]`) -> GetTime 0x45B240
        # (`mov eax,[ecx]`); ours reads game's m_worldTime.m_gameTime
        # inline.  Vars' game blob spans game..game+game.named+0x10
        # (0x4818 bytes exe), so +0x1B78 lands inside without touching
        # m_variables (0x47FC) or m_namedCreatures (0x4808) -- same
        # dual-plant as the numeric Time sets above.
        wt_t = layout.our_offsets(pdb, 'CInfGame')['m_worldTime'][0]
        gt = WT_X if side == 'orig' else wt_t
        assert gt + 4 <= game.off['game.named'] + 0x10, hex(gt)
        m.uc.mem_write(game.game + gt,
                       struct.pack('<I', inp['gmsec'] & 0xFFFFFFFF))

    # Preseeded heap, IDENTICAL order both sides: this vtable (+0xA4
    # GetTriggerSprite only -- commit-1 arms call no other virtual), the
    # sprite block (id at exe +0x5c AND ours' live m_id; hit points,
    # morale, max hit points and general state at the exe offsets AND
    # ours' live nested offsets).
    gtspage = STUB_PAGE + 0x00
    objpage = STUB_PAGE + 0x40   # CGameObject::GetObjectType virtual slot
    gatpage = STUB_PAGE + 0xC0   # CGameSprite::GetAIType virtual slot +0x10
    vrpage = STUB_PAGE + 0x100   # CGameAIBase::GetVisualRange slot +0x98
    vttpage = STUB_PAGE + 0x140  # GetVisibleTerrainTable slot +0x9C
    vt = bytearray(0xA8)
    vt[0xA4:0xA8] = struct.pack('<I', gtspage)
    vt[4:8] = struct.pack('<I', objpage)
    vt[0x98:0x9C] = struct.pack('<I', vrpage)
    vt[0x9C:0xA0] = struct.pack('<I', vttpage)
    # Commit-9: slot +0x1C is the REAL GetPos on both sides (exe
    # 0x41E1E0 `lea eax,[ecx+6]`; ours' ?GetPos@CGameObject@@UAE from the
    # map, returning &m_pos -- src/CGameObject.h packs CGameObject to 2,
    # so ours' m_pos sits at +6 too).  Range/Detect call
    # pObject->GetPos() and this->GetPos() through it; only the pointed
    # CPoint fields need planting.
    vt[0x1C:0x20] = struct.pack('<I', addrs['gpos_' + side])
    thisvt = m.preseed_heap(0xA8, bytes(vt), 0)
    # Sprite vtable: slot +0x10 (GetAIType) and slot +4 (GetObjectType,
    # 0x45D643) -- both dispatched by GetReaction on the sprite.  The
    # slot-content page is the same address on both sides.  Commit-9
    # grows it to 0x20 for slot +0x1C (GetPos, same real pair as above).
    svt = bytearray(0x20)
    svt[0x04:0x08] = struct.pack('<I', objpage)
    svt[0x10:0x14] = struct.pack('<I', gatpage)
    svt[0x1C:0x20] = struct.pack('<I', addrs['gpos_' + side])
    svtpage = m.preseed_heap(0x20, bytes(svt), 0)
    sb = bytearray(max(0x40, s_id_u + 4, s_hp_u + 2, s_max_u + 2,
                       s_mor_u + 1, s_gs_u + 4, s_clmask_u + 4,
                       s_clv_u + NCLASS))
    sb.extend(bytes(0x2000 - len(sb)))
    struct.pack_into('<I', sb, 0, svtpage)
    for at in (s_id_x, s_id_u):
        struct.pack_into('<i', sb, at, inp['spr_id'])
    for at in (s_hp_x, s_hp_u):
        struct.pack_into('<h', sb, at, inp['hp'])
    for at in (s_mor_x, s_mor_u):
        sb[at] = inp['morale']
    for at in (s_max_x, s_max_u):
        struct.pack_into('<h', sb, at, inp['stat'])
    for at in (s_gs_x, s_gs_u):
        struct.pack_into('<I', sb, at, inp['gstate'])
    for at in (s_chr_x, s_chr_u):
        struct.pack_into('<h', sb, at, inp['chr'])
    for at in (s_rep_x, s_rep_u):
        struct.pack_into('<h', sb, at, inp['rep'])
    # Level trio: m_classMask + m_nClassLevels in the derived-stats blob
    # (GetClassMaskLevel 0x447950 walks mask bits -> levels).
    for at in (s_clmask_x, s_clmask_u):
        struct.pack_into('<I', sb, at, inp['clmask'])
    for i, lv in enumerate(inp['clv']):
        sb[s_clv_x + i] = lv
        sb[s_clv_u + i] = lv
    # Commit-9 object-arm plants: the GetObjectType byte (+4 both sides,
    # CGameObject packs to 2), the sprite m_pos (48,0) -> grid (3,0) for
    # the Range/Detect geometry, and the BASE-stats general state (Dead's
    # second read: exe S_BASE_X+0x18 == CCreatureFileHeader.m_generalState,
    # src/FileFormat.h).  Dead tests derived first, then base -- the
    # alive sets keep both non-DEAD, the derived-true set flips inp
    # ['gstate'] alone, the base-true set flips inp['bstate'] alone.
    for at in (4, off_id['m_objectType'][0]):
        sb[at] = inp['ttype']
    for at in (6, off_id['m_pos'][0]):
        struct.pack_into('<ii', sb, at, 48, 0)
    struct.pack_into('<I', sb, S_BASE_X + 0x18, inp['bstate'])
    struct.pack_into('<I', sb, nested('m_baseStats', 'm_generalState'),
                     inp['bstate'])
    spr = m.preseed_heap(len(sb), bytes(sb), 0)

    # this-window plants: vtable always (GetTriggerSprite in the numeric
    # arms, GetObjectType in the text arms); the Delay/RandomNum numbers
    # only in the numeric sets (the big-block this of the text arms never
    # reads them), and this_init re-snapshot only there too (text sets
    # keep the dummy ctor snapshot -- this_init is only the final_state
    # replay baseline and text arms write nothing into this).
    w = m.uc.mem_write
    w(this_addr, struct.pack('<I', thisvt))
    if not text:
        for xo, uo, val, kind in ((f54c_x, f54c_u, inp['f54c'], '<i'),
                                  (f550_x, f550_u, inp['f550'], '<h'),
                                  (rnd_x, rnd_u, inp['rand'], '<i'),
                                  (roll_x, roll_u, inp['roll'], '<B')):
            w(this_addr + xo, struct.pack(kind, val))
            w(this_addr + uo, struct.pack(kind, val))
        m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # trigger plants: m_triggerID/m_specificID/m_specific2 dual-planted.
    # The three CString slots (m_triggerCause.m_name at +6, m_string1
    # +0x4E, m_string2 +0x52) MUST NOT be NULL: the exe prologue copies
    # them for real (0x45387f CAIObjectType copy ctor 0x45B320 -> Set
    # 0x40B6E0, whose default path 0x40B84B push/calls CString::operator=
    # 0x7FCD07 on m_name; 0x4538b0/0x4538c8 CString copy ctor 0x7FC98F
    # for the strings) and operator= reads [src-0xC] (0x7FCD28) -- a NULL
    # src faults right there (EMU trace: eip=0x7fcd28, icount=101). Plant
    # ONE locked empty CString cell (refs=-1, len=0) shared by all three
    # slots, SAME address both sides: exe AssignCopy(0) -> AllocBuffer(0)
    # early-outs at 0x7fcc01/0x7fcc04 (no malloc, dest[0]=0 writes the
    # static-empty terminator back to 0); the string copy ctor shares the
    # pointer and hands it to operator=(char const*) 0x7FCD57 on an empty
    # buffer. Ours: compat Assign(pch, 0) -> Release(), also no malloc.
    strblob = struct.pack('<iii', -1, 0, 0) + b'\x00'
    strcell = m.preseed_heap(len(strblob), strblob, 0) + 12
    str_x = (0x06, 0x4E, 0x52)
    str_u = (layout.nested_offset(pdb, 'CAITrigger',
                                  ('m_triggerCause', 'm_sName')),
             to['m_string1'][0], to['m_string2'][0])
    for xo, uo in zip(str_x, str_u):
        w(trig + xo, struct.pack('<i', strcell))
        w(trig + uo, struct.pack('<i', strcell))
    for xo, uo, val, kind in ((t_id_x, t_id_u, inp['trig'], '<h'),
                              (t_spec_x, t_spec_u, inp['spec'], '<i'),
                              (t_i2_x, t_i2_u, inp['i2'], '<i')):
        w(trig + xo, struct.pack(kind, val))
        w(trig + uo, struct.pack(kind, val))
    w(targ, struct.pack('<I', trig))

    # Commit-4 Reaction fixture (numeric sets only -- the text arms never
    # run GetReaction).  GetReaction runs REAL on both sides (exe
    # 0x45D560 / ours // 0x45D560), so every blob it touches must exist
    # in-bounds.  The aiType blob is allocated unconditionally (blk_alloc
    # order is identical both sides by construction).
    aitype = blk_alloc(0x20)
    # NumCreature fixture blobs (allocated unconditionally -- blk_alloc
    # order is identical both sides): the m_pArea target blob and the
    # GetVisibleTerrainTable pointer answer.  Neither is ever
    # dereferenced (GetAllInRange is stubbed on both sides; the table
    # pointer only flows through the compared argument stream).
    area = blk_alloc(0x40)
    terr = blk_alloc(0x40)
    # Commit-9 Detect cross-area set: a second area blob.  Allocated
    # unconditionally so blk_alloc order stays identical both sides.
    area2 = blk_alloc(0x40)
    if not text:
        # m_nEnemyAlly = EA_GOODCUTOFF: not EA_PC, so the reputation band
        # comes from the sprite's planted derived m_nReputation and the
        # game's m_nReputation is never read.  m_nClassMask stays 0: the
        # ranger branch short-circuits on both sides.
        w(aitype + AITYPE_EA_X, bytes([AI_ENEMYALLY]))
        w(aitype + ai_ea_u, bytes([AI_ENEMYALLY]))
        # this.m_pArea -> the stub-backed area blob (exe CGameObject +0x12
        # per the 0x455237 arm disasm `mov ecx,[edi+0x12]`; ours' live
        # m_pArea offset from the PDB).
        w(this_addr + area_x, struct.pack('<I', area))
        w(this_addr + area_u, struct.pack('<I', area))
        # Commit-9: sprite.m_pArea -> area2 for the Detect cross-area set
        # (inp['xarea']), the same area blob otherwise.  Detect's tail
        # compares pObject->GetArea() (inline `mov eax,[esi+0x12]` exe
        # 0x454F44) against this->m_pArea.
        sar = area2 if inp['xarea'] else area
        w(spr + area_x, struct.pack('<I', sar))
        w(spr + area_u, struct.pack('<I', sar))
        # Commit-9: this.m_lSeen (exe CGameAIBase +0x252, ours' live
        # offset) gets the same zeros+EA content as the aitype blob, so
        # CAIObjectType::Equal (real 0x40CC40 both sides) compares TRUE
        # and See/Detect take the fast path (no display/bookkeeping).
        # Equal compares nine scalar fields, NOT the CString name --
        # see docs/evidence/453840.md round-9 notes.
        w(this_addr + 0x252 + AITYPE_EA_X, bytes([AI_ENEMYALLY]))
        w(this_addr + ab['m_lSeen'][0] + ai_ea_u, bytes([AI_ENEMYALLY]))
        # Both rule tables planted IN-BOUNDS (20x1): the fixture game blob
        # never ran the CRuleTables ctor that Loads the real tables, so a
        # bounds miss would read the zeroed m_default CString and fault.
        # All 20 m_pArray slots point at ONE locked CString cell per table
        # ("2" charisma / "3" reputation): refs=-1 + nAllocLength=0x80
        # keep ours' GetBuffer(128) in place (no heap traffic), and the
        # exe's inlined GetAtLong loads the m_pArray element AS m_pchData
        # (exe `mov eax,[parr+4x]` then pushes it to the real CRT atol
        # 0x7E7B03; ours' CString* m_pArray[x].GetBuffer reads the same
        # first dword), so every entry holds the m_pchData char* itself:
        # one VC6 CStringData block per table ([refs=-1][nDataLength=1]
        # [nAllocLength=0x80] then the chars) -- nDataLength pre-planted
        # to the strlen so ours' ReleaseBuffer is a final-state no-op,
        # and 0x80 >= GetBuffer(128) keeps it in place (no heap traffic).
        rules_x = game + RULES_X
        rules_u = game + game_pad + \
            layout.our_offsets(pdb, 'CInfGame')['m_ruleTables'][0]
        for rt_x, rt_u, cellbytes in (
                (RT_CH_X, rt['m_tReactionModCharisma'][0], AI_CELL_CH),
                (RT_REP_X, rt['m_tReactionModReputation'][0], AI_CELL_RP)):
            parr = blk_alloc(0x50)
            cell = m.preseed_heap(12 + len(cellbytes),
                                  struct.pack('<iii', -1, 1, 0x80)
                                  + cellbytes, 0) + 12
            for i in range(20):
                w(parr + 4 * i, struct.pack('<I', cell))
            for base, parr_off, sx_off, sy_off in (
                    (rules_x + rt_x, C2_PARR_X, C2_SX_X, C2_SY_X),
                    (rules_u + rt_u, c2['m_pArray'][0], c2['m_nSizeX'][0],
                     c2['m_nSizeY'][0])):
                w(base + parr_off, struct.pack('<I', parr))
                w(base + sx_off, struct.pack('<h', 20))
                w(base + sy_off, struct.pack('<h', 1))

    if text:
        # Text sets override the m_string1 slots (exe +0x4E / ours'
        # m_string1) with a REAL MFC buffer for the scope text; the
        # prologue copy ctor (intercepted s_ctor_copy both sides) then
        # makes its own copy via lib.put, so nothing in the arm reads the
        # locked cell.  LOCALS arms also get the type byte
        # (GetObjectType's answer, at the exe offset 4 AND ours' live
        # m_objectType -- Vars resolved the same PDB value) and, when the
        # set asks for a sprite, the locals hash pointer (GetLocalVariables
        # is `mov eax,[ecx+0x72b2]` exe / m_pLocalVariables ours).
        sptr = lib.new_chars(text.encode('ascii'))
        w(trig + 0x4E, struct.pack('<i', sptr))
        w(trig + to['m_string1'][0], struct.pack('<i', sptr))
        tv = vars_model.TYPE_SPRITE if inp.get('sprite', 1) \
            else vars_model.TYPE_SPRITE - 1
        w(this_addr + (4 if side == 'orig' else off_id['m_objectType'][0]),
          bytes([tv]))
        if inp.get('sprite', 1):
            lx = 0x72B2 if side == 'orig' else off_sprite_locals
            w(this_addr + lx, struct.pack('<I', game.locals))
        if inp.get('text2'):
            # GlobalTimer arms split the strings: m_string1 carries the
            # NAME (the `text` plant above), m_string2 the SCOPE the arm
            # uppercases and cuts to six characters (exe +0x52 / ours'
            # m_string2).
            sp2 = lib.new_chars(inp['text2'].encode('ascii'))
            w(trig + 0x52, struct.pack('<i', sp2))
            w(trig + to['m_string2'][0], struct.pack('<i', sp2))
        if inp.get('area'):
            # MYAREA sets: the arm renames the scope through
            # m_pArea->GetHeader() (exe 0x68BFF0 `mov eax,ecx; ret`,
            # header at +0; ours src/CGameArea.cpp:7045, m_header at +0
            # per src/CGameArea.h:251) and looks the area up by name --
            # plant the caller's m_pArea at exe +0x12 / ours' live
            # m_pArea (Vars resolved the same PDB offset).
            pa = 0x12 if side == 'orig' else game.off['object.area']
            w(this_addr + pa,
              struct.pack('<I', game.areas[inp['area']]))
        # Commit-8 NumDead arms (0x4071-0x4073) concatenate the
        # CRT-initialized "_DEAD" prefix global onto GetString1() before
        # the FindKey (exe operator+(CString const&, CString const&)
        # 0x7FCDFD / ours ??H@YA?AVCString@@ABV0@0@Z, both the Lib
        # s_plus stub, reading both arg cells).  The prefix cell is raw
        # zeros in each image -- plant a real MFC CStringData blob
        # (new_chars writes the {nRefs, nDataLength, nAllocLength}
        # header ahead of the chars) behind each side's cell: exe
        # 0x8D1408, ours' CGameAIBase::DEAD_GLOBAL_PREFIX via the map.
        # alloc=31 so a grow-free single re-alloc stays out of the way.
        pfx = lib.new_chars(b'_DEAD', alloc=31)
        w(addrs['dp_' + side], struct.pack('<I', pfx))

    # Commit-10 party arms (0x4042/0x4043).  CInfGame's party fields
    # sit at the SAME offsets in both images (ours' PDB:
    # m_characterPortraits 0x382E, m_nCharacters 0x3846,
    # m_characterOverflow 0x3864 -- the in-tree comments at
    # src/CInfGame.h:499-502).  Ungated on purpose: the ip/php sets run
    # on the numeric fixture (empty trigger name so Decode
    # early-returns), so the game-object base differs per fixture --
    # the text branch parks the game object at the blob start on both
    # sides (Vars), while the numeric branch parks the exe's at the
    # blob start and ours' at game+game_pad (g2.plant_g2's
    # self-referential array trick).  One base per fixture; identical
    # absolute bytes either way.
    w = m.uc.mem_write
    if text:
        gbase = game.game
    else:
        gbase = game + (game_pad if side == 'ours' else 0)
        # portraits..overflow tail (0x3864 + 0x14) must fit the
        # numeric game blob
        assert game_pad + 0x3878 <= g2.GAME_SZ, hex(game_pad + 0x3878)
    if inp.get('num') is not None:
        # Seated roster: m_nCharacters bounds GetCharacterId
        # 0x452FE0 (real both sides); unseated tail slots stay -1
        # so a portrait lookup misses them for real.
        pids = list(inp['pids']) + [-1] * (6 - len(inp['pids']))
        w(gbase + 0x382E, struct.pack('<6i', *pids))
        w(gbase + 0x3846, struct.pack('<h', inp['num']))
    if inp.get('ovn'):
        # Character-overflow array (CTypedPtrArray<CPtrArray,int*>,
        # 0x14 bytes: vptr, m_pData, m_nSize, m_nMaxSize,
        # m_nGrowBy -- compat/mfc_array.h static_asserts the same
        # layout into ours).  GetSize 0x799E80 and GetAt 0x65F8F0
        # run REAL on both sides against these bytes, so the blob
        # must be byte-identical: the cells page is preseeded with
        # the first id at index 0 (m_nMaxSize 8 covers a 1-element
        # scan; the id is what *GetAt hands to GetShare).
        cells = m.preseed_heap(0x20,
                               struct.pack('<8i', inp['ovid'],
                                           0, 0, 0, 0, 0, 0, 0), 0)
        w(gbase + 0x3864,
          struct.pack('<5i', 0, cells, inp['ovn'], 8, 0))
    if inp.get('inst') is not None:
        # Trigger cause instance (CAIObjectType::m_nInstance,
        # exe +0x0A inside the cause embedded at CAITrigger+0x06
        # per the static_asserts in src/CAITrigger.h:286-287 and
        # src/CAIObjectType.h:487-488; ours compiles the same
        # header).  The prologue copy propagates the planted
        # scalar bytes and Decode early-returns on the empty
        # m_sName, so the value survives to GetInstance.  A
        # zero-filled cause would read GetInstance() == 0 and hit
        # portrait slot 0, so every set that must reach the party
        # loop plants -1 explicitly.
        ti_x = 0x06 + 0x0A
        ti_u = to['m_triggerCause'][0] \
            + layout.our_offsets(pdb, 'CAIObjectType')['m_nInstance'][0]
        w(trig + ti_x, struct.pack('<i', inp['inst']))
        w(trig + ti_u, struct.pack('<i', inp['inst']))

    # GetTriggerSprite (vtable slot 0x29 / byte 0xA4): answers ret 0 like
    # the real 0x45D050 (bNoRelease stays FALSE); rets_writes plants the
    # sprite pointer through the ppSprite stack slot, NULL when the set
    # asks for the not-found branch (the control-flow-driving flip).
    m.add_stub({'name': 'CGameAIBase::GetTriggerSprite', 'kind': 'code',
                'addr': gtspage, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # ppSprite is a caller-frame stack local: per-side
                # address, mask the comparison (the write still lands).
                'arg_masks': [None, None, 0],
                'default': {'ret': 0},
                'rets_writes': [[(1, [spr if inp['found'] else 0])]]})
    # THREAD_ASYNCH is a BYTE parameter: ours' codegen does `mov al,[x]`
    # into an EAX holding the object-array pointer, so the recorded
    # upper 24 bits are stale garbage on ours only (c44dc10 ta_mask).
    ta_mask = [None, None, 0xFF, None]
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': ta_mask,
                'default': {'ret': 0}})
    # CGameObject::GetObjectType (virtual slot +4, objpage; exe 0x45B680,
    # `mov al,[ecx+4]; ret` over m_objectType -- src/CGameObject.cpp:145).
    # Ours is the
    # same virtual slot (src/CGameObject.h:51).  Stubbed both sides as a
    # slot-content vstub answering the planted type byte -- only the
    # LOCALS arm dispatches it (numeric arms never touch slot +4).
    t_off = 4 if side == 'orig' else off_id['m_objectType'][0]

    def getobjecttype(mch, raw):
        return bytes(mch.uc.mem_read(raw[0] + t_off, 1))[0], None
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': objpage, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': getobjecttype})
    # CGameSprite::GetAIType (virtual slot +0x10 on the sprite vtable
    # page; exe 0x45D394 region dispatches it at 0x45D594).  Action-less
    # stubs need a 'default' -- answers the planted aiType blob, same
    # address both sides (allocation order is identical by construction).
    m.add_stub({'name': 'CGameSprite::GetAIType', 'kind': 'code',
                'addr': gatpage, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': aitype}})
    # CGameSprite::FeedBack (exe 0x7349A0, `ret 0x1C`): the arm posts
    # (29, reaction, 0, 0, -1, 0, 0); stubbed both sides so the call and
    # its argument stream compare.  (WORD, int x6) after the receiver ->
    # pop 28.  ours' ?FeedBack@CGameSprite@@QAEXGHHHHHH@Z via the map.
    m.add_stub({'name': 'CGameSprite::FeedBack', 'kind': 'code',
                'addr': addrs['fb_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'default': {'ret': 0},
                # raw args idx0=this; idx2=reaction.  The exe call site
                # builds it with `xor dx,dx; mov dl,al`, leaving stale
                # EAX[31:16] bits (0x1200000a vs ours' 0x0000000a); the
                # exe itself masks the byte at the compare (0x45553a
                # `and esi,0xff`), so the fixture masks at that width.
                'arg_masks': [None, None, 0xFF, None, None, None,
                              None, None]})
    # NumCreature trio virtuals on this's vtable (exe 0x455237 arm:
    # `call [edx+0x9c]` GetVisibleTerrainTable then `call [eax+0x98]`
    # GetVisualRange; src/CGameAIBase.h slots 0x9C/0x98).  Slot-content
    # vstubs, same page addresses both sides.
    m.add_stub({'name': 'CGameAIBase::GetVisualRange', 'kind': 'code',
                'addr': vrpage, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['vr']}})
    m.add_stub({'name': 'CGameAIBase::GetVisibleTerrainTable',
                'kind': 'code', 'addr': vttpage, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': terr}})
    # CGameArea::GetAllInRange (exe 0x46D140; ours via the map):
    # (const CPoint&, const CAIObjectType&, SHORT, const BYTE*,
    # CTypedPtrList<CPtrList,LONG*>&, BOOL, BOOL) -> 7 stack args, pop 28.
    # The exe call site pushes &m_pos (this+6, packed CPoint) and
    # &triggerCopy.m_triggerCause (a caller-frame stack local); ours'
    # unpacked m_pos sits elsewhere and its trigger copy is at a
    # different stack slot -- masked raw args idx1/idx2/idx5 (&targets,
    # also a caller-frame local).  The action writes the planted count
    # into the caller-frame list at m_nCount (+0xC, NC_COUNT_OFF) and
    # returns it: the count is the control-flow-driving value (flip it
    # and the NumCreature verdicts flip).
    def gair(mch, raw):
        cnt = inp['count']
        mch.uc.mem_write(raw[5] + NC_COUNT_OFF, struct.pack('<i', cnt))
        return cnt, None
    m.add_stub({'name': 'CGameArea::GetAllInRange', 'kind': 'code',
                'addr': addrs['gair_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28,
                'arg_masks': [None, 0, 0, None, None, 0, None, None],
                'action': gair})
    if side == 'orig':
        # CPtrList::GetCount (exe 0x45B200 `mov eax,[ecx+0xC]; ret`): the
        # exe calls it after GetAllInRange; ours INLINES it (compat
        # mfc_list.h GetCount).  Orig-side stub + inline_ok absorbs the
        # one-sided record (lstrlenA shape); the action proves the exe
        # reads exactly the count the GetAllInRange stub planted.
        def getcount(mch, raw):
            return int.from_bytes(
                mch.uc.mem_read(raw[0] + NC_COUNT_OFF, 4), 'little'), None
        m.add_stub({'name': 'CPtrList::GetCount', 'kind': 'code',
                    'addr': addrs['gc_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'action': getcount})
    if side == 'ours':
        # ours' C2DArray::GetAtLong (src/C2DArray.cpp:210, // 0x403440)
        # spells the table read as GetBuffer(128) + ReleaseBuffer();
        # the exe's inlined lookup inside GetReaction (0x45D560) pushes
        # the m_pArray element (m_pchData) straight to CRT atol
        # 0x7E7B03 and never touches the CString header.  ReleaseBuffer
        # only fixes up nDataLength and the NUL terminator -- both are
        # pre-planted (len 1 == strlen, terminator in place), so the
        # call is header bookkeeping with no effect on the atol value.
        # Stubbed ours-side only; inline_ok absorbs the one-sided call
        # from the stream compare (same shape as the lstrlenA stub).
        m.add_stub({'name': 'CString::ReleaseBuffer', 'kind': 'code',
                    'addr': addrs['rb_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
    if side == 'orig':
        # KERNEL32 IAT 0x84713C = lstrlenA, hit by the exe's CString copy
        # ctor 0x7FC98F (locked src -> share pointer -> operator=(char
        # const*) 0x7FCD57 -> lstrlenA at 0x7fcd68).  The unbound slot's
        # file value is the thunk RVA 0x4a373c -- executing it runs mid-
        # instruction garbage that walks g_pBaldurChitin and dies fetching
        # .data 0x8607e0 as code.  Ours' compat CString length-checks with
        # its own statically linked CRT strlen (no IAT), so orig side
        # only, and inline_ok absorbs the one-sided call from the stream
        # compare.  lstrlenA(NULL) is 0 by contract.
        def lstrlena(mch, raw):
            p, n = raw[0], 0
            while p + n and n < 0x100 and \
                    bytes(mch.uc.mem_read(p + n, 1)) != b'\x00':
                n += 1
            return n, None
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat', 'addr': 0x84713C,
                    'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'action': lstrlena})

    # ---- Commit-9 object arms (Exists/Dead/Range/See/IsActive/Detect).
    # The three CAIObjectType resolvers run as stubs on both sides (the
    # real Decode body would drag in CRT string traffic; the c44dc10
    # dispatcher stubs them the same way).  raw[0] is the ecx receiver
    # (the CAIObjectType& copied into the caller frame -- addresses
    # diverge across sides, masked 0); the object argument is a
    # blk_alloc'd blob whose address is identical both sides.
    #   Exists 0x400D: Decode(this) then sub_40D0F0(this, TRUE).
    #   Dead   0x4051: Decode(this) then sub_40D0F0(this, TRUE).
    #   Range  0x4018: sub_40CB20(this, TYPE_AIBASE, FALSE).
    # All three return the sprite pointer when inp['found'] (the trigger
    # resolves), else 0 -- the not-found sets flip the branch both sides.
    resolver_default = {'ret': spr if inp['found'] else 0}
    m.add_stub({'name': 'CAIObjectType::sub_40CCA0', 'kind': 'code',
                'addr': addrs['scca0_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': dict(resolver_default)})
    m.add_stub({'name': 'CAIObjectType::sub_40CB20', 'kind': 'code',
                'addr': addrs['scb20_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': dict(resolver_default)})
    m.add_stub({'name': 'CAIObjectType::sub_40D0F0', 'kind': 'code',
                'addr': addrs['sd0f0_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': dict(resolver_default)})
    # SeeTarget(this, CGameObject*, int): return value IS the seen flag
    # (See 0x401C and Detect 0x4074 both gate on it).  No arg_masks: the
    # target pointer is the identical blk_alloc'd targ cell, and the int
    # is a constant (GetSpecifics).
    m.add_stub({'name': 'CGameAIBase::SeeTarget', 'kind': 'code',
                'addr': addrs['seentgt_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': inp['seen']}})
    # sub_4530F0(this, const CAIObjectType&): void bookkeeping on Range
    # TRUE (field_342.Set).  Void both sides; the CAIObjectType& argument
    # is the gatpage-stub answer (aitype blob, same address both sides).
    m.add_stub({'name': 'CGameAIBase::sub_4530F0', 'kind': 'code',
                'addr': addrs['s4530f0_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # sub_45B6E0(this, const CAIObjectType&): the spell-target slot
    # (field_3BA), own case c45b6e0.  Stubbed because a cause that resolves
    # to nothing passes CAIObjectType::NOONE and ours' static is only
    # constructed by our initialisers, which the emu never runs (its
    # CString members read unmapped in ours' real operator=).
    m.add_stub({'name': 'CGameAIBase::sub_45B6E0', 'kind': 'code',
                'addr': addrs['s45b6e0_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.sents['NOONE'] = 0x8C7708 if side == 'orig' else addrs['noone_ours']
    # IsActive dispatch callees, all thiscall nargs=0 pop=0 (Task 216:
    # the receiver is never counted).  inp['act'] picks exactly one of
    # the three per set -- the object type byte decides the branch.
    m.add_stub({'name': 'CGameSound::IsActive', 'kind': 'code',
                'addr': addrs['sndact_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['act']}})
    m.add_stub({'name': 'CGameSprite::GetActive', 'kind': 'code',
                'addr': addrs['spact_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['act']}})
    m.add_stub({'name': 'CGameTrigger::sub_45B950', 'kind': 'code',
                'addr': addrs['tgact_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['act']}})
    # Orderable(this, int): non-virtual gate inside Detect (0x454C77
    # calls CGameSprite::Orderable 0x728460).  Kept at ret 0 -- the
    # covered Detect sets all take the FALSE path past it, so the
    # return never feeds a branch (the Orderable arm itself is
    # batch-10 work).
    m.add_stub({'name': 'CGameSprite::Orderable', 'kind': 'code',
                'addr': addrs['ord_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # CGameArea::CheckLOS(this, const CPoint*, const CPoint*, const
    # BYTE*, int): raw[0] = ecx = the area blob (same address both
    # sides); idx1/idx2 are cross-side &m_pos pointers (exe packed +6,
    # ours live offset) -- masked; idx3 is the vttpage-answered terrain
    # table pointer (same both sides); idx4 is the orderable BYTE
    # (VC6 pushes sub-dword params with garbage high bits, Task 216).
    m.add_stub({'name': 'CGameArea::CheckLOS', 'kind': 'code',
                'addr': addrs['los_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, 0, 0, None, 0xFF],
                'default': {'ret': inp['los']}})
    # ---- Commit-10 party arms (0x4042 / 0x4043).  GetShare runs as a
    # stub on both sides (the real body walks the object-array hash
    # buckets under the array CRITICAL_SECTION; src/CGameObjectArray.cpp
    # // 0x599A50).  rc codes are the byte globals at 0x85186C-0x851872
    # (SUCCESS 0 / DELETED 2 / SHARED 4 / DENIED 5,
    # src/CGameObjectArray.cpp:11-30); the rc sequence comes from
    # inp['gsr'] per call (repeat-last at the end).  raw[3] is the
    # caller-frame CGameObject* out-slot (written, not compared): the
    # real body stores *ptr = NULL before every branch, so a
    # non-SUCCESS entry plants NULL and SUCCESS plants the shared spr
    # blob.  The receiver is &pGame->m_cObjectArray (embedded at
    # CInfGame+0x372C in BOTH images -- ours' PDB offset is identical),
    # the id is the portrait/overflow value both sides planted, the
    # thread byte is THREAD_ASYNCH (mask 0xFF per ta_mask), and
    # INFINITE is the same 0xFFFFFFFF constant -- so only the out-slot
    # is masked away and the id stays a witness.
    gsr = list(inp['gsr'])
    gsi = [0]

    def gshare(mch, raw, gsr=gsr, gsi=gsi):
        rc = gsr[min(gsi[0], len(gsr) - 1)]
        gsi[0] += 1
        mch.uc.mem_write(raw[3],
                         struct.pack('<I', spr if rc == 0 else 0))
        return rc, None
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'action': gshare})
    # FindItemPersonal / FindItemBags (both sides; // 0x71D310 and
    # // 0x722530): the PartyHasItem arm calls each finder once per
    # character (`FindItemPersonal(...) != -1 || FindItemBags(...) !=
    # -1`).  raw[1] is the caller-frame copy's &m_string1 (mask 0);
    # the two ints are the same 0/FALSE constants on both sides.  rets
    # walk inp['fi'] / inp['fb'] per call (repeat-last), so a [-1, 0]
    # sequence drives the second-character leg while the scalar
    # default covers the one-character sets.
    for nm, key, aa in (('FindItemPersonal', 'fi', 'fip_'),
                        ('FindItemBags', 'fb', 'fib_')):
        seq = inp[key] if isinstance(inp[key], list) else [inp[key]]
        ctr = [0]

        def finder(mch, raw, seq=seq, ctr=ctr):
            r = seq[min(ctr[0], len(seq) - 1)]
            ctr[0] += 1
            return r, None
        m.add_stub({'name': 'CGameSprite::' + nm, 'kind': 'code',
                    'addr': addrs[aa + side], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12,
                    'arg_masks': [None, 0, None, None],
                    'action': finder})
    # CAIObjectType::OfType (both sides; // 0x40AFE0): the InParty
    # match test `pCharacter->GetAIType().OfType(cause, FALSE, FALSE)`.
    # The receiver is the gatpage-stub answer (the aitype blob, same
    # address both sides); raw[1] is &triggerCopy.GetCause() -- the
    # caller-frame copy lives on each side's own stack (mask 0); the
    # two BOOLs are FALSE constants.  The return drives the match.
    m.add_stub({'name': 'CAIObjectType::OfType', 'kind': 'code',
                'addr': addrs['oft_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0, None, None],
                'default': {'ret': inp['oft']}})
    return m


W = dict(trig=0x4010, spec=41, i2=STAT_MAXHITPOINTS, f54c=10, f550=1,
         rand=17, spr_id=0xBEEF, hp=41, stat=7, found=1, morale=100,
         gstate=0x11, roll=10, chr=13, rep=15,
         # Commit-5: Level (clmask/clv) and NumCreature (count/vr).
         clmask=1, clv=(5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
         count=3, vr=30,
         # Commit-6: world-timer m_gameTime (63000 ms -> hour 14).
         gmsec=63000,
         # Commit-9 object arms: sprite GetObjectType byte (0x31 SPRITE),
         # BASE-stats general state (Dead's second read; 0 = alive),
         # SeeTarget/CheckLOS/IsActive-callee answers, Detect cross-area.
         ttype=0x31, bstate=0, seen=1, act=1, los=1, xarea=0,
         # Commit-10 party arms: seated count (None = no plant) +
         # portrait ids, cause instance (None = no plant; a missing
         # plant reads 0, which hits portrait slot 0), GetShare rc
         # sequence, per-character finder answers, OfType answer,
         # overflow size + first cell id.
         num=None, pids=(0x2222,), inst=None, gsr=[0], fi=-1, fb=-1,
         oft=0, ovn=0, ovid=0x4444)

SETS = {
    # Dispatch-only arms: no stub call at all.
    'true': dict(W, trig=0x4023),
    'false': dict(W, trig=0x4030),
    'false-hasinnate': dict(W, trig=0x40C8),
    'unknown-below-table': dict(W, trig=0x4001),
    'unknown-past-table': dict(W, trig=0x40F8),
    # HP family: found sets release the share in the tail.
    'hp-eq': dict(W),
    'hp-gt-boundary': dict(W, trig=0x4011, hp=42, spec=41),
    'hp-gt-at-eq': dict(W, trig=0x4011, hp=41, spec=41),
    'hp-lt-boundary': dict(W, trig=0x4012, hp=40, spec=41),
    'hp-lt-at-eq': dict(W, trig=0x4012, hp=41, spec=41),
    'hp-negative-eq': dict(W, trig=0x4010, hp=-2, spec=-2),
    'hp-notfound': dict(W, found=0),
    # CheckStat family: GetAtOffset(STAT_MAXHITPOINTS).
    'stat-eq': dict(W, trig=0x4044, stat=7, spec=7),
    'stat-gt-boundary': dict(W, trig=0x4045, stat=8, spec=7),
    'stat-lt-boundary': dict(W, trig=0x4046, stat=6, spec=7),
    'stat-negative-eq': dict(W, trig=0x4044, stat=-1, spec=-1),
    'stat-mismatch': dict(W, trig=0x4044, stat=7, spec=9),
    'stat-notfound': dict(W, trig=0x4045, stat=8, spec=7, found=0),
    # Delay: field_54C % spec <= field_550.
    'delay-true': dict(W, trig=0x4027, f54c=10, spec=3, f550=1),
    'delay-boundary': dict(W, trig=0x4027, f54c=6, spec=3, f550=2),
    'delay-false': dict(W, trig=0x4027, f54c=10, spec=3, f550=0),
    # RandomNum family: m_randValue % spec + 1 vs m_specific2.
    'rand-eq': dict(W, trig=0x4047, rand=17, spec=10, i2=8),
    'rand-gt-boundary': dict(W, trig=0x4048, rand=17, spec=10, i2=7),
    'rand-gt-at-eq': dict(W, trig=0x4048, rand=17, spec=10, i2=8),
    'rand-lt-boundary': dict(W, trig=0x4049, rand=17, spec=10, i2=9),
    'rand-mismatch': dict(W, trig=0x4047, rand=17, spec=10, i2=5),
    # ---- Commit 2: string-scope arms (GLOBAL 0x400F / GLOBALGT 0x4034 /
    # GLOBALLT 0x4035 / LOCALS).  'text' switches build() to the Lib/Vars
    # fixture; MakeUpper is a no-op on the already-uppercase names, so
    # Right(GetLength()-6) yields exactly the KNOWN key.
    # EQ: found -> value == spec; miss -> spec == 0 (bResult TRUE iff the
    # specific matches zero).
    'global-eq-true': dict(W, trig=0x400F, text='GLOBALDOOR', spec=5),
    'global-eq-false': dict(W, trig=0x400F, text='GLOBALDOOR', spec=6),
    'global-miss-spec0': dict(W, trig=0x400F, text='GLOBALMISS', spec=0),
    'global-miss-spec5': dict(W, trig=0x400F, text='GLOBALMISS', spec=5),
    # GT: found -> value > spec (signed, setg); miss -> spec < 0.
    'global-gt-boundary': dict(W, trig=0x4034, text='GLOBALDOOR', spec=4),
    'global-gt-at-eq': dict(W, trig=0x4034, text='GLOBALDOOR', spec=5),
    'global-gt-miss-neg': dict(W, trig=0x4034, text='GLOBALMISS', spec=-1),
    'global-gt-miss-zero': dict(W, trig=0x4034, text='GLOBALMISS', spec=0),
    'global-gt-neg-value': dict(W, trig=0x4034, text='GLOBALNEG', spec=-4),
    # LT: found -> value < spec (signed, setl); miss -> spec > 0.
    'global-lt-boundary': dict(W, trig=0x4035, text='GLOBALDOOR', spec=6),
    'global-lt-at-eq': dict(W, trig=0x4035, text='GLOBALDOOR', spec=5),
    'global-lt-miss-pos': dict(W, trig=0x4035, text='GLOBALMISS', spec=1),
    'global-lt-miss-zero': dict(W, trig=0x4035, text='GLOBALMISS', spec=0),
    'global-lt-neg-value': dict(W, trig=0x4035, text='GLOBALNEG', spec=-2),
    # LOCALS scope: GetObjectType gate (planted byte TYPE_SPRITE or one
    # less) then the sprite's locals hash.  'sprite' defaults to 1.
    'locals-eq-true': dict(W, trig=0x400F, text='LOCALSDOOR', spec=6,
                           sprite=1),
    'locals-notsprite': dict(W, trig=0x400F, text='LOCALSDOOR', spec=6,
                             sprite=0),
    'locals-gt-boundary': dict(W, trig=0x4034, text='LOCALSDOOR', spec=5,
                               sprite=1),
    'locals-miss-spec0': dict(W, trig=0x400F, text='LOCALSMISS', spec=0,
                              sprite=1),
    # ---- Commit 3: numeric stat families, same GetTriggerSprite shape
    # as HP (0x4010).  Morale (0x4014-16): the base morale BYTE vs the
    # low byte of the specifics, unsigned.  HPPercent (0x402C/D/E): the
    # sign-extended base hp * 100 / the derived max, signed divide; sets
    # pin hp=41 max=82 -> percent 50 exactly.  StateCheck (0x4037/38):
    # the specifics mask AND the derived general state dword.
    'morale-eq-true': dict(W, trig=0x4014, spec=100),
    'morale-eq-false': dict(W, trig=0x4014, spec=101),
    'morale-gt-boundary': dict(W, trig=0x4015, spec=99),
    'morale-gt-at-eq': dict(W, trig=0x4015, spec=100),
    'morale-lt-boundary': dict(W, trig=0x4016, spec=101),
    'morale-lt-at-eq': dict(W, trig=0x4016, spec=100),
    'hpperc-eq-true': dict(W, trig=0x402C, spec=50, hp=41, stat=82),
    'hpperc-eq-false': dict(W, trig=0x402C, spec=51, hp=41, stat=82),
    'hpperc-gt-boundary': dict(W, trig=0x402E, spec=49, hp=41, stat=82),
    'hpperc-gt-at-eq': dict(W, trig=0x402E, spec=50, hp=41, stat=82),
    'hpperc-lt-boundary': dict(W, trig=0x402D, spec=51, hp=41, stat=82),
    'hpperc-lt-at-eq': dict(W, trig=0x402D, spec=50, hp=41, stat=82),
    'hpperc-neg-lt-boundary': dict(W, trig=0x402D, spec=-49, hp=-41,
                                   stat=82),
    'state-eq-true': dict(W, trig=0x4037, spec=0x1),
    'state-eq-false': dict(W, trig=0x4037, spec=0x2),
    'notstate-eq-true': dict(W, trig=0x4038, spec=0x2),
    'notstate-eq-false': dict(W, trig=0x4038, spec=0x10),
    # ---- Commit 4: Reaction family (0x403C/D/E), one body spelled three
    # times (exe 0x4554D9/0x45554C/0x4555C1).  GetReaction is REAL both
    # sides: roll(10) + charisma "2" + reputation "3" = 15; spec values
    # straddle 15.  The boundary set per GT/LT arm plus the at-equality
    # set, and the object-not-found branch once for the shape.
    'reaction-eq-true': dict(W, trig=0x403C, spec=15),
    'reaction-eq-false': dict(W, trig=0x403C, spec=16),
    'reaction-gt-boundary': dict(W, trig=0x403D, spec=14),
    'reaction-gt-at-eq': dict(W, trig=0x403D, spec=15),
    'reaction-lt-boundary': dict(W, trig=0x403E, spec=16),
    'reaction-lt-at-eq': dict(W, trig=0x403E, spec=15),
    'reaction-notsprite': dict(W, trig=0x403C, spec=15, found=0),
    # Commit-5 Level trio (0x4094 eq / 0x4095 gt / 0x4096 lt): the arm
    # resolves the trigger sprite, then GetClassMaskLevel(0xFFF) sums
    # m_nClassLevels over m_classMask bits.  Boundaries straddle the
    # planted level sum 5.
    'level-eq-true': dict(W, trig=0x4094, spec=5),
    'level-eq-false': dict(W, trig=0x4094, spec=6),
    'level-gt-boundary': dict(W, trig=0x4095, spec=4),
    'level-gt-at-eq': dict(W, trig=0x4095, spec=5),
    'level-lt-boundary': dict(W, trig=0x4096, spec=6),
    'level-lt-at-eq': dict(W, trig=0x4096, spec=5),
    'level-multiclass-sum': dict(W, trig=0x4094, clmask=0x6,
                                 clv=(0, 2, 3, 0, 0, 0, 0, 0, 0, 0, 0),
                                 spec=5),
    'level-zeromask-zero': dict(W, trig=0x4094, clmask=0,
                                clv=(7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                                spec=0),
    'level-notfound': dict(W, trig=0x4094, spec=5, found=0),
    # Commit-5 NumCreature trio (0x4028 eq / 0x4029 lt / 0x402A gt): the
    # count comes from the GetAllInRange stub (write + return), the exe
    # then reads it back through GetCount; boundaries straddle count.
    'numcr-eq-true': dict(W, trig=0x4028, count=3, spec=3),
    'numcr-eq-false': dict(W, trig=0x4028, count=3, spec=4),
    'numcr-gt-boundary': dict(W, trig=0x402A, count=5, spec=4),
    'numcr-gt-at-eq': dict(W, trig=0x402A, count=5, spec=5),
    'numcr-lt-boundary': dict(W, trig=0x4029, count=2, spec=3),
    'numcr-lt-at-eq': dict(W, trig=0x4029, count=2, spec=2),
    'numcr-zero-count': dict(W, trig=0x4028, count=0, spec=0),
    'numcr-vr-passthru': dict(W, trig=0x4028, count=3, spec=3, vr=17),
    # ---- Commit 6: Time family, all REAL code on both sides off the
    # planted m_gameTime (hour = msec % 108000 // 4500; 63000 -> 14).
    # Time 0x401E (eq: sub/neg/sbb/inc), TimeGT 0x4068 (setg), TimeLT
    # 0x4069 (setl) compare the hour against the specifics; the wrap set
    # proves the % 108000 (123000 -> hour 3).  TimeOfDay 0x401F gates
    # the band unsigned (`cmp eax,3 / ja 0x45AB39`), jump table
    # 0x45B1B4: 0 IsDay / 1 IsDusk / 2 IsNight / 3 IsDawn -- each band
    # planted inside its window, plus the out-of-band and negative
    # specifics through the ja.
    'time-eq-true': dict(W, trig=0x401E, spec=14),
    'time-eq-false': dict(W, trig=0x401E, spec=13),
    'time-eq-wrap': dict(W, trig=0x401E, gmsec=123000, spec=3),
    'timegt-boundary': dict(W, trig=0x4068, spec=13),
    'timegt-at-eq': dict(W, trig=0x4068, spec=14),
    'timelt-boundary': dict(W, trig=0x4069, spec=15),
    'timelt-at-eq': dict(W, trig=0x4069, spec=14),
    'tod-day': dict(W, trig=0x401F, spec=0, gmsec=54000),
    'tod-dusk': dict(W, trig=0x401F, spec=1, gmsec=96750),
    'tod-night': dict(W, trig=0x401F, spec=2, gmsec=100000),
    'tod-dawn': dict(W, trig=0x401F, spec=3, gmsec=29250),
    'tod-outofband-spec4': dict(W, trig=0x401F, spec=4),
    'tod-neg-spec': dict(W, trig=0x401F, spec=-1),
    # Commit-7: GlobalTimer arms -- scope in m_string2 (uppercased, cut
    # to six chars), name in m_string1; default gmsec 63000.  A missing
    # variable answers TRUE for 0x4040 (timer never started = expired),
    # FALSE for 0x403F/0x4041.  Found: (ULONG)value < gmsec for 0x4040,
    # == for 0x403F, gmsec strictly below value for 0x4041; 0x40E3 never
    # reads the value.
    'gt-exp-true': dict(W, trig=0x4040, text='TIMER', text2='GLOBAL'),
    'gt-exp-false': dict(W, trig=0x4040, text='LATER', text2='GLOBAL'),
    'gt-exp-miss-true': dict(W, trig=0x4040, text='MISSING', text2='GLOBAL'),
    'gt-exp-neg-false': dict(W, trig=0x4040, text='NEG', text2='GLOBAL'),
    'gt-exp-locals-true': dict(W, trig=0x4040, text='DOOR', text2='LOCALS'),
    'gt-exp-locals-gate': dict(W, trig=0x4040, text='DOOR', text2='LOCALS',
                               sprite=0),
    'gt-exact-true': dict(W, trig=0x403F, text='NOW', text2='GLOBAL'),
    'gt-exact-false': dict(W, trig=0x403F, text='TIMER', text2='GLOBAL'),
    'gt-exact-miss-false': dict(W, trig=0x403F, text='MISSING',
                                text2='GLOBAL'),
    'gt-exact-neg-false': dict(W, trig=0x403F, text='NEG', text2='GLOBAL'),
    'gt-notexp-true': dict(W, trig=0x4041, text='LATER', text2='GLOBAL'),
    'gt-notexp-false': dict(W, trig=0x4041, text='TIMER', text2='GLOBAL'),
    'gt-notexp-miss-false': dict(W, trig=0x4041, text='MISSING',
                                 text2='GLOBAL'),
    'gt-notexp-neg-true': dict(W, trig=0x4041, text='NEG', text2='GLOBAL'),
    'gt-started-true': dict(W, trig=0x40E3, text='TIMER', text2='GLOBAL'),
    'gt-started-miss-false': dict(W, trig=0x40E3, text='MISSING',
                                  text2='GLOBAL'),
    # MYAREA: the rename walks m_pArea->GetHeader() (name at +0 both
    # sides) -> GetArea('AR1000') -> the area's own variable list.
    'gt-exp-myarea-true': dict(W, trig=0x4040, text='TIMER', text2='MYAREA',
                               area='AR1000'),
    'gt-exact-myarea-false': dict(W, trig=0x403F, text='TIMER',
                                  text2='MYAREA', area='AR1000'),
    # Commit-8: NumDead arms -- the lookup name is the "_DEAD" prefix
    # global concatenated onto m_string1, so KNOWN spells those keys
    # with the prefix.  Found: value (the var's +0x28 int via GetIntValue
    # 0x45B600) == specifics for NumDead, > for NumDeadGT, < for
    # NumDeadLT.  Missing variable: NumDead reads specifics == 0, GT
    # specifics < 0, LT specifics > 0.  Boundary values answer FALSE for
    # both GT and LT.
    'nd-eq-hit-true': dict(W, trig=0x4071, text='GOBLIN', spec=5),
    'nd-eq-hit-false': dict(W, trig=0x4071, text='TROLL', spec=5),
    'nd-eq-neghit-true': dict(W, trig=0x4071, text='HAG', spec=-3),
    'nd-miss-zero-true': dict(W, trig=0x4071, text='MISSING', spec=0),
    'nd-miss-neg-false': dict(W, trig=0x4071, text='MISSING', spec=-1),
    'nd-gt-true': dict(W, trig=0x4072, text='TROLL', spec=5),
    'nd-gt-boundary-false': dict(W, trig=0x4072, text='TROLL', spec=12),
    'nd-gt-miss-neg-true': dict(W, trig=0x4072, text='MISSING', spec=-1),
    'nd-gt-miss-zero-false': dict(W, trig=0x4072, text='MISSING', spec=0),
    'nd-lt-true': dict(W, trig=0x4073, text='GOBLIN', spec=9),
    'nd-lt-boundary-false': dict(W, trig=0x4073, text='GOBLIN', spec=5),
    'nd-lt-miss-pos-true': dict(W, trig=0x4073, text='MISSING', spec=1),
    'nd-lt-miss-zero-false': dict(W, trig=0x4073, text='MISSING', spec=0),
    # 49-char string1 -> a 54-char concat: the arm's Left(32) builds and
    # destroys a truncation both sides discard, while the untruncated
    # name still misses; NumDeadLT then answers spec > 0 FALSE.
    'nd-lt-longname-false': dict(W, trig=0x4073, text='GOBLINX' * 7,
                                 spec=0),

    # ---- Commit-9 object arms (docs/evidence/453840-arms-84i.md).
    # Exists 0x400D -> 0x453C9C: Decode(this) + sub_40D0F0(this, TRUE);
    # the resolver stub answers the sprite pointer or 0.
    'exists-true': dict(W, trig=0x400D),
    'exists-notfound-false': dict(W, trig=0x400D, found=0),
    # Dead 0x4051 -> 0x4566A6: NULL || type != SPRITE || derived STATE_DEAD
    # || base STATE_DEAD.  STATE_DEAD = 0x800 (bit 11).
    'dead-notfound-true': dict(W, trig=0x4051, found=0),
    'dead-notsprite-true': dict(W, trig=0x4051, ttype=0x21),
    'dead-derived-true': dict(W, trig=0x4051, gstate=0x800),
    'dead-base-true': dict(W, trig=0x4051, bstate=0x800),
    'dead-alive-false': dict(W, trig=0x4051),
    'dead-bit10-false': dict(W, trig=0x4051, gstate=0x400),
    # Range 0x4018 -> 0x454851.  Geometry: sprite (48,0) -> grid (3,0),
    # this (0,0) -> (0,0), nDistance = 9.  nRange = (GetSpecifics()+1)^2.
    # spec=2 EQ:  9 == 9  | spec=3 LT:  9 < 16 | spec=1 GT:  9 > 4.
    # Boundaries at spec=2 prove == vs < and == vs >.
    'range-notfound-false': dict(W, trig=0x4018, found=0),
    'range-eq-true': dict(W, trig=0x4018, spec=2, i2=1),
    'range-eq-false': dict(W, trig=0x4018, spec=1, i2=1),
    'range-lt-true': dict(W, trig=0x4018, spec=3, i2=2),
    'range-lt-boundary-false': dict(W, trig=0x4018, spec=2, i2=2),
    'range-gt-true': dict(W, trig=0x4018, spec=1, i2=3),
    'range-gt-boundary-false': dict(W, trig=0x4018, spec=2, i2=3),
    'range-mode0-false': dict(W, trig=0x4018, spec=2, i2=0),
    # See 0x401C -> 0x454B03: sub_40CCA0(this, FALSE) resolves the
    # target, then SeeTarget(pObject2, GetSpecifics()).  NO NULL check
    # on pObject2 in the port -- the not-found set pairs found=0 with
    # seen=0 so SeeTarget returns FALSE before any deref (both sides).
    # seen=0 flips the control-flow-driving stub ret (proof set).
    'see-true': dict(W, trig=0x401C),
    'see-los-false': dict(W, trig=0x401C, seen=0),
    'see-notfound-false': dict(W, trig=0x401C, found=0, seen=0),
    # IsActive 0x40D7 -> 0x45A534: NULL || dispatch on GetObjectType --
    # SOUND 0x10 -> CGameSound::IsActive, SPRITE 0x31 -> GetActive,
    # TRIGGER 0x41 -> sub_45B950, others fall through FALSE.
    'isact-null-false': dict(W, trig=0x40D7, found=0),
    'isact-sound-true': dict(W, trig=0x40D7, ttype=0x10),
    'isact-sound-false': dict(W, trig=0x40D7, ttype=0x10, act=0),
    'isact-sprite-true': dict(W, trig=0x40D7),
    'isact-sprite-false': dict(W, trig=0x40D7, act=0),
    'isact-trigger-true': dict(W, trig=0x40D7, ttype=0x41),
    'isact-trigger-false': dict(W, trig=0x40D7, ttype=0x41, act=0),
    'isact-other-false': dict(W, trig=0x40D7, ttype=0x21),
    # Detect 0x4074 -> 0x454C17: resolver + Orderable gate + distance
    # vs visual-range, then CheckLOS inside range, then the area
    # compare.  Port tail: bResult = FALSE; if (distSq <= rangeSq)
    # bResult = CheckLOS(...) != FALSE; then && same-area -- so the far
    # set (vr=2, distSq 9 > 4) yields FALSE with LOS never called.
    # los=0 flips the control-flow-driving stub ret (proof set).
    'dt-notfound-false': dict(W, trig=0x4074, found=0),
    'dt-los-true': dict(W, trig=0x4074),
    'dt-los-false': dict(W, trig=0x4074, los=0),
    'dt-far-false': dict(W, trig=0x4074, vr=2),
    'dt-crossarea-false': dict(W, trig=0x4074, xarea=1),
    # Commit-10 party arms.  0x4042 PartyHasItem scans the seated
    # roster: GetNumCharacters -> GetCharacterId -> GetShare (retry on
    # SHARED/DENIED; any other failure GIVES UP at 0x455B3C and returns
    # FALSE -- src/CGameAIBase.cpp:7833-7835 NOTE) -> the
    # FindItemPersonal/FindItemBags disjunction.  All of them carry
    # `found=1` (GetTriggerSprite must resolve first, like every text
    # set) and the planted roster via `num`.
    'php-true': dict(W, trig=0x4042, num=1, fi=0),
    'php-bags-true': dict(W, trig=0x4042, num=1, fi=-1, fb=0),
    'php-false': dict(W, trig=0x4042, num=1, fi=-1, fb=-1),
    # The give-up deviation: first (and only) GetShare answers DELETED
    # -> immediate FALSE, no finder call at all.
    'php-sharefail-giveup': dict(W, trig=0x4042, num=1, gsr=[2]),
    # Two-seat roster: character 0 misses both finders, character 1
    # hits FindItemPersonal (short-circuiting FindItemBags on that
    # character -- fi=[-1, 0] walks the per-character sequence).
    'php-second-char': dict(W, trig=0x4042, num=2,
                            pids=(0x2222, 0x3333), gsr=[0, 0], fi=[-1, 0]),
    # 0x4043 InParty: GetInstance() from the planted cause instance.
    # != -1 with a portrait hit (GetCharacterPortraitNum 0x5AF4E0, real
    # both sides, scans the planted 6-slot table): ONE GetShare with NO
    # rc check (NOTE at src/CGameAIBase.cpp:7859-7862), then the dead
    # test on the shared sprite's derived state.
    'ip-portrait-alive': dict(W, trig=0x4043, inst=0x2222, num=1),
    'ip-portrait-dead': dict(W, trig=0x4043, inst=0x2222, num=1,
                             gstate=0x811),
    # Portrait MISS with instance != -1 jumps straight to the
    # character-overflow scan (0x456218 je 0x45648E), skipping the
    # party loop.  The overflow leg is real code on both sides
    # (GetSize/GetAt against the planted blob) around the rc-checked
    # GetShare + OfType stubs.
    'ip-portrait-miss-overflow': dict(W, trig=0x4043, inst=0x5555,
                                      num=0, ovn=1, oft=1),
    'ip-portrait-miss-overflow-false': dict(W, trig=0x4043,
                                            inst=0x5555, num=0, ovn=1),
    # Instance == -1 takes the else branch: the party loop
    # (GetCharacterId per seat, rc-checked GetShare that SKIPS an
    # unshareable character and keeps scanning -- NOTE at
    # src/CGameAIBase.cpp:7882-7884 -- the opposite of 0x4042's
    # give-up), then falls through to the same overflow scan.
    'ip-loop-hit': dict(W, trig=0x4043, inst=-1, num=1, oft=1),
    # Match-but-dead: OfType hits, the derived-state test fails, the
    # loop exhausts, the empty overflow scan returns FALSE.
    'ip-loop-dead': dict(W, trig=0x4043, inst=-1, num=1, oft=1,
                         gstate=0x811),
    # First seat unshareable (rc DELETED -> continue), second seat
    # matches -- the skip-and-continue leg 0x4042 never runs.
    'ip-loop-sharefail-skip': dict(W, trig=0x4043, inst=-1, num=2,
                                   pids=(0x2222, 0x3333), gsr=[2, 0],
                                   oft=1),
    # Boundary: zero-seat roster and empty overflow -- the loop skips
    # and the scan exhausts without a single GetShare.
    'ip-noinstance-empty-false': dict(W, trig=0x4043, inst=-1, num=0),
    # Task-260 read (every dispatch id ticked exe <-> ours): arms that
    # had no set and that the planted stubs already reach.
    # MYAREA prefix on the three Global compares: the single string is
    # cut after "MYAREA" and looked up in the caller's area list
    # (('area:AR1000', 'TIMER') = 50000; a missing name reads 0).
    'myarea-eq-true': dict(W, trig=0x400F, text='MYAREATIMER',
                           area='AR1000', spec=50000),
    'myarea-eq-false': dict(W, trig=0x400F, text='MYAREATIMER',
                            area='AR1000', spec=50001),
    'myarea-gt-true': dict(W, trig=0x4034, text='MYAREATIMER',
                           area='AR1000', spec=49999),
    'myarea-gt-at-eq-false': dict(W, trig=0x4034, text='MYAREATIMER',
                                  area='AR1000', spec=50000),
    'myarea-lt-true': dict(W, trig=0x4035, text='MYAREATIMER',
                           area='AR1000', spec=50001),
    'myarea-lt-miss-zero-false': dict(W, trig=0x4035, text='MYAREAMISSING',
                                      area='AR1000', spec=0),
    'myarea-notexp-false': dict(W, trig=0x4041, text='TIMER',
                                text2='MYAREA', area='AR1000'),
    'myarea-started-true': dict(W, trig=0x40E3, text='TIMER',
                                text2='MYAREA', area='AR1000'),
    'locals-gt-at-eq-false': dict(W, trig=0x4034, text='LOCALSDOOR', spec=6),
    'locals-lt-true': dict(W, trig=0x4035, text='LOCALSDOOR', spec=7),
    'locals-lt-notsprite-false': dict(W, trig=0x4035, text='LOCALSDOOR',
                                      spec=7, sprite=0),
    'locals-started-true': dict(W, trig=0x40E3, text='DOOR', text2='LOCALS'),
    # Object arms 0x40E1/0x40F4/0x40F5: the cause resolves through the
    # sub_40CCA0 stub (found=0 -> NULL -> NOONE / FALSE).
    'last-marked-true': dict(W, trig=0x40E1),
    'last-marked-nocause': dict(W, trig=0x40E1, found=0),
    'spell-target-true': dict(W, trig=0x40F4),
    'spell-target-nocause': dict(W, trig=0x40F4, found=0),
    'path-critical-false': dict(W, trig=0x40F5),
    'path-critical-nocause-false': dict(W, trig=0x40F5, found=0),
    # 0x40F6 AnyPCSeesEnemy / 0x40F7 PCInStore: two seats, the roster
    # loop re-reads the seat count every round.
    'any-pc-sees-enemy-true': dict(W, trig=0x40F6, num=2,
                                   pids=(0x2222, 0x3333), seen=1),
    'any-pc-sees-enemy-none': dict(W, trig=0x40F6, num=2,
                                   pids=(0x2222, 0x3333), seen=0),
    'any-pc-sees-enemy-notarget': dict(W, trig=0x40F6, num=2,
                                       pids=(0x2222, 0x3333),
                                       found=0, seen=1),
    'any-pc-sees-enemy-retry': dict(W, trig=0x40F6, num=2,
                                    pids=(0x2222, 0x3333),
                                    gsr=[4, 5, 0], seen=1),
    'any-pc-sees-enemy-empty-false': dict(W, trig=0x40F6, num=0),
    'pc-in-store-none-false': dict(W, trig=0x40F7, num=2,
                                   pids=(0x2222, 0x3333)),
    'pc-in-store-empty-false': dict(W, trig=0x40F7, num=0),
    'always-false-4030': dict(W, trig=0x4030),
}
