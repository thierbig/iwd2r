"""0x487D10 CGameDoor::OnActionButton -- the door click handler: a
hidden-door arm (flags bit 0x80 set, bit 0x100 clear) delegates straight
to CGameObject::OnActionButton; otherwise a state switch (0 walk-to /
2 action-icon / 3 walk / default assert) dispatches: state 2 resolves
the icon (bash 0x0C with flags bit0 clear+bit1 set -> CAIAction 148 +
GroupAction(NULL_ACTION,TRUE,action) / cast 0x14 -> UseMagicOnObject /
thief 0x24 -> disarm-or-pick skill gate / plain 0x12 -> delegate /
default assert), state 0 queues GroupAction(TRUE useDoor 142) and walks
the party member list choosing the closer destination (inline
GetCloserDestPt: dy1*dy1*16/9 + dx1*dx1 compare), gating the range by
area (_strnicmp "ar5004" -> RANGE/10, "ar5202" -> RANGE/5), then
GroupAction(FALSE moveToPoint) + delete when no member broke the loop.

exe listing 0x487D10..0x488B30 (dis.py 487D10 488B30; entry 0x487D10,
thiscall, one stack arg = const CPoint& pt, void return, ebx = this); ours
at CGameDoor::OnActionButton (map), src/CGameDoor.cpp:1523.  Deltas and
waivers the fixture carries:

1. Accessor seam: exe reads state/icon/group-count/nCharacters/portraits
   and the door id DIRECTLY (word [game+0x1B96] 0x487D87, byte
   [game+0x1B98] 0x487DF7, byte [group+0x12] 0x488636, word [game+0x3846]
   0x488030, dword [game+0x382E] table 0x488044, dword [this+0x5C]
   0x487E51) and the group
   list/count through inline member reads, while
   ours calls real GetState / GetIconIndex / GetCount / GetGroupList /
   GetObjectArray / GetBaseStats / GetSelectedCharacter.  Trivial reads
   over planted blobs: exe inlines them (no stub), ours' GetGroupList /
   GetObjectArray / GetBaseStats are twin stubs 'ggl' / ours-only
   'goa' / 'gbs' (inline_ok -- invisible under the contract); the
   GetSelectedCharacter vcall differs by slot (exe [ewvt+0xD0], ours
   [ewvt+0xC8]) so the fake engine-world vtable carries BOTH slots ->
   one 'gsc' vstub; CGameObject::GetPos is a vcall on both sides at
   [objvt+0x1C] -> 'posv' vstub returning the planted CPoint.
2. GroupAction is a thiscall with the CAIAction BY VALUE on the stack.
   The blob is 0xD8 bytes on BOTH sides (exe callee `ret 0xE0` 0x405089,
   ours `ret 0xE0` 0x4957D5: ours is packed to the exe layout), so the
   twin stub 'ga' (nargs 0, this masked) DECODES it off the real stack:
   action id, the three specific ids, m_dest and m_internalFlags where
   this function stores them ('uninit' = stack leftovers elsewhere),
   the five CStrings as 'empty' or pointer, the ctor-defined head fields
   (+4..+0x1F, 0x40AE80) of actorID / acteeID / acteeID2 with the
   +0x20..+0x3B tail marked when it holds the planted door m_typeAI
   bytes, then the override BOOL (+0xD8) and the leader action (+0xDC,
   decoded the same way, 'NULL' when 0).  A wrong action id, argument,
   override or leader is a DIFF.  (Before Task 260 the stub recorded the
   call shape only.)  The bash arm: the exe copy-constructs the static
   NULL_ACTION 0x8C6118 into the by-value slot (push 0x487F61, call
   0x409090) and passes the bash action as the leader (push 0x487F4F);
   ours passes CAIAction::NULL_ACTION and &action -- the by-value blob is
   the NULL_ACTION copy (id 0) and the decoded leader carries id 148 with
   the door's m_typeAI bytes in its acteeID ('thiefA-full' record).  The
   disarm / pick /
   useDoor / moveToPoint arms pass their own action by value and NULL
   as the leader (push edi 0x488170 / 0x4883D1 / 0x48857D / 0x4888F8).
3. UtilAssert termination asymmetry: ours' CUtil::UtilAssert is
   __declspec(noreturn) (src/CUtil.h:12) while the exe's 0x780C00
   returns -- four sites: state-default 0x487DB0 (then 0x487DB5 add
   esp,0x10; jmp epilogue), icon-default 0x488486, walk GetShare-fail
   0x488693 (add esp,0x10; jmp 0x4887DF
   continues iterating), walk null-group-list 0x4885DE (its cleanup
   chain 0x4885E3..0x48862D).  Both stubs are
   noreturn, so both runs stop at 'ua' with equal masked args --
   faithful, because everything the exe does after the assert (epilogue
   / iterating on with a garbage member id it then fails to share) only
   writes stack temps and stubbed-call args that never execute once the
   stub stops the run.  Ours' walk-assert arm is a `continue` in source,
   unreachable past the noreturn body for the same reason.
4. Area-name compare seam: exe pushes the dword VALUE at [this+0x12]
   directly as the char* (0x4886a0 reload -> 0x488737 / 0x48875e mov
   ecx,[ebx+0x12]) while ours dereferences m_pArea and adds the
   m_header.m_areaName offset.  Fixture plants this+0x12 = area_blob on
   the exe and m_pArea = area_blob - nested_offset('CGameArea',
   ('m_header','m_areaName')) on ours so both recorded arg0 values
   coincide at area_blob.  Twin stub 'cbl': exe hooks 0x7EA8C0 (kind
   code), ours hooks the _strnicmp IAT slot (kind iat); arg1 is the
   literal pointer, which lives in each image's own .rdata -- compared
   as the pointed-to string (arg_cstr: 'cstr:ar5004' then 'cstr:ar5202',
   exe 0x488732 / 0x488763), so the order of the two compares and their
   spelling are decided; count 7 recorded.
5. nRange seam: the exe's RANGE global [0x8D41D8] is runtime-initialised
   (raw image dword is 0; the initialised value is 16 = ours' static
   const CGameDoor::RANGE_DOOR, src/CGameDoor.cpp:24), so the fixture
   plants <i 16 on BOTH sides (exe [0x8D41D8], ours via the map) --
   faithful to the real runtime state.  nRange itself is a local, never
   recorded; the divisors are decided by geometry instead: dist 1 is in
   range under RANGE/10 = 1 ('walk-ar5004-in', `jle` 0x4887BE) and dist
   2 under RANGE/5 = 3 but not under 1 ('walk-ar5202-in'); dist 16 ==
   RANGE is in range ('walk-range-eq', `<=`), 113 is out.
6. status-constant seam: the walk/thief loops compare GetShare results
   against byte constants (TYPE_SPRITE 0x31 gate 0x84C507, SUCCESS 0 /
   SHARED 4 / DENIED 5 at 0x85186C/70/71, THREAD_ASYNCH 0 at 0x851873;
   ours' statics via map, INVALID_INDEX has no map entry -- MSVC inlined
   the -1 literal).  Exe image already holds the right bytes; the plants
   are defensive on both sides.
7. The state-0 walk arm's useDoor action id is the word the compiler
   spilled at [esp+0x10] (0x4884BB `mov cx,[0x847890]` = 142,
   0x4884D0 `mov [esp+0x38],cx`) and reloaded at 0x488554 into the blob
   ([esp+0x114] = action id): initialised, and 'ga' shows id 142,
   specificID m_id, 0, 0, flags 0, leader NULL, override TRUE.  (The
   note of the first version called the word uninitialised: wrong, it
   is the spill.)
   Everything else that differs (CString/CAIAction ctor-dtor chains,
   SetLastClick/SetLastTarget/SetState/SetSelectedButton stores, the
   inline closer-destination arithmetic) writes only stack temps, the
   game blob or the this window ('other'/'this') -- invisible under the
   contract.  Exe-only KERNEL32 IAT seam: the real ctor/dtor chain under
   the stubbed 'ga' calls lstrlenA ([0x84713C], arg always the empty
   constant -> ret 0), InterlockedDecrement ([0x847140], ret 1 keeps the
   stack-temp CString free path unentered) and InterlockedIncrement
   ([0x847138], COW assign, return ignored); all three inline_ok, bound
   as the loader would (c47e970 delta-5 pattern, pop 4 -- stdcall
   callees pop their own arg).
8. m_typeAI seam: the thief arm feeds the DOOR's CGameObject::m_typeAI
   member to CAIObjectType::Set (exe 0x487f1d `add ebx,0x20; push ebx`;
   ours `action.m_acteeID.Set(m_typeAI)`, src/CGameDoor.cpp:1552).  A
   real door carries a default-constructed member, so the fixture plants
   each side's empty-CString pointer into m_sName: exe [0x8C1758] =
   0x8C176C (the singleton the ctor loads, 0x40AE96), ours compat
   g_empty+0xC
   (mfc_string.cpp EmptyData).  Unplanted, BOTH sides fault reading the
   CString header ([ptr-0xC]) -- a fixture gap, not a code delta.  With
   the plant the exe's assign short-circuits (dest data ptr == src, je
   0x7fcd50) and ours' Assign copies zero chars from g_empty; both
   write only stack temps.

Undriven arms (fixture waivers, not stepping around any code delta): only
what lies behind the noreturn 'ua' stub (delta 3) -- the exe's tails after
the four assert calls (0x487DB5, 0x48848B, the null-group-list cleanup
chain 0x4885E3..0x48862D + 0x4889DC, and 0x488698 + the loop-continue
0x4887DF that only that tail jumps to).  143 of the 152 leaders of the exe
function are entered (first version, 22 sets: 140).  Everything else is
driven: hidden (both bits set too), state 3 / default / -1, icons 0x0C
(bit0 set / bit1 set / m_typeAI location 1 and 2), 0x14, 0x24 (disarm x
skill gate / skill 0 / fail / retry, selected out of range / -1 / last
slot, pick x skill 0 / fail / retry / selected out of range, flags bit
clear, only one trap word), 0x12 / 0x28 / 0xFF, icon default (0x30, and
the table edges 0x0B / 0x0D); walk loop: empty, in / out / range boundary
(dist == RANGE) / over, tie, dest2, two and three members, out-then-in,
in-then-out (second never asked), second dest, ar5004 / ar5202 in range
and out, GetShare failing on member 0 and on member 1, null group list.
Loops run their second round ('walk-two-out', 'walk-three-out',
'walk-out-in', 'walk-gs-fail-2nd', 'thiefB-retry', 'thiefB-pick-retry').
Expected verdict: EQUAL per set (EQUAL(state) where the run's own stores
land in the game blob or image lanes -- each side's OnActionButton
prologue writes its game lastClick fields, 'other'/'image' writes that
final_state never replays).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameDoor::OnActionButton',
    'short': 'CGameDoor::OnActionButton',
    'exe': 0x487D10,
    'ours': 'CGameDoor::OnActionButton',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x900,
    'members': (),
    'field_mapped': False,
    'extra': {
        'oab_orig': 0x4C7CA0,   # CGameObject::OnActionButton
        'oab_ours': ('map', '?OnActionButton@CGameObject@@UAEXABVCPoint@@@Z'),
        'ga_orig': 0x404D00,    # CAIGroup::GroupAction (CAIAction by value)
        'ga_ours': ('map', '?GroupAction@CAIGroup@@QAEXVCAIAction@@HPAV2@@Z'),
        'umo_orig': 0x5BC450,   # CInfGame::UseMagicOnObject
        'umo_ours': ('map', '?UseMagicOnObject@CInfGame@@QAEXH@Z'),
        'us_orig': 0x589100,    # CButtonArray::UpdateState
        'us_ours': ('map', '?UpdateState@CInfButtonArray@@QAEXXZ'),
        'ua_orig': 0x780C00,    # UtilAssert (exe returns; ours noreturn)
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin_orig': 0x8CF6DC,  # g_pBaldurChitin (g2 seam)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gs_orig': 0x599A50,    # CGameObjectArray::GetShare(id,flags,&out,to)
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,    # CGameObjectArray::ReleaseShare(id,flags,to)
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'ggl_orig': 0x4060E0,   # CAIGroup::GetGroupList
        'ggl_ours': ('map', '?GetGroupList@CAIGroup@@QAEPAHXZ'),
        'opdel_orig': 0x7FC984,  # operator delete (pGroupList)
        'opdel_ours': ('map', '??3@YAXPAX@Z'),
        'cbl_orig': 0x7EA8C0,   # _strnicmp helper (exe direct)
        'cbl_ours': ('import', '_strnicmp'),
        'gbs_ours': ('map', '?GetBaseStats@CGameSprite@@QAEPAVCCreatureFileHeader@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'spr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'succ_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'sh_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'de_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'range_ours': ('map', '?RANGE_DOOR@CGameDoor@@2HB'),
        'empty_ours': ('map',
                       '?g_empty@?A0x29e36e62@@3UEmptyStringStorage@1@A'),
        'na_ours': ('map', '?NULL_ACTION@CAIAction@@2V1@B'),
    },
    'returns': 'void',
}

# exe literals (listing /tmp/t97e/487d10.asm):
EXE_OFF_ID = 0x5C            # [this+0x5C] m_id (0x487e51, umo arg)
EXE_OFF_TYPEAI = 0x20        # [this+0x20] CGameObject::m_typeAI
EXE_EMPTY_STR = 0x8C176C     # exe empty-CString data: [0x8C1758], the value the
                            # CAIObjectType/CAIAction ctors load (0x40AE96, 0x403AA6)
EXE_NULL_ACTION = 0x8C6118   # CAIAction::NULL_ACTION static (CRT-init'd)
EXE_ACTION_STR = (0x2, 0x3E, 0x7A, 0xC2, 0xC6)  # CString m_pchData slots
EXE_OFF_PAREA = 0x12         # [this+0x12] area-name char* (0x48875e push)
EXE_OFF_FLAGS = 0x5C4        # m_dwFlags dword (0x487d3b)
EXE_OFF_DEST1 = 0x5E0        # m_ptDest1 CPoint (closer-dest compare)
EXE_OFF_DEST2 = 0x5E8        # m_ptDest2 CPoint
EXE_OFF_TRAPACT = 0x64C      # m_trapActivated word (0x488002)
EXE_OFF_TRAPDET = 0x64E      # m_trapDetected word (0x48800f)
EXE_OFF_GAME_STATE = 0x1B96  # CInfGame state word
EXE_OFF_GAME_ICON = 0x1B98   # CInfGame icon byte
EXE_OFF_GAME_EW = 0x1C88     # chitin -> m_pEngineWorld (gsc vcall this)
EXE_OFF_PORTRAITS = 0x382E   # CInfGame m_characterPortraits[6]
EXE_OFF_NCHARS = 0x3846      # CInfGame m_nCharacters word
EXE_OFF_GROUP = 0x3884       # CInfGame m_group
EXE_GROUP_COUNT_DELTA = 0x12  # CAIGroup count byte
EXE_STATUS_SPR = 0x84C507    # TYPE_SPRITE byte (0x31)
EXE_STATUS_SUCC = 0x85186C   # SUCCESS (0)
EXE_STATUS_SHARED = 0x851870  # SHARED (4)
EXE_STATUS_DENIED = 0x851871  # DENIED (5)
EXE_STATUS_TA = 0x851873     # THREAD_ASYNCH (0)
EXE_RANGE = 0x8D41D8         # RANGE_DOOR global (runtime-init 16, delta 5)
EXE_SKILL_DD = 0x7B9         # sprite skill byte DISABLE_DEVICE (0x7B4+5)
EXE_SKILL_OL = 0x7BE         # sprite skill byte OPEN_LOCK (0x7B4+10)
EXE_IAT_LSTRLENA = 0x84713C  # KERNEL32 lstrlenA slot
EXE_IAT_INTERLOCKED = 0x847140  # KERNEL32 InterlockedDecrement
EXE_IAT_INTERLOCKEDI = 0x847138  # KERNEL32 InterlockedIncrement
GSC_VSTUB = 0x300            # GetSelectedCharacter vstub (STUB_PAGE+)
POSV_VSTUB = 0x400           # CGameObject::GetPos vstub (STUB_PAGE+)
EW_SLOT_EXE = 0xD0           # exe GetSelectedCharacter vtable slot
EW_SLOT_OURS = 0xC8          # ours GetSelectedCharacter vtable slot
GETPOS_SLOT = 0x1C           # CGameObject::GetPos vtable slot (both sides)

THIS_SIZE = 0x900

# GroupAction's by-value CAIAction slot: sizeof 0xD6 rounded up to 4 =
# 0xD8 on BOTH sides (exe callee `ret 0xE0` 0x405089; ours `ret 0xE0`
# 0x4957D5 -- ours is packed to the exe layout since 11d4ac47f), then
# the override BOOL at +0xD8 and the leaderAction ptr at +0xDC.
GA_EXE_POP = 0xE0
GA_OURS_POP = 0xE0
GA_SLOT = 0xD8
# exe CAIAction offsets (0x487F25 action id word, 0x487F2F..0x488011
# specific ids at +0xB6/+0xBA/+0xBE and internal flags +0xD2, 0x4888D1
# m_dest +0xCA/+0xCE) -- the same as ours' PDB (static_asserts in
# src/CAIAction.h).
EXE_ACT_ID = 0x0
EXE_ACT_SPEC = (0xB6, 0xBA, 0xBE)
EXE_ACT_DEST = (0xCA, 0xCE)
EXE_ACT_FLAGS = 0xD2
# exe CAIObjectType field offsets: read off the exe ctor 0x40AE80
# (m_sName +0, nEnemyAlly +4 .. m_nClassMask +0x18, nLocationType +0x1C)
# -- identical to ours' PDB layout, so the field list is taken from the
# PDB for both sides.
EXE_TYPE_SIZE = 0x3C
EXE_TYPE_HEAD = 0x20         # the part the ctor 0x40AE80 defines (0x40AEA3..
                            # 0x40AF22); +0x20..+0x3B (m_ptCenter, m_nRadius,
                            # m_rect) are never stored by it -- stack leftovers
                            # on BOTH sides, so they are compared only when
                            # they hold the door's m_typeAI pattern (the bash
                            # arm's acteeID.Set(m_typeAI) copies all 0x3C).
# Slots THIS function writes after the ctor (0x403A40 stores +0, +0xB6..+0xC7
# only; m_dest +0xCA and m_internalFlags +0xD2 start as stack leftovers):
# bash 148 0x487F2F..0x487F44, disarm 28 0x488154..0x488169, pick 145
# 0x4883B5..0x4883CA, useDoor 142 0x488561..0x488576 -- specific ids and
# internal flags; moveToPoint 23 also stores m_dest (0x4888D1, 0x4888D8).
EXE_ACT_WRITES = {148: ('flags',), 28: ('flags',), 145: ('flags',),
                  142: ('flags',), 23: ('dest', 'flags')}


def _ga_spec(side, addrs, act, empty):
    # 'ga' records the CONTENT of the by-value CAIAction (action id, the
    # three specific ids, m_dest, m_internalFlags, each CString empty or
    # not, the ctor-defined CAIObjectType fields of actor/actee/actee2 and
    # whether the rest of each is the door's m_typeAI), the override BOOL
    # and the leader action (its decoded content, 'NULL' when 0), so a
    # wrong id, argument or leader is a DIFF instead of invisible.
    # 'uninit' marks a slot neither the ctor nor this function writes
    # (EXE_ACT_WRITES / EXE_TYPE_HEAD): stack leftovers are not compared.
    def action(m, raw):
        from unicorn.x86_const import UC_X86_REG_ESP
        esp = m.uc.reg_read(UC_X86_REG_ESP)

        def rd(a, n):
            return bytes(m.uc.mem_read(a, n))

        def i32(a):
            return struct.unpack('<i', rd(a, 4))[0]

        def tail_mark(tail, pat):
            if tail == pat:
                return 'm_typeAI'
            if tail[12:] == pat[12:]:
                return 'm_typeAI:rect'
            if tail[:12] == pat[:12]:
                return 'm_typeAI:point'
            return 'uninit'

        def dec(base):
            aid = struct.unpack('<h', rd(base + act['id'], 2))[0]
            r = [aid]
            r += [i32(base + off) for off in act['spec']]
            wr = act['writes'].get(aid, ('flags',))
            r += [i32(base + off) if 'dest' in wr else 'uninit'
                  for off in act['dest']]
            r.append(i32(base + act['flags']) if 'flags' in wr else 'uninit')
            for off in act['str']:
                p = struct.unpack('<I', rd(base + off, 4))[0]
                r.append('empty' if p == empty else hex(p))
            for toff in act['types']:
                for off, name, size in act['fields']:
                    if size % 4 == 0:
                        r += [i32(base + toff + off + 4 * k)
                              for k in range(size // 4)]
                    else:
                        r += list(rd(base + toff + off, size))
                # +0x20..+0x3B: 'uninit' unless they hold the door's planted
                # m_typeAI bytes -- the whole tail (a whole-object copy), or
                # the two ranges CAIObjectType::Set 0x40B6E0 copies itself
                # (0x40B74A: location type 2 -> m_rect; 0x40B76A: type 1 ->
                # m_ptCenter + m_nRadius)
                r.append(tail_mark(rd(base + toff + EXE_TYPE_HEAD,
                                      EXE_TYPE_SIZE - EXE_TYPE_HEAD),
                                   act['typeai']))
            return r

        rec = dec(esp + 4)
        rec.append(struct.unpack('<I', rd(esp + 4 + GA_SLOT, 4))[0])
        leader = struct.unpack('<I', rd(esp + 8 + GA_SLOT, 4))[0]
        rec.append('NULL' if leader == 0 else dec(leader))
        return 0, rec

    return {'name': 'ga', 'kind': 'code', 'addr': addrs['ga_' + side],
            'conv': 'thiscall', 'nargs': 0,
            'pop': GA_EXE_POP if side == 'orig' else GA_OURS_POP,
            'arg_masks': [0], 'action': action}


def typeai_bytes(inp):
    """Bytes for m_typeAI + 4 .. + 0x3C of the planted door: the pattern, or
    (inp 'loc') the pattern with m_nLocationType (+0x1C) replaced by a small
    value, so CAIObjectType::Set 0x40B6E0 copies a tail (1 -> +0x20..+0x2B,
    2 -> +0x2C..+0x3B)."""
    b = bytearray((k * 7 + 3) & 0xFF for k in range(EXE_TYPE_SIZE - 4))
    if 'loc' in inp:
        b[EXE_TYPE_HEAD + 12 - 4:EXE_TYPE_HEAD + 16 - 4] = \
            struct.pack('<i', inp['loc'])
    return bytes(b)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    import g2
    import layout

    g2.AUX_PTR[0] = g2.AUX_LO
    BLK_PTR[0] = BLK_LO

    pdb = Path(ctx['pdb'])
    ao = layout.our_offsets(pdb, 'CGameDoor')
    ours_id = ao['m_id'][0]
    ours_mparea = ao['m_pArea'][0]
    ours_flags = ao['m_dwFlags'][0]
    ours_dest1 = ao['m_ptDest1'][0]
    ours_dest2 = ao['m_ptDest2'][0]
    ours_tact = ao['m_trapActivated'][0]
    ours_tdet = ao['m_trapDetected'][0]
    gin = layout.our_offsets(pdb, 'CInfGame')
    ours_state = gin['m_nState'][0]
    ours_icon = gin['m_iconIndex'][0]
    ours_group = gin['m_group'][0]
    ours_portraits = gin['m_characterPortraits'][0]
    ours_nchars = gin['m_nCharacters'][0]
    cho = layout.our_offsets(pdb, 'CBaldurChitin')
    ours_ew = cho['m_pEngineWorld'][0]
    grp = layout.our_offsets(pdb, 'CAIGroup')
    ours_gcount = grp['m_memberList'][0] + 0xC
    sp = layout.our_offsets(pdb, 'CGameSprite')
    ours_base = sp['m_baseStats'][0]
    ours_typeai = ao['m_typeAI'][0]
    act_str_paths = (('m_actorID', 'm_sName'), ('m_acteeID', 'm_sName'),
                     ('m_acteeID2', 'm_sName'), ('m_string1',),
                     ('m_string2',))
    ours_act_str = [layout.nested_offset(pdb, 'CAIAction', p)
                    for p in act_str_paths]
    aa = layout.our_offsets(pdb, 'CAIAction')
    type_fields = sorted((off, name, size) for name, (off, size) in
                         layout.our_offsets(pdb, 'CAIObjectType').items()
                         if name != 'm_sName')
    assert type_fields[-1][0] + type_fields[-1][2] == EXE_TYPE_SIZE
    assert EXE_OFF_TYPEAI + EXE_TYPE_SIZE == EXE_OFF_ID
    assert ours_typeai + EXE_TYPE_SIZE == ours_id
    assert aa['m_actionID'] == (EXE_ACT_ID, 2) and ours_act_str[0] == 0x2
    head_fields = [f for f in type_fields if f[0] + f[2] <= EXE_TYPE_HEAD]
    assert (len(head_fields) < len(type_fields)
            and head_fields[-1][0] + head_fields[-1][2] == EXE_TYPE_HEAD)
    # every head byte is one field's except the two alignment pads
    # (+9, +0x17), which the ctor 0x40AE80 never stores either
    cov = sorted(off + k for off, name, size in head_fields for k in range(size))
    assert len(cov) == len(set(cov)) and cov[0] == 4
    assert cov[-1] + 1 == EXE_TYPE_HEAD
    assert [a for a in range(4, EXE_TYPE_HEAD) if a not in cov] == [9, 0x17]
    act = {'id': EXE_ACT_ID, 'spec': list(EXE_ACT_SPEC),
           'dest': list(EXE_ACT_DEST), 'flags': EXE_ACT_FLAGS,
           'writes': EXE_ACT_WRITES,
           'typeai': bytes((k * 7 + 3) & 0xFF
                           for k in range(EXE_TYPE_HEAD - 4, EXE_TYPE_SIZE - 4)),
           'str': list(EXE_ACTION_STR), 'types': list(EXE_ACTION_STR[:3]),
           'fields': head_fields}
    if side == 'ours':
        act['spec'] = [aa['m_specificID'][0], aa['m_specificID2'][0],
                       aa['m_specificID3'][0]]
        act['dest'] = [aa['m_dest'][0], aa['m_dest'][0] + 4]
        act['flags'] = aa['m_internalFlags'][0]
        act['str'] = list(ours_act_str)
        act['types'] = list(ours_act_str[:3])
    skills_rel = layout.nested_offset(pdb, 'CCreatureFileHeader',
                                      ('m_skills',))
    area_rel = layout.nested_offset(pdb, 'CGameArea',
                                    ('m_header', 'm_areaName'))
    for off, size in ((ours_id, 4), (ours_mparea, 4), (ours_flags, 4),
                      (ours_dest1, 8), (ours_dest2, 8), (ours_tact, 2),
                      (ours_tdet, 2), (ours_base, 4)):
        assert off + size <= THIS_SIZE, hex(off)

    g2offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None

    this_addr = blk_alloc(THIS_SIZE)
    pt_addr = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, THIS_SIZE,
                [('pt', pt_addr, 8, 'ref')])

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    chitin = g2.aux_alloc(max(g2.CHITIN_SZ, 0x1C9C))
    game = g2.aux_alloc(g2.GAME_SZ)
    game_pad, arrobj = g2.plant_g2(m, side, addrs, game, chitin,
                                   {'tstop': 0, 'tcast': 0}, offs=g2offs)

    w = m.uc.mem_write
    # status constants + range (deltas 5/6): image values are right on
    # the exe except RANGE (raw 0, runtime 16); plants are defensive.
    # Each side's addresses exist only in ITS mapped image -- exe
    # literals write in the orig machine, ours map addrs in ours'.
    if side == 'orig':
        w(EXE_STATUS_SPR, struct.pack('<B', 0x31))
        w(EXE_STATUS_SUCC, struct.pack('<B', 0))
        w(EXE_STATUS_SHARED, struct.pack('<B', 4))
        w(EXE_STATUS_DENIED, struct.pack('<B', 5))
        w(EXE_STATUS_TA, struct.pack('<B', 0))
        w(EXE_RANGE, struct.pack('<i', 16))
    else:
        w(addrs['spr_ours'], struct.pack('<B', 0x31))
        w(addrs['ta_ours'], struct.pack('<B', 0))
        w(addrs['succ_ours'], struct.pack('<B', 0))
        w(addrs['sh_ours'], struct.pack('<B', 4))
        w(addrs['de_ours'], struct.pack('<B', 5))
        w(addrs['range_ours'], struct.pack('<i', 16))

    # CAIAction::NULL_ACTION template blob: a runtime-initialized static
    # (ours has the ??__E dynamic initializer, map 0x4309b0), so the raw
    # image bytes are ZERO.  The real CRT init leaves every CString
    # member pointing at the empty singleton; plant what init produces
    # so the CAIAction copy-ctor chain under the thief arm reads real
    # pointers instead of faulting (fixture seam, like items 5/6).
    if side == 'orig':
        for off in EXE_ACTION_STR:
            w(EXE_NULL_ACTION + off, struct.pack('<I', EXE_EMPTY_STR))
    else:
        for off in ours_act_str:
            w(addrs['na_ours'] + off,
              struct.pack('<I', addrs['empty_ours'] + 0xC))

    # game-side plants (exe literals vs ours' live CInfGame offsets).
    if side == 'orig':
        w(game + EXE_OFF_GAME_STATE, struct.pack('<H', inp['state'] & 0xFFFF))
        w(game + EXE_OFF_GAME_ICON, struct.pack('<B', inp['icon'] & 0xFF))
        w(game + EXE_OFF_NCHARS, struct.pack('<H', 6))
        portraits = b''.join(struct.pack('<I', 0x2001 + i) for i in range(6))
        w(game + EXE_OFF_PORTRAITS, portraits)
        w(game + EXE_OFF_GROUP + EXE_GROUP_COUNT_DELTA,
          struct.pack('<B', inp['gcount'] & 0xFF))
    else:
        w(game + game_pad + ours_state, struct.pack('<H', inp['state'] & 0xFFFF))
        w(game + game_pad + ours_icon, struct.pack('<B', inp['icon'] & 0xFF))
        w(game + game_pad + ours_nchars, struct.pack('<H', 6))
        portraits = b''.join(struct.pack('<I', 0x2001 + i) for i in range(6))
        w(game + game_pad + ours_portraits, portraits)
        w(game + game_pad + ours_group + ours_gcount,
          struct.pack('<I', inp['gcount'] & 0xFFFFFFFF))

    # heap objects, planted in IDENTICAL order both sides so heap
    # addresses (never compared, but aliasing-checked by the run) match.
    # engine-world object: fake vtable with BOTH GetSelectedCharacter
    # slots -> the 'gsc' vstub (delta 1).
    ewvt = bytearray(0x100)
    ewvt[EW_SLOT_OURS:EW_SLOT_OURS + 4] = \
        ewvt[EW_SLOT_EXE:EW_SLOT_EXE + 4] = \
        struct.pack('<I', STUB_PAGE + GSC_VSTUB)
    ewvt_addr = m.preseed_heap(0x100, bytes(ewvt), 0)
    ew_obj = m.preseed_heap(8, struct.pack('<I', ewvt_addr), 0)
    # area-name buffer: exe char* value at this+0x12 and ours'
    # m_pArea->m_header.m_areaName both resolve here (delta 4).
    area_blob = m.preseed_heap(8, b'AR1000\0\0', 0)
    # sprite object: fake vtable with the GetPos slot -> 'posv' vstub;
    # exe reads its skill bytes inline at +0x7B9/+0x7BE, ours through
    # gbs (returns m_baseStats) at ours_base+skills_rel+5/+10.
    objvt = bytearray(0x20)
    objvt[GETPOS_SLOT:GETPOS_SLOT + 4] = \
        struct.pack('<I', STUB_PAGE + POSV_VSTUB)
    objvt_addr = m.preseed_heap(0x20, bytes(objvt), 0)
    sb = bytearray(max(0x800, ours_base + skills_rel + 0x40))
    sb[0:4] = struct.pack('<I', objvt_addr)
    sb[EXE_SKILL_DD] = sb[EXE_SKILL_OL] = inp['skill'] & 0xFF
    sb[ours_base + skills_rel + 5] = inp['skill'] & 0xFF
    sb[ours_base + skills_rel + 10] = inp['skill'] & 0xFF
    spobj = m.preseed_heap(len(sb), bytes(sb), 0)
    # group member id list (n >= 1 so walk sets read real ids).
    n = max(1, inp['gcount'])
    glist = m.preseed_heap(4 * n,
                           b''.join(struct.pack('<I', 0x2001 + i)
                                    for i in range(n)), 0)
    # member position blob (GetPos result).
    cpt = m.preseed_heap(8, struct.pack('<ii', inp['tx'], inp['ty']), 0)
    # second member position ('tx2'/'ty2' sets): GetPos answers (tx,ty)
    # for the FIRST member and (tx2,ty2) for every later one.
    cpt2 = m.preseed_heap(8, struct.pack('<ii', inp.get('tx2', 0),
                                         inp.get('ty2', 0)), 0)

    # engine-world plant: exe reads [chitin+0x1C88], ours [chitin+ours_ew].
    if side == 'orig':
        w(chitin + EXE_OFF_GAME_EW, struct.pack('<I', ew_obj))
    else:
        w(chitin + ours_ew, struct.pack('<I', ew_obj))

    # this-window: zero, then plant per-side fields (plants stay
    # invisible to the state compare -- this_init was snapshotted at
    # Machine construction, before any of these).
    w(this_addr, bytes(THIS_SIZE))
    if side == 'orig':
        w(this_addr + EXE_OFF_ID, struct.pack('<I', inp['id']))
        w(this_addr + EXE_OFF_FLAGS, struct.pack('<B', inp['flags'] & 0xFF))
        w(this_addr + EXE_OFF_TRAPACT, struct.pack('<H', inp['trap_act'] & 0xFFFF))
        w(this_addr + EXE_OFF_TRAPDET, struct.pack('<H', inp['trap_det'] & 0xFFFF))
        w(this_addr + EXE_OFF_DEST1, bytes(8))
        w(this_addr + EXE_OFF_DEST2, struct.pack('<ii', 1000, 1000))
        w(this_addr + EXE_OFF_PAREA, struct.pack('<I', area_blob))
        # CGameObject::m_typeAI.m_sName.m_pchData -> the exe's empty
        # singleton (0x487f1d `add ebx,0x20; push ebx` feeds the Set
        # source; a real door's member is default-constructed to this).
        w(this_addr + EXE_OFF_TYPEAI, struct.pack('<I', EXE_EMPTY_STR))
        # m_typeAI byte fields carry a pattern: the bash arm's
        # acteeID.Set(m_typeAI) is compared field by field through 'ga'.
        w(this_addr + EXE_OFF_TYPEAI + 4, typeai_bytes(inp))
    else:
        w(this_addr + ours_id, struct.pack('<I', inp['id']))
        w(this_addr + ours_flags, struct.pack('<I', inp['flags'] & 0xFFFFFFFF))
        w(this_addr + ours_tact, struct.pack('<H', inp['trap_act'] & 0xFFFF))
        w(this_addr + ours_tdet, struct.pack('<H', inp['trap_det'] & 0xFFFF))
        w(this_addr + ours_dest1, bytes(8))
        w(this_addr + ours_dest2, struct.pack('<ii', 1000, 1000))
        w(this_addr + ours_mparea,
          struct.pack('<I', area_blob - area_rel))
        # ours' m_typeAI.m_sName -> compat EmptyData() (g_empty + the
        # CStringData header, mfc_string.cpp:19) -- what a real
        # construction produces; the this-window plants stay invisible
        # to the state compare (this_init snapshot happens in
        # Machine.__init__, BEFORE these writes).
        w(this_addr + ours_typeai, struct.pack('<I', addrs['empty_ours'] + 0xC))
        w(this_addr + ours_typeai + 4, typeai_bytes(inp))

    # thief/walk share gates: GetShare writes the shared sprite into the
    # out slot (stack_args[2]).  'hit' default for the plain sets,
    # scripted rets for fail (6 = generic failure) and the SHARED-retry.
    gs_hit = {'ret': 0, 'writes': [(2, [spobj])]}
    gs_spec = {'name': 'gs', 'kind': 'code', 'addr': addrs['gs_' + side],
               'conv': 'thiscall', 'nargs': 4, 'pop': 16,
               'arg_masks': [None, None, 0xFF, None, None]}
    if inp['gs'] == 'fail':
        gs_spec['default'] = {'ret': 6}
    elif inp['gs'] == 'retry':
        gs_spec['rets'] = [4, 0]
        gs_spec['rets_writes'] = [[], [(2, [spobj])]]
        gs_spec['default'] = gs_hit
    elif inp['gs'] == 'fail2':
        # walk loop: member 0 shared fine, member 1 fails -> assert.
        gs_spec['rets'] = [0, 6]
        gs_spec['rets_writes'] = [[(2, [spobj])], []]
        gs_spec['default'] = gs_hit
    else:
        gs_spec['default'] = gs_hit
    m.add_stub(gs_spec)
    m.add_stub({'name': 'rs', 'kind': 'code', 'addr': addrs['rs_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # group list provider: gcount 0 never reaches it.
    m.add_stub({'name': 'ggl', 'kind': 'code', 'addr': addrs['ggl_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0],
                'default': {'ret': glist if inp['ggl'] == 'ok' else 0}})
    m.add_stub({'name': 'opdel', 'kind': 'code',
                'addr': addrs['opdel_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    # area-name compare: exe direct helper vs ours' CRT import (delta 4).
    # arg1 (the literal) is compared as the pointed-to string (delta 4).
    cbl_spec = {'name': 'cbl', 'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['cbl_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [None, None, None],
                'arg_cstr': [False, True, False],
                'default': {'ret': 7}}
    if inp['cbl'] == 'ar5004':
        cbl_spec['rets'] = [0]            # first compare matches
    elif inp['cbl'] == 'ar5202':
        cbl_spec['rets'] = [7, 0]         # only the second matches
    m.add_stub(cbl_spec)
    # oab: const CPoint& only; both pointer args differ by construction.
    m.add_stub({'name': 'oab', 'kind': 'code', 'addr': addrs['oab_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    m.add_stub(_ga_spec(side, addrs, act,
                        EXE_EMPTY_STR if side == 'orig'
                        else addrs['empty_ours'] + 0xC))
    # umo: m_id (the actual argument) compared; this masked.
    m.add_stub({'name': 'umo', 'kind': 'code', 'addr': addrs['umo_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'us', 'kind': 'code', 'addr': addrs['us_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    # ua: noreturn on BOTH sides (see delta 3).
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True,
                'default': {'ret': 0}})
    # vstubs behind the fake vtables (delta 1).
    m.add_stub({'name': 'gsc', 'kind': 'code',
                'addr': STUB_PAGE + GSC_VSTUB, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp['sel'] & 0xFFFF}})
    pos_spec = {'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + POSV_VSTUB, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': cpt}}
    if 'tx2' in inp:
        pos_spec['rets'] = [cpt, cpt2]
        pos_spec['default'] = {'ret': cpt2}
    m.add_stub(pos_spec)
    if side == 'ours':
        # exe inlines these accessor reads (delta 1); ours-only stubs,
        # inline_ok so calls_eq is unaffected.
        m.add_stub({'name': 'gbs', 'kind': 'code', 'addr': addrs['gbs_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': spobj + ours_base}})
        m.add_stub({'name': 'goa', 'kind': 'code', 'addr': addrs['goa_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': arrobj}})
    if side == 'orig':
        # The real ctor/dtor chain under the stubbed 'ga' call (CAIAction
        # 0x40ae80 -> CString assign/dtor) routes three KERNEL32 imports
        # through UNBOUND IAT slots; bind them as the loader would
        # (c47e970 delta-5 pattern).  pop 4: stdcall 1-arg callees pop
        # their own arg -- pop 0 drifted esp and the SEH teardown fetched
        # garbage return addresses.
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': EXE_IAT_LSTRLENA, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': EXE_IAT_INTERLOCKED, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 1}})
        m.add_stub({'name': 'InterlockedIncrement', 'kind': 'iat',
                    'addr': EXE_IAT_INTERLOCKEDI, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 2}})
    return m


W = dict(state=0, icon=0, flags=0, trap_act=0, trap_det=0, id=0x1234,
         gcount=0, sel=0, skill=5, tx=0, ty=0, cbl='ok', ggl='ok', gs='hit')

SETS = {
    # hidden door (flags bit 0x80, bit 0x100 clear): delegate (ours
    # src :1528; exe 0x487D3B test arms).
    'hidden': dict(W, flags=0x80),
    # state 3: SetLastClick/Target then delegate (exe 0x487DBD; ours :1675).
    'state3': dict(W, state=3),
    # unknown state: UtilAssert (exe 0x487DB0; ours default, src/CGameDoor.cpp:1681).
    'state-default': dict(W, state=5),
    # state 0, no group members: exit with no stubbed call (ours the
    # GetCount() == 0 gate, src :1692; exe 0x488641 `jbe`).
    'walk-empty': dict(W, state=0),
    # state 0, one far member (10000,0): useDoor GA, walk loop, both
    # area compares miss, no break -> moveToPoint GA + delete.  Closer
    # dest = m_ptDest2; dist ~8.3e7 > any range -> out.
    'walk-out': dict(W, state=0, gcount=1, tx=10000),
    # member AT (0,0): dist 0 breaks the loop after ReleaseShare -> no
    # moveToPoint GA.
    'walk-in': dict(W, state=0, gcount=1),
    # two far members: two full loop iterations, no break -> moveToPoint.
    'walk-two-out': dict(W, state=0, gcount=2, tx=10000),
    # ar5004 matches on the FIRST compare -> range /10, still out of
    # range; the second compare never runs.
    'walk-ar5004': dict(W, state=0, gcount=1, tx=10000, cbl='ar5004'),
    # ar5202 matches on the SECOND compare -> range /5, still out.
    'walk-ar5202': dict(W, state=0, gcount=1, tx=10000, cbl='ar5202'),
    # GetShare fails: UtilAssert (exe 0x488693; ours src :1726, noreturn).
    'walk-gs-fail': dict(W, state=0, gcount=1, gs='fail'),
    # GetGroupList NULL: UtilAssert (ours src :1711; exe 0x4885DE).
    'walk-null-ggl': dict(W, state=0, gcount=1, ggl='null'),
    # icon 0x12 plain: delegate (ours case 18,
    # src :1569; exe 0x487E3D).
    'icon-plain': dict(W, state=2, icon=0x12),
    # bash icon with flags bit0 clear + bit1 set: GA(TRUE bash 148) then
    # UpdateState (exe 0x487E7D; ours src :1549).
    'thiefA-full': dict(W, state=2, icon=0x0C, flags=0x02),
    # bash icon with flags bit clear: delegate.
    'thiefA-flags-clear': dict(W, state=2, icon=0x0C, flags=0),
    # cast icon: UseMagicOnObject(m_id) then UpdateState.
    'icon-spell': dict(W, state=2, icon=0x14),
    # unknown icon: UtilAssert (exe jump-table default 0x488476; ours src :1672).
    'icon-default': dict(W, state=2, icon=0x30),
    # thief icon, traps known + flags bit set, selected 0 has skill 5:
    # selected vcall, GetShare hit, ReleaseShare, GA(TRUE disarm 28),
    # UpdateState (ours src :1584; exe 0x488002).
    'thiefB-disarm': dict(W, state=2, icon=0x24, flags=0x02, trap_act=1,
                          trap_det=1, sel=0, skill=5),
    # same but skill 0: the skill gate aborts the arm after ReleaseShare.
    'thiefB-skill0': dict(W, state=2, icon=0x24, flags=0x02, trap_act=1,
                          trap_det=1, sel=0, skill=0),
    # GetShare fails on the selected character: no ReleaseShare, the arm
    # still queues GA + UpdateState (ours rc != SUCCESS skips the gate).
    'thiefB-fail': dict(W, state=2, icon=0x24, flags=0x02, trap_act=1,
                        trap_det=1, sel=0, gs='fail'),
    # GetShare returns SHARED once then SUCCESS: retry loop, one
    # ReleaseShare, GA + UpdateState.
    'thiefB-retry': dict(W, state=2, icon=0x24, flags=0x02, trap_act=1,
                         trap_det=1, sel=0, gs='retry'),
    # thief icon, no traps known, flags bit set: the pick-lock arm --
    # same shape as disarm with OPEN_LOCK (10) and CAIAction 145.
    'thiefB-pick': dict(W, state=2, icon=0x24, flags=0x02, trap_act=0,
                        trap_det=0, sel=0, skill=5),
    # thief icon with nothing to pick or disarm (flags bit clear):
    # delegate (ours src :1623).
    'thiefB-nothing': dict(W, state=2, icon=0x24, trap_act=0, trap_det=0),
    # --- Task-260 additions (every 'ga' call now compares the decoded
    # CAIAction, the override BOOL and the leader) ---
    # bash icon with BOTH flag bits: bit0 set -> delegate.
    'thiefA-flag1': dict(W, state=2, icon=0x0C, flags=0x03),
    # bash arm with door m_typeAI.m_nLocationType = 1: the actee the leader
    # carries is Set(m_typeAI), which copies m_ptCenter + m_nRadius (exe
    # 0x40B76A arm) -- the decoded actee tail must hold the planted bytes.
    'thiefA-loc1': dict(W, state=2, icon=0x0C, loc=1),
    # ... = 2: Set copies m_rect (exe 0x40B741 arm).
    'thiefA-loc2': dict(W, state=2, icon=0x0C, loc=2),
    # disarm arm, selected >= m_nCharacters (6): INVALID_INDEX id (exe
    # 0x488039 arm; ours nSelectedId stays INVALID_INDEX).
    'thiefB-disarm-sel-oob': dict(W, state=2, icon=0x24, flags=0x02,
                                  trap_act=1, trap_det=1, sel=6, skill=5),
    # selected -1: the SIGNED compare takes the in-range arm and indexes
    # m_characterPortraits[-1] (exe `cmp ax,[esi+0x3846]; jl`, 0x488037).
    'thiefB-disarm-sel-neg': dict(W, state=2, icon=0x24, flags=0x02,
                                  trap_act=1, trap_det=1, sel=-1, skill=5),
    'thiefB-pick-sel-oob': dict(W, state=2, icon=0x24, flags=0x02, sel=6,
                                skill=5),
    # pick-lock arm (exe 0x48820F..0x488471): skill 0 aborts, GetShare
    # fail still queues, SHARED-then-SUCCESS retries (0x48824B loop head).
    'thiefB-pick-skill0': dict(W, state=2, icon=0x24, flags=0x02, sel=0,
                               skill=0),
    'thiefB-pick-fail': dict(W, state=2, icon=0x24, flags=0x02, sel=0,
                             skill=5, gs='fail'),
    'thiefB-pick-retry': dict(W, state=2, icon=0x24, flags=0x02, sel=0,
                              skill=5, gs='retry'),
    # only one of the two trap words set: the disarm gate needs BOTH.
    'thiefB-act-only': dict(W, state=2, icon=0x24, flags=0x02, trap_act=1,
                            sel=0, skill=5),
    'thiefB-det-only': dict(W, state=2, icon=0x24, flags=0x02, trap_det=1,
                            sel=0, skill=5),
    # member next to m_ptDest2 (999,999): the closer-dest ternary must
    # pick dest2 (dist 2) -> in range, no moveToPoint.
    'walk-in-dest2': dict(W, state=0, gcount=1, tx=999, ty=999),
    # (0,3): dist = 9*16/9 = 16 == nRange -> `<=` breaks the loop;
    # (0,4): 113 > 16 -> moveToPoint.
    'walk-range-eq': dict(W, state=0, gcount=1, tx=0, ty=3),
    'walk-range-over': dict(W, state=0, gcount=1, tx=0, ty=4),
    # ar5004: nRange 1, dist (0,1) = 1 -> in range on the boundary;
    # ar5202: nRange 3, dist (1,1) = 2 -> in range.
    'walk-ar5004-in': dict(W, state=0, gcount=1, tx=0, ty=1,
                           cbl='ar5004'),
    'walk-ar5202-in': dict(W, state=0, gcount=1, tx=1, ty=1,
                           cbl='ar5202'),
    # equidistant to both dests (500,500): tie -> dest2 (exe `jl` not
    # taken, 0x488720), out of range -> moveToPoint to dest2 (1000,1000).
    'walk-tie': dict(W, state=0, gcount=1, tx=500, ty=500),
    # first member out of range, second in range: the loop runs a second
    # round and breaks at index 1 (no moveToPoint).
    'walk-out-in': dict(W, state=0, gcount=2, tx=10000, ty=0, tx2=5,
                        ty2=0),
    # first member in range with two members: the second is never asked.
    'walk-in-two': dict(W, state=0, gcount=2, tx=0, ty=0, tx2=10000,
                        ty2=0),
    # both out, the second nearer to dest2: moveToPoint carries the LAST
    # member's closer dest.
    'walk-out-dest2': dict(W, state=0, gcount=2, tx=10000, ty=0, tx2=600,
                           ty2=600),
    # hidden bit AND seen bit 0x100: not hidden, the switch runs (plain
    # icon -> delegate).
    'hidden-locked': dict(W, state=2, icon=0x12, flags=0x180),
    # state word 0xFFFF (-1 signed): neither 0, 2 nor 3 -> assert.
    'state-neg': dict(W, state=0xFFFF),
    # icon byte table edges: 0x0B (one below bash), 0x0D (one above),
    # 0x28 and 0xFF (the other two delegate entries).
    'icon-default-0B': dict(W, state=2, icon=0x0B),
    'icon-default-0D': dict(W, state=2, icon=0x0D),
    'icon-plain-28': dict(W, state=2, icon=0x28),
    'icon-plain-ff': dict(W, state=2, icon=0xFF),
    # disarm arm with the LAST portrait slot (selected 5 of 6).
    'thiefB-disarm-sel-last': dict(W, state=2, icon=0x24, flags=0x02,
                                   trap_act=1, trap_det=1, sel=5, skill=5),
    # walk loop, member 0 in range but... no: member 0 far (shared +
    # released), member 1 fails GetShare -> assert in the second round.
    'walk-gs-fail-2nd': dict(W, state=0, gcount=2, tx=10000, gs='fail2'),
    # three far members: three full rounds, moveToPoint carries member
    # 2's closer dest.
    'walk-three-out': dict(W, state=0, gcount=3, tx=10000),
}
