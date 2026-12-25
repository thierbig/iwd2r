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

Precedents: c44dc10 (sister dispatcher, g2 seam, dual plants,
symmetric this_init re-snapshot), c401bd0 (stack-arg 'val' cell),
c410b40 (rets_writes through a stack-arg slot).

Expected verdict: EQUAL per set -- the only this-window bytes are the
planted fields; the return value (TRUE/FALSE) is the compared output.
"""

import struct
from pathlib import Path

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
    },
    'returns': 'u32',
}

# exe offsets, frozen (header comments / c44dc10 disasm).
F54C_X, F550_X, RND_X = 0x54C, 0x550, 0x584
S_ID_X = 0x5C                       # CGameObject::m_id
S_BASE_X = 0x5A4                    # CGameSprite::GetBaseStats 0x453190
S_HP_X = S_BASE_X + 0x1C            # m_baseStats.m_hitPoints
S_DERIV_X = 0x920                   # CGameSprite::GetDerivedStats 0x4531A0
DS_MAXHP_X = S_DERIV_X + 0x4        # CDerivedStats::m_nMaxHitPoints /* 0004 */
# int1 param value for the CheckStat arm (ours' CDerivedStats.h:64).
STAT_MAXHITPOINTS = 1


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
    s_max_x, s_max_u = DS_MAXHP_X, nested('m_derivedStats', 'm_nMaxHitPoints')

    this_addr = blk_alloc(0x59A)
    trig = blk_alloc(0x56)   # sizeof(CAITrigger) == 0x56 (pack(2))
    targ = blk_alloc(4)      # cell carrying the const CAITrigger& value

    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x59A,
                [('pTrigger', targ, 4, 'val')])

    # G2 seam: the release tail's ReleaseShare `this` (the game's
    # CGameObjectArray-owning CInfGame), SAME address both sides.
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None
    g2.plant_g2(m, side, addrs, game, chitin,
                {'tstop': 0, 'tcast': 0}, offs=offs)
    m.uc.mem_write(addrs['ta_' + side], bytes([0]))

    # Preseeded heap, IDENTICAL order both sides: this vtable (+0xA4
    # GetTriggerSprite only -- commit-1 arms call no other virtual), the
    # sprite block (id at exe +0x5c AND ours' live m_id, hit points and
    # max hit points at the exe offsets AND ours' live nested offsets).
    gtspage = STUB_PAGE + 0x00
    vt = bytearray(0xA8)
    vt[0xA4:0xA8] = struct.pack('<I', gtspage)
    thisvt = m.preseed_heap(0xA8, bytes(vt), 0)
    sb = bytearray(max(0x40, s_id_u + 4, s_hp_u + 2, s_max_u + 2))
    sb.extend(bytes(0x2000 - len(sb)))
    for at in (s_id_x, s_id_u):
        struct.pack_into('<i', sb, at, inp['spr_id'])
    for at in (s_hp_x, s_hp_u):
        struct.pack_into('<h', sb, at, inp['hp'])
    for at in (s_max_x, s_max_u):
        struct.pack_into('<h', sb, at, inp['stat'])
    spr = m.preseed_heap(len(sb), bytes(sb), 0)

    # this-window plants: vtable, the three number fields the commit-1
    # arms read (Delay/RandomNum), each at the exe offset AND ours'.
    w = m.uc.mem_write
    w(this_addr, struct.pack('<I', thisvt))
    for xo, uo, val, kind in ((f54c_x, f54c_u, inp['f54c'], '<i'),
                              (f550_x, f550_u, inp['f550'], '<h'),
                              (rnd_x, rnd_u, inp['rand'], '<i')):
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
    return m


W = dict(trig=0x4010, spec=41, i2=STAT_MAXHITPOINTS, f54c=10, f550=1,
         rand=17, spr_id=0xBEEF, hp=41, stat=7, found=1)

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
}
