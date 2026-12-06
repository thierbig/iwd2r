"""0x588CB0 CInfButtonArray::sub_588CB0(CButtonData* pButtonData,
                                       BYTE buttonNum, INT nType) [static].

    game = g_pBaldurChitin->GetObjectGame();               (exe: inline
                                                            [chitin+0x1C54];
                                                            ours: real
                                                            GetObjectGame
                                                            [chitin+m_pObjectGame,
                                                            live PDB])
    if (game->GetGroup()->GetCount() == 0) return;         (exe: dword gate
                                                            [game+0x3896] =
                                                            group_exe+0x12;
                                                            ours: real
                                                            GetGroup ->
                                                            game+m_group,
                                                            live PDB, real
                                                            byte GetCount
                                                            [list m_nCount,
                                                            live PDB])
    id = (group->GetGroupList())[0];  delete[] GetGroupList();   (stubbed)
    do { rc = array.GetDeny(id, THREAD_ASYNCH, &pSprite, INFINITE); }
    while (rc == SHARED || rc == DENIED);
    if (rc != SUCCESS) return;                             (no ReleaseDeny)
    switch (nType) {                                       (jump table, 1..4,6)
      1: temp = *pButtonData;                              (exe: rep movsd 0xF;
                                                            ours: 4x movups 0x40)
         sprite.SetQuickWeapon(buttonNum, temp);           (both real)
         slot = pButtonData->m_abilityId.m_itemNum;        (exe WORD +0x1C,
                                                            ours WORD +0x1E)
         in 11..14 ? store slot : store 0   (assert 0x7ef guard; exe signed
                                             pair 0x588f0a/0x588f10, ours
                                             unsigned lea/cmp 0x629ab8 --
                                             equivalent range);
         then store the raw slot byte again, unconditionally (assert 0x7ef);
      2: SetQuickSpell  (exe creature+0x360C, assert 0x7f1, limit 9)
      3: SetQuickItem   (exe creature+0x3828, assert 0x7f0, limit 3)
      4: SetQuickAbility(exe creature+0x38DC, assert 0x7f2, limit 9)
      6: SetQuickSong   (exe creature+0x3AF8, assert 0x7f3, limit 9)
      5/0/7+: no arm -> ReleaseDeny-only tail
    }
    array.ReleaseDeny(id, THREAD_ASYNCH, INFINITE);

The exe inlines the whole chitin/game/group/array plumbing; ours calls the
REAL accessors (GetObjectGame / GetGroup / GetCount / GetObjectArray --
leaf loads, all left unstubbed as in c5959a0), so the only stubs are the
thread/shared calls GetGroupList / operator delete[] / GetDeny /
ReleaseDeny and the noreturn UtilAssert (arg_masks mask ALL FOUR args --
see the UtilAssert stub comment; the line id and literals are
per-source-tree identity, not behavior).  GetGroupList /
GetDeny / ReleaseDeny mask their `this` (index 0): the exe reaches the
group/array sub-objects at game+0x3884 / game+0x372C (frozen listing
literals), ours at CInfGame::m_group / m_cObjectArray resolved live from
the build PDB (task-76b layout rule, c509730 precedent -- the landing
literals 0x3808/0x3690/0x14 drifted with the MFC CList /
CCriticalSection / CArray layout moves and the stale chitin seed read
back NULL through ours' real GetObjectGame, faulting every set at
0x48ef30);
GetDeny also masks the THREAD_ASYNCH byte (index 2, 0xFF) -- ours' `mov
cl,[...]` carries dead upper bytes.  Same drift handling as c5959a0.

Everything except that plumbing runs REAL on both sides: the exe's arms
are inline (rep movsd temp + CButtonData::operator= 0x504690 + byte
stores), ours builds a 0x40 temp with movups and calls its real
SetQuickWeapon/SetQuickSpell/SetQuickItem/SetQuickAbility/SetQuickSong
overloads (thin assert + copy), all unstubbed.

Creature block is HAND-PLACED at BLK_LO+0x6000: the exe's deepest write
is creature+0x3D42 (slot byte 0x3D3A+buttonNum), which cannot fit under
the blk_alloc arena ceiling alongside the 0x1C58 chitin and 0x38A0 game
blocks (0x5554 + 0x3D50 > 0x8000); _build maps the whole BLK region so
the fixed address is fresh zeroed memory on both sides and normalizes
identically.  pButtonData seeds the SAME bytes on both sides: distinct
dwords for copy-extent visibility, and the m_abilityId.m_itemNum slot
WORD at BOTH +0x1C (exe layout, 0x588f06) and +0x1E (ours' layout,
0x629ab4) -- each image reads its own field offset and finds the same
value, one input, no per-side branching.

Returns 'void' -- the exe pops its frame and `ret`s with EAX undefined
(so is ours).

Observed on this tree, 22 sets: 22 EQUAL/EQUAL(state) / 0 DIFF / 0
ERROR.  The
plumbing sets are full EQUAL (gate closed; nType 5/0/7 ReleaseDeny-only
tail; GetDeny non-retry failure exits with no ReleaseDeny, calls 4/4 on
both sides); the retry sets exhaust `rets` into default and reach the
arm.  Every set that reaches an arm floors at EQUAL(state), and the
floor is the honest record: the arms write into the hand-placed creature
block, which is 'other' region for the comparator -- final_state()
replays only the this/arg/heap regions (machine.py), so creature writes
are compared as a raw write SEQUENCE, and that sequence genuinely
differs.  Two causes, both outside this function: (a) the per-side
CGameSprite layout -- the exe's quick-weapon table sits at
creature+0x342C stride 0x3C with slot bytes +0x3D3A, ours at
creature+0x2CE0 stride 0x40 with slot bytes +0x3686 (both write the
same VALUES, each at its own image's offsets -- the accepted class-
layout drift the per-side offsets above already handle); (b) the real
SetQuickWeapon callees store three derived icon values that differ:
exe 0xBA000/0xCA200/0xDA200 at record+0x2A/+0x2E/+0x32 vs ours
0x9A000/0xAA000/0xA000-word at +0x22/+0x26/+0x2A.  Recorded, not
chased: those stores belong to CGameSprite::SetQuickWeapon, a
forbidden-lane function measured by its own row, not this one.
The five over-limit sets terminate inside CUtil::UtilAssert on both
sides with matching control flow (4 calls each, no ReleaseDeny).  The
commissioned DIFF hunt suspected an extra write (orig 34 vs ours 35):
measured on set12, ALL of both sides' writes are 'stack' traffic and
the +1 is frame shape only -- the exe builds its 15-dword rep-movsd
temp and pushes the four UtilAssert args plus ret from a flat frame,
ours builds the same 0x40 temp with eight 8-byte movups stores and
pushes the same args plus ret from a frame with two extra spill slots
(the assert is noreturn, so nothing is popped) -- keep() drops 'stack'
writes and the terminated-run verdict compares only the callee name and
masked args (machine.py run_case), so no modeled write differs.

FINDING (confirmed, recorded, representation-only): the UtilAssert
__LINE__ arg differs -- exe ObjCreature.h 0x7ee weapon / 0x7f1 spell /
0x7f0 item / 0x7f2 ability / 0x7f3 song vs ours CGameSprite.cpp 37308 /
37342 / 37330 / 37354 / 37366 (measured on this tree; the ids recorded
at commit time, 0x91a7/0x91c9/0x91bd/0x91d5/0x91e1, drifted +21 when
CGameSprite.cpp moved under them).  The ported asserts carry OUR copy's
line numbers and our __FILE__/#expr text (CGameSprite.cpp, spaced
conditions) instead of the original's (ObjCreature.h).  The semantic
assert is identical -- same buttonNum limit per arm, same trip inputs,
noreturn on both sides, same call sequence -- so the line id and the
file/expression literal pointers are per-source-tree identity, not
behavior.  CGameSprite is a forbidden lane, so the text difference
stands as recorded here rather than being edited, and the four
UtilAssert args are masked per the documented mechanism (c595eb0
precedent); msg (NULL on both sides) stays compared.  On that basis the
row is all-EQUAL and IS passed to --write-evidence.
"""

import struct

# exe seams, frozen listing literals (the chitin->game member, the
# CAIGroup/CGameObjectArray sub-objects inside CInfGame, and the inlined
# party-count gate).  ours' seams are resolved live in build() from the
# build PDB -- ours really calls GetObjectGame/GetGroup/GetCount, so
# these are fixture seed offsets, not stub pads; the landing literals
# 0x17EC/0x3808/0x3690/0x14 drifted with the layout moves.
EXE_OFF = {'game_in_chitin': 0x1C54, 'group': 0x3884, 'grp_count': 0x12,
           'array': 0x372C}
# exe chitin 0x8CF6DC / ours g_pBaldurChitin are resolved per side from
# the extra table below ('chitin_orig' literal, 'chitin_ours' map
# symbol), never hard-coded here.

CASE = {
    'name': 'CInfButtonArray::sub_588CB0',
    'short': 'CInfButtonArray::sub_588CB0',
    'exe': 0x588CB0,
    'ours': 'CInfButtonArray::sub_588CB0',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getgrouplist_orig': 0x4060E0,
              'getgrouplist_ours': ('map', '?GetGroupList@CAIGroup@@QAEPAHXZ'),
              'opdel_orig': 0x7FC984,
              'opdel_ours': ('map', '??_V@YAXPAX@Z'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releasedeny_orig': 0x59A010,
              # ours' ReleaseDeny returns BYTE and takes UINT timeout
              'releasedeny_ours': ('map', 'CGameObjectArray::ReleaseDeny'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              # vanilla inlines every struct copy; ours may route the
              # by-value CButtonData temp through the imported memcpy.
              'memcpyiat_ours': ('import', 'memcpy')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'orig':
        off = EXE_OFF
        gchitin = addrs['chitin_orig']
    else:
        # ours-side seams resolved live from the build PDB (task-76b
        # layout rule; c509730 / fa1b88edb precedent): our real
        # GetObjectGame/GetGroup/GetCount walk OUR memory, so the seed
        # offsets must match the current build, never a landing literal.
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        mlist = layout.our_offsets(pdb, 'CAIGroup')['m_memberList'][0]
        ig = layout.our_offsets(pdb, 'CInfGame')
        off = {'game_in_chitin': (layout.our_offsets(pdb, 'CBaldurChitin')
                                  ['m_pObjectGame'][0]),
               'group': ig['m_group'][0],
               # CAIGroup::GetCount returns the MFC CList m_nCount inside
               # m_memberList (m_pNodeHead +4, m_pNodeTail +8, count +0xC)
               'grp_count': mlist + 0xC,
               'array': ig['m_cObjectArray'][0]}
        gchitin = addrs['chitin_ours']
    BLK_PTR[0] = BLK_LO
    dummy = blk_alloc(0x10)      # static fn: no this, never dereferenced
    pbd = blk_alloc(0x40)        # *pButtonData (exe sizeof 0x3C, ours 0x40)
    bnblk = blk_alloc(4)         # buttonNum (stack arg 1, val)
    ntblk = blk_alloc(4)         # nType (stack arg 2, val)
    grouplist = blk_alloc(8)     # LONG[1]: [0] = leader id
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x38A0)     # real accessors walk per-side sub-objects
    # the CGameSprite the SetQuick* arms write to: exe tables at +0x342C
    # (stride 0x3C) + slot bytes +0x3D3A -- deeper than blk_alloc can fit
    # next to chitin+game, so a fixed BLK offset inside the mapped region.
    creature = BLK_LO + 0x6000
    m = Machine(side, pe, addrs[side], 'cdecl', dummy, 0x10,
                [('pButtonData', pbd, 0x40, 'ref'),
                 ('buttonNum', bnblk, 4, 'val'),
                 ('nType', ntblk, 4, 'val')])
    for i in range(0x40 // 4):   # distinct dwords: copy extents stay visible
        m.uc.mem_write(pbd + 4 * i, struct.pack('<I', 0xA0000000 + i))
    # m_abilityId.m_itemNum: WORD at exe +0x1C AND ours +0x1E -- both sides
    # get the same bytes, each image reads its own field (see docstring).
    m.uc.mem_write(pbd + 0x1A, struct.pack('<HH', 0x5AA5, 0))    # marker word
    m.uc.mem_write(pbd + 0x1C, struct.pack('<H', inp['slot'] & 0xFFFF))
    m.uc.mem_write(pbd + 0x1E, struct.pack('<H', inp['slot'] & 0xFFFF))
    m.set_arg('buttonNum', 0, struct.pack('<i', inp['buttonNum']))
    m.set_arg('nType', 0, struct.pack('<i', inp['nType']))
    m.uc.mem_write(chitin + off['game_in_chitin'], struct.pack('<I', game))
    # the party gate: exe inline dword [game+group+0x12]; ours real
    # CAIGroup::GetCount byte [game+group+0x14] -- one seed per side.
    m.uc.mem_write(game + off['group'] + off['grp_count'],
                   struct.pack('<I', inp['count']))
    m.uc.mem_write(grouplist, struct.pack('<i', inp['leaderId']))
    m.uc.mem_write(gchitin, struct.pack('<I', chitin))

    m.add_stub({'name': 'CAIGroup::GetGroupList', 'kind': 'code',
                'addr': addrs['getgrouplist_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': grouplist},
                'arg_masks': [0]})   # this at drifted group offsets
    m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                'addr': addrs['opdel_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'default': {'writes': [(2, [creature])], 'ret': inp['deny_rc']},
          # this (drifted array offsets) + BYTE threadNum (ours' mov cl
          # carries dead upper bytes, same mask as c5959a0)
          'arg_masks': [0, None, 0xFF, None, None]}
    if inp.get('deny_rets') is not None:
        gd['rets'] = inp['deny_rets']     # retries, then exhausts to 0 = SUCCESS
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [0, None, 0xFF, None]})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                # mask line + file + expr (keep msg NULL): the __LINE__ id
                # and the literal pointers are per-source-tree identity.
                # Measured on this tree -- exe ObjCreature.h 0x7ee weapon /
                # 0x7f1 spell / 0x7f0 item / 0x7f2 ability / 0x7f3 song vs
                # ours CGameSprite.cpp 37308 / 37342 / 37330 / 37354 /
                # 37366; the assert CONDITION, trip inputs, noreturn tail
                # and call sequence are identical, and CGameSprite is a
                # forbidden lane (recorded in the docstring).  Same
                # mechanism as c595eb0.
                'arg_masks': [0, 0, 0, None]})
    if side == 'ours':
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # party gate closed: no calls at all, no ReleaseDeny
    'set01-gate-closed': dict(count=0, leaderId=1, buttonNum=0, nType=1,
                              slot=0, deny_rc=0, deny_rets=None),
    # nType 1: operator= copy + in-window slot byte stored twice
    'set02-weapon-mid': dict(count=6, leaderId=0x1234, buttonNum=3, nType=1,
                             slot=12, deny_rc=0, deny_rets=None),
    # slot below the 11..14 window: 0 first, then the raw slot byte
    'set03-weapon-low': dict(count=6, leaderId=2, buttonNum=0, nType=1,
                             slot=10, deny_rc=0, deny_rets=None),
    # above the window, at the last valid weapon button (7)
    'set04-weapon-high': dict(count=6, leaderId=3, buttonNum=7, nType=1,
                              slot=15, deny_rc=0, deny_rets=None),
    # window edges 11 and 14
    'set05-weapon-slot-11': dict(count=6, leaderId=4, buttonNum=1, nType=1,
                                 slot=11, deny_rc=0, deny_rets=None),
    'set06-weapon-slot-14': dict(count=6, leaderId=5, buttonNum=4, nType=1,
                                 slot=14, deny_rc=0, deny_rets=None),
    # negative m_itemNum (signed compares): 0 then the raw byte 0xFD
    'set07-weapon-negative': dict(count=6, leaderId=6, buttonNum=5, nType=1,
                                  slot=-3, deny_rc=0, deny_rets=None),
    # nType 2/3/4/6 at their buttonNum limits (edges: <9, <3, <9, <9)
    'set08-spell-btn8': dict(count=5, leaderId=7, buttonNum=8, nType=2,
                             slot=13, deny_rc=0, deny_rets=None),
    'set09-item-btn2': dict(count=5, leaderId=8, buttonNum=2, nType=3,
                            slot=0, deny_rc=0, deny_rets=None),
    'set10-ability-btn8': dict(count=5, leaderId=9, buttonNum=8, nType=4,
                               slot=1, deny_rc=0, deny_rets=None),
    'set11-song-btn8': dict(count=5, leaderId=10, buttonNum=8, nType=6,
                            slot=2, deny_rc=0, deny_rets=None),
    # over-limit asserts: both sides terminate inside UtilAssert
    'set12-assert-weapon': dict(count=5, leaderId=11, buttonNum=8, nType=1,
                                slot=12, deny_rc=0, deny_rets=None),
    'set13-assert-spell': dict(count=5, leaderId=12, buttonNum=9, nType=2,
                               slot=0, deny_rc=0, deny_rets=None),
    'set14-assert-item': dict(count=5, leaderId=13, buttonNum=3, nType=3,
                              slot=0, deny_rc=0, deny_rets=None),
    'set15-assert-ability': dict(count=5, leaderId=14, buttonNum=9, nType=4,
                                 slot=0, deny_rc=0, deny_rets=None),
    'set16-assert-song': dict(count=5, leaderId=15, buttonNum=9, nType=6,
                              slot=0, deny_rc=0, deny_rets=None),
    # nType outside the arms: ReleaseDeny-only tail (in-table 5, ja 0 / 7)
    'set17-type5': dict(count=5, leaderId=16, buttonNum=0, nType=5,
                        slot=0, deny_rc=0, deny_rets=None),
    'set18-type0': dict(count=5, leaderId=17, buttonNum=0, nType=0,
                        slot=0, deny_rc=0, deny_rets=None),
    'set19-type7': dict(count=5, leaderId=18, buttonNum=0, nType=7,
                        slot=0, deny_rc=0, deny_rets=None),
    # GetDeny retries: DENIED once; SHARED then DENIED; then SUCCESS
    'set20-retry-denied': dict(count=5, leaderId=19, buttonNum=0, nType=2,
                               slot=0, deny_rc=0, deny_rets=[5]),
    'set21-retry-shared-denied': dict(count=5, leaderId=20, buttonNum=1, nType=6,
                                      slot=0, deny_rc=0, deny_rets=[4, 5]),
    # non-retry GetDeny failure: exit WITHOUT ReleaseDeny
    'set22-deny-fail': dict(count=5, leaderId=21, buttonNum=0, nType=1,
                            slot=0, deny_rc=1, deny_rets=None),
}
