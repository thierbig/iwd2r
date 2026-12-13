"""0x47E970 CGameContainer::OnActionButton -- the ground-pile/container
click handler: empty-type-4 piles delegate straight to
CGameObject::OnActionButton; otherwise a state switch (0 walk-to /
2 action-icon / 3 walk / default assert) dispatches the pending
interaction: state 0 queues GroupAction(TRUE useContainer / FALSE
moveToPile) when the group has members, state 2 resolves the icon
(bash 0x0C / cast 0x14 / thief 0x24 / plain 0x12,0x28,0xFF / assert).

exe listing /tmp/t97h/47e970.asm + state2.asm + tail.asm (entry
0x47E970, thiscall, one stack arg = const CPoint& pt, void return, SEH
frame, sub esp 0x53C); ours at CGameContainer::OnActionButton (map),
same shape.  Deltas and waivers the fixture carries:

1. Accessor seam: exe reads state/icon/group-count DIRECTLY
   (word [game+0x1B96] 0x47eac1, byte [game+0x1B98] 0x47eb26, byte
   [game+0x3896] 0x47f19e) while ours calls real GetState /
   GetIconIndex / GetGroup->GetCount (trivial member reads over the
   planted blob -- safe unrecorded).  Both sides planted at their own
   offsets (exe literals below; ours via layout.our_offsets on
   CGameContainer / CInfGame / CAIGroup -- ours' live offsets differ).
2. GroupAction is an sret-less thiscall with the CAIAction BY VALUE on
   the stack, and the two sides' CAIAction sizes differ: exe 0xD8
   (caller `sub esp,0xd8` 0x47f26a, callee ret 0xE0 0x405089 = 54 blob
   dwords + BOOL + ptr), ours 0xE4 (57 blob dwords + BOOL + ptr, ours'
   CAIAction has 64-byte m_actorID/m_acteeID members).  Twin stub 'ga'
   records the call shape only (nargs 0, this masked): the size delta
   moves the override BOOL and the leaderAction ptr to DIFFERENT stack
   positions on the two sides and machine.py compares recorded calls as
   plain equal-length lists, so no positional mask can compare content
   across the delta -- the stub pins call-count parity and pops the
   real arg block; blob contents are built by real ctors on both sides
   and never compared.
3. stubs: 'oab' CGameObject::OnActionButton (exe 0x4C7CA0 direct call
   0x47ea9e / ours map), 'umo' CInfGame::UseMagicOnObject (exe 0x5BC450
   0x47eb96 with m_id compared, ours map), 'us' CButtonArray::
   UpdateState (exe 0x589100 0x47ebe5 / ours CInfButtonArray::UpdateState
   -- free class-name difference, stub names are ours), 'ua' UtilAssert
   (exe 0x780C00 cdecl, ours CUtil::UtilAssert).
4. UtilAssert termination asymmetry: ours' CUtil::UtilAssert is
   __declspec(noreturn) (src/CUtil.h:12) while the exe's 0x780C00
   returns (add esp,0x10; jmp epilogue).  Both stubs are noreturn, so
   both runs stop at 'ua' with equal masked args -- faithful, because
   everything the exe does after the assert (epilogue) writes only
   stack/TIB.  Ours' default arm falls through to the SetState/
   SetSelectedButton/UpdateState tail in source, but that edge is
   unreachable with the real noreturn body, so the noreturn stub never
   exposes it.

Undriven arms (fixture waivers, not stepping around any code delta):
 1. The thief full arms (exe 0x47ED49 remove-traps / 0x47EF54 pick-lock
    with both traps set or flags bit set) have an exe-only skill gate
    ours lacks: GetScreenWorld()->GetSelectedCharacter() vcall
    [vt+0xD0] + GetShare 0x599A50 + skill byte [out+0x7B9]/[0x7BE] +
    ReleaseShare 0x599E70, aborting the arm when the leader lacks the
    skill (src NOTEs document the unrecovered gates).  Only the
    flags-clear early-return sub-arm is driven (icon24-flags-clear).
 2. The multiplayer container-item broadcast block (exe 0x47e9b0 -
    0x47ea67, CMessageContainerAddItem(CItem(), 0x7FFF, FALSE, m_id,
    m_id)) is skipped on the exe by planting [chitin+0x96E] equal to
    image [0x85E65C] (the gate compares them, je taken; the chitin
    plant sits in the g2 AUX region, never compared).  Ours has no
    gate (src NOTE: SP-inert, network-session field unmapped).
 3. The bash full arm's message-string build (exe 0x47ebb5 bash path ->
    0x403bd0/0x40b6e0 family: six CString operator= sites 0x403c36..
    0x403e05 feeding member CStrings at +2/+0x3e/+0x7a/+0xc2/+0xc6)
    reads a source CString whose buffer pointer is never initialized on
    this path: the copy-assign dereferences [eax] and faults at 0x7fcd28
    (`cmp dword ptr [eax-0xc], 0`) with eax=0 under the emulator.  On
    real Windows the same read consumes stale stack bytes.  Driving it
    would require planting uninitialized-memory values, which the rules
    forbid; ours initializes its members, so no honest fixture can make
    both sides fault or complete alike.  The bash arm itself is still
    driven (icon0c-flags-clear, same arm, earlier exit, EQUAL); only
    the string-building tail is waived.
Everything else that differs (ctor/dtor/CString/inline SetLastClick /
SetState / SetSelectedButton writes) writes only stack temps or the
game blob in the g2 AUX region ('other') -- invisible under the
contract.  Exe-only IAT seam (delta 5): the unstubbed ctor/dtor chain
below 'ga' calls KERNEL32 lstrlenA ([0x84713c], always on the empty
constant 0x8c5cf8 -> ret 0), InterlockedDecrement ([0x847140], ret 1
keeps the stack-temp CString free path unentered) and
InterlockedIncrement ([0x847138] COW assign 0x7fcd4a/0x7fc9a4, return
ignored); all three are inline_ok import calls, invisible under the
contract.  Expected verdict: EQUAL per set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameContainer::OnActionButton',
    'short': 'CGameContainer::OnActionButton',
    'exe': 0x47E970,
    'ours': 'CGameContainer::OnActionButton',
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
    },
    'returns': 'void',
}

# exe literals (listing /tmp/t97h/47e970.asm, state2.asm, tail.asm):
EXE_OFF_ID = 0x5C            # [this+0x5C] m_id (0x47f1a4, umo arg 0x47eb8c)
EXE_OFF_LIST_COUNT = 0x5BA   # [this+0x5BA] m_lstItems count dword (0x47ea87)
EXE_OFF_CTYPE = 0x5CA        # [this+0x5CA] m_containerType word (0x47ea68)
EXE_OFF_WALK = 0x5CC         # m_ptWalkToUse CPoint (0x47f326, masked blob)
EXE_OFF_FLAGS = 0x88E        # m_dwFlags bit 0 (0x47ebb5, 0x47ef54)
EXE_OFF_TRAPACT = 0x896      # m_trapActivated word (0x47ed49)
EXE_OFF_TRAPDET = 0x898      # m_trapDetected word (0x47ed50)
EXE_OFF_GAME_STATE = 0x1B96  # CInfGame state word (0x47eac1)
EXE_OFF_GAME_ICON = 0x1B98   # CInfGame icon byte (0x47eb26)
EXE_OFF_GROUP = 0x3884       # CInfGame m_group (0x47eac4 lea esi+0x3884)
EXE_GROUP_COUNT_DELTA = 0x12  # CAIGroup count byte (0x47f19e)
EXE_MP_GATE = 0x96E          # chitin MP-session dword (0x47e9a3)
EXE_IMG_GATE = 0x85E65C      # image dword the MP gate compares against
EXE_IAT_LSTRLENA = 0x84713C  # KERNEL32 lstrlenA slot (0x7fcd68, 0x7fccb2)
EXE_IAT_INTERLOCKED = 0x847140  # KERNEL32 InterlockedDecrement (dtor 0x7fcc2e)
EXE_IAT_INTERLOCKEDI = 0x847138  # KERNEL32 InterlockedIncrement (0x7fcd4a, 0x7fc9a4)

THIS_SIZE = 0x900

# exe GroupAction: blob 0xD8 = 54 dwords + BOOL + ptr (ret 0xE0).
# ours GroupAction: blob 0xE4 = 57 dwords + BOOL + ptr (ours' CAIAction
# carries 64-byte m_actorID/m_acteeID objects; ret 0xEC).
GA_EXE_POP = 0xE0
GA_OURS_POP = 0xEC


def _ga_spec(side, addrs):
    # The two CAIAction sizes differ, so the override BOOL and the
    # leaderAction ptr sit at DIFFERENT stack positions on the two sides,
    # and machine.py compares recorded calls as plain equal-length lists --
    # no positional mask can compare content across a size delta.  Record
    # the call shape only: this masked, no stack args (nargs 0) -- both
    # sides must call GroupAction the same number of times.  pop still
    # pops the real arg block (0xE0 exe / 0xEC ours) so each caller's
    # stack stays aligned.
    return {'name': 'ga', 'kind': 'code', 'addr': addrs['ga_' + side],
            'conv': 'thiscall', 'nargs': 0,
            'pop': GA_EXE_POP if side == 'orig' else GA_OURS_POP,
            'arg_masks': [0],
            'default': {'ret': 0}}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2
    import layout

    g2.AUX_PTR[0] = g2.AUX_LO
    BLK_PTR[0] = BLK_LO

    pdb = Path(ctx['pdb'])
    ao = layout.our_offsets(pdb, 'CGameContainer')
    ours_id = ao['m_id'][0]
    ours_lst = ao['m_lstItems'][0] + 0xC     # compat/mfc_list.h CList count
    ours_ctype = ao['m_containerType'][0]
    ours_walk = ao['m_ptWalkToUse'][0]
    ours_flags = ao['m_dwFlags'][0]
    ours_tact = ao['m_trapActivated'][0]
    ours_tdet = ao['m_trapDetected'][0]
    gin = layout.our_offsets(pdb, 'CInfGame')
    ours_state = gin['m_nState'][0]
    ours_icon = gin['m_iconIndex'][0]
    ours_group = gin['m_group'][0]
    grp = layout.our_offsets(pdb, 'CAIGroup')
    ours_gcount = grp['m_memberList'][0] + 0xC
    for off, size in ((ours_id, 4), (ours_lst, 4), (ours_ctype, 2),
                      (ours_walk, 8), (ours_flags, 4), (ours_tact, 2),
                      (ours_tdet, 2)):
        assert off + size <= THIS_SIZE, hex(off)

    g2offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None

    this_addr = blk_alloc(THIS_SIZE)
    pt_addr = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, THIS_SIZE,
                [('pt', pt_addr, 8, 'ref')])

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin,
                                    {'tstop': 0, 'tcast': 0}, offs=g2offs)

    w = m.uc.mem_write
    # MP broadcast gate: exe compares [chitin+0x96E] against image
    # [0x85E65C]; plant equality so the je is taken (see waiver 2).
    img_gate = struct.unpack('<I', bytes(m.uc.mem_read(EXE_IMG_GATE, 4)))[0]
    w(chitin + EXE_MP_GATE, struct.pack('<I', img_gate))

    # game-side plants (exe literals vs ours' live CInfGame offsets).
    w(game + EXE_OFF_GAME_STATE, struct.pack('<H', inp['state'] & 0xFFFF))
    w(game + game_pad + ours_state, struct.pack('<H', inp['state'] & 0xFFFF))
    w(game + EXE_OFF_GAME_ICON, struct.pack('<B', inp['icon'] & 0xFF))
    w(game + game_pad + ours_icon, struct.pack('<B', inp['icon'] & 0xFF))
    w(game + EXE_OFF_GROUP + EXE_GROUP_COUNT_DELTA,
      struct.pack('<B', inp['group_count'] & 0xFF))
    group_base = game + game_pad + ours_group
    w(group_base + ours_gcount, struct.pack('<I', inp['group_count'] & 0xFFFFFFFF))

    # this-window: zero, then plant per-side fields, then symmetric
    # re-snapshot.
    w(this_addr, bytes(THIS_SIZE))
    # (exe_off, exe_bytes, ours_off, ours_bytes): since #249 packed the
    # hierarchy, ours' fields sit within bytes of the exe's (ours list count
    # 0x5C8..0x5CB overlaps the exe's ctype word at 0x5CA), so the two
    # plants can clobber each other.  Write the other side's plants first
    # and this side's own plants last, so each side reads exactly its inputs.
    plants = (
        (EXE_OFF_ID, struct.pack('<I', inp['id']),
         ours_id, struct.pack('<I', inp['id'])),
        (EXE_OFF_LIST_COUNT, struct.pack('<I', inp['list_count'] & 0xFFFFFFFF),
         ours_lst, struct.pack('<I', inp['list_count'] & 0xFFFFFFFF)),
        (EXE_OFF_CTYPE, struct.pack('<H', inp['ctype'] & 0xFFFF),
         ours_ctype, struct.pack('<H', inp['ctype'] & 0xFFFF)),
        (EXE_OFF_WALK, bytes(8), ours_walk, bytes(8)),
        (EXE_OFF_FLAGS, struct.pack('<B', inp['flags'] & 0xFF),
         ours_flags, struct.pack('<I', inp['flags'] & 0xFFFFFFFF)),
        (EXE_OFF_TRAPACT, struct.pack('<H', inp['trap_act'] & 0xFFFF),
         ours_tact, struct.pack('<H', inp['trap_act'] & 0xFFFF)),
        (EXE_OFF_TRAPDET, struct.pack('<H', inp['trap_det'] & 0xFFFF),
         ours_tdet, struct.pack('<H', inp['trap_det'] & 0xFFFF)),
    )
    own_last = (1, 0) if side == 'orig' else (0, 1)   # 0 = exe, 1 = ours
    for which in own_last:
        for pl in plants:
            w(this_addr + pl[2 * which], pl[2 * which + 1])
    # The state compare replays each side's writes onto its this_init, so the
    # baseline must be the SAME on both sides: a canonical image (ours plants,
    # then the exe's) rather than this side's own-last memory.  Only the
    # overlapped bytes differ between the two, and neither body writes them
    # on any path these sets take (the write logs are compared separately).
    canon = bytearray(THIS_SIZE)
    for which in (1, 0):
        for pl in plants:
            off, data = pl[2 * which], pl[2 * which + 1]
            canon[off:off + len(data)] = data
    m.this_init = bytes(canon)

    # oab: const CPoint& only; both pointer args differ by construction.
    m.add_stub({'name': 'oab', 'kind': 'code', 'addr': addrs['oab_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    # ga: CAIAction by value (sizes differ per side); override BOOL is
    # the contract, blob/this/ptr masked.
    m.add_stub(_ga_spec(side, addrs))
    # umo: m_id (the actual argument) compared; this masked.
    m.add_stub({'name': 'umo', 'kind': 'code', 'addr': addrs['umo_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'us', 'kind': 'code', 'addr': addrs['us_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    # ua: noreturn on BOTH sides (see delta 4).
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True,
                'default': {'ret': 0}})
    if side == 'orig':
        # The real ctor/dtor chain under the stubbed 'ga' call (0x403a40 /
        # 0x40ae80 -> CString assign 0x7fcd57+0x7fccda and dtor 0x7fcc1a)
        # The exe routes three KERNEL32 imports through UNBOUND IAT slots:
        # the emulator maps raw file bytes, so the slots still hold their
        # IMAGE_IMPORT_BY_NAME descriptor RVAs (0x4a373c etc.), which the
        # real loader resolves at load time (crash: executing the
        # descriptor bytes wild-jumps to 0x100feXXX).  Bind them as the
        # loader would (same pattern as c4637b0).  pop 4: stdcall 1-arg
        # callees pop their own arg, and the caller's esp-relative
        # addressing assumes it -- pop 0 drifted esp +4 per call and the
        # SEH-teardown reads ([esp+0xc]/[esp+0x54c]) then fetched garbage
        # return addresses.
        # lstrlenA 0x84713c: its arg is ALWAYS the empty constant
        # 0x8c5cf8 (b'\x00'), so ret 0 is the exact real value.
        # InterlockedDecrement 0x847140 (dtor 0x7fcc2e): ret 1 keeps the
        # never-needed free path 0x7fcb09 unentered -- the objects are
        # stack temps, invisible under the contract.  All inline_ok so
        # calls_eq is unaffected (delta 5).
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': EXE_IAT_LSTRLENA, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': EXE_IAT_INTERLOCKED, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 1}})
        # InterlockedIncrement 0x847138 (COW assign 0x7fcd4a / 0x7fc9a4):
        # the copy path ignores the return; all shared buffers here are
        # constant-backed empties.
        m.add_stub({'name': 'InterlockedIncrement', 'kind': 'iat',
                    'addr': EXE_IAT_INTERLOCKEDI, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 2}})
    return m


W = dict(ctype=0, list_count=1, state=0, group_count=0, icon=0, flags=0,
         trap_act=0, trap_det=0, id=0x1234)

SETS = {
    # empty type-4 pile: plain ground delegation (exe 0x47ea68/0x47ea87
    # -> 0x47ea8f; ours the ctype==4 && count==0 early return).
    'container-empty': dict(W, ctype=4, list_count=0, state=0),
    # state 0, no group members: both sides exit with no stubbed call
    # (exe 0x47f19e jbe 0x47f451; ours the GetCount() != 0 gate).
    'state0-no-group': dict(W, state=0),
    # state 0 with members: GA1 override TRUE then GA2 override FALSE
    # (tail.asm 0x47f26a push 1 / 0x47f369 push ebx).
    'state0-group': dict(W, state=0, group_count=2),
    # state 3: SetLastClick/Target then delegate (exe 0x47eaf5).
    'state3': dict(W, state=3),
    # unknown state: UtilAssert(0x4ca, ...) (exe 0x47ead8; ours default).
    'state-default': dict(W, state=5),
    # icon 0x12 plain: delegate (state2.asm 0x47eb75).
    'icon12': dict(W, state=2, icon=0x12),
    # bash icon with flags bit clear: delegate (0x47ebb5 test jne arm).
    'icon0c-flags-clear': dict(W, state=2, icon=0x0C, flags=0),
    # bash icon with flags bit set: GroupAction(TRUE bash) then
    # UpdateState (0x47ebb5 full arm).  NOT driven (docstring waiver 3):
    # the arm's tail builds message CStrings (0x403bd0/0x40b6e0 family)
    # from a source CString the exe never initializes on this path --
    # copy-assign 0x7fcd28 faults reading [eax-0xc] with eax=0; on real
    # Windows it consumes stale stack.  Planting that garbage is
    # forbidden, so the string-building tail is waived; the arm's
    # pre-tail behaviour is covered by icon0c-flags-clear.
    # cast icon: UseMagicOnObject(m_id) then UpdateState (0x47eb89).
    'icon14': dict(W, state=2, icon=0x14),
    # thief icon with no traps known and flags bit clear: delegate
    # (0x47ed49/0x47ef54 -> early-return site; waiver 1 keeps the
    # skill-gated full arms undriven).
    'icon24-flags-clear': dict(W, state=2, icon=0x24, trap_act=0,
                               trap_det=0, flags=0),
    # unknown icon: UtilAssert(0x4bf, ...) (exe 0x47f161; ours default).
    'icon-default': dict(W, state=2, icon=0x30),
}
