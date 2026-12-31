"""0x587F80 CInfButtonArray::sub_587F80(BYTE buttonNum, CButtonData&,
INT nType) -- copy the party leader's quick button of one type into
buttonData (cdecl static, evidence row NEEDS-STATE "needs a selected
party sprite").

exe (annotate 0x587F80, /tmp/task97-nsb8/exe-587F80.txt, end 0x58821F):
    game = g_pBaldurChitin 0x8CF6DC -> +0x1C54; gate dword game+0x3896
    (= m_group 0x3884 + m_memberList 6 + exe CPtrList count 0xC): 0 ->
    return BEFORE any call (no GetShare/ReleaseShare).
    GetGroupList 0x4060E0 on game+0x3884; id = first entry; operator
    delete[] 0x7FC984.
    GetShare 0x599A50(id, THREAD_ASYNCH [0x851873] = 0, &stack, -1) on
    game+0x372C; retry while rc == [0x851870] (4) or [0x851871] (5);
    rc != SUCCESS [0x85186c] (0) -> return WITHOUT ReleaseShare.
    switch (nType - 1) over jmp [eax*4+0x588220]: 1 weapon -> GetQuickWeapon
    0x71D4B0(sprite, buttonNum, buttonData) (record filled by the callee,
    out of scope here); 2 spell -> assert 0x7E7 (limit 9), record
    sprite+0x360C; 3 item -> assert 0x7E6 (limit 3), CheckToolTipItem
    0x71B3B0(sprite, buttonNum), record sprite+0x3828; 4 ability ->
    assert 0x7E8 (limit 9), whole-record CButtonData::operator= 0x504690
    from sprite+0x38DC; 6 song -> assert 0x7E9 (limit 9), record
    sprite+0x3AF8; default (nType-1 > 5) -> no arm.  Stride 0x3C; the
    item/spell/song arms inline-copy m_icon (CResRef::operator=
    0x78AC30), +8 dword, m_launcherIcon, +0x14 dword, +0x18 word,
    CAbilityId (0x4B9270) at +0x1A, +0x3A and +0x3B bytes -- the full
    0x3C record (Ghidra's local_8 receivers are wrong; the listing shows
    real edi / edi+0xC receivers).  UtilAssert 0x780C00 is cdecl 4-arg
    and NEVER RETURNS (ends jmp CRT abort 0x7e9bb9; its call sites'
    `add esp,0x10` fallthrough is dead code -- ours' abort() matches, so
    the assert stub is 'noreturn' on BOTH sides and the set6 edge is
    the fix-3 terminated comparison).  Tail:
    ReleaseShare 0x599E70(id, THREAD_ASYNCH, -1).

ours (src/CInfButtonArray.cpp 264): same shape through REAL accessor
calls (GetObjectGame / GetGroup / GetObjectArray -- inlined in the exe,
stubbed inline_ok on ours only, c534c10 rule); the four copy arms run
ours' REAL GetQuickSpell/Item/Ability/Song whose operator= chain writes
the same bytes the exe inlines (memory compare covers them).

Stub waivers (arg_masks / placement), none hiding a semantic diff:
- GetGroupList stubbed BOTH sides: its real body walks the planted
  CAIGroup's member list and allocates -- fixture territory, and its
  contract here is "array whose first entry is the leader id".  The
  stub returns a planted glist block, [glist] = id compared via the
  GetShare id arg and the delete[] arg.  delete[] itself: action
  'free' (c44be10 rule).
- GetShare receiver masked (exe computes game+0x372C inline, ours
  receives the fixture from the stubbed GetObjectArray); flags slot at
  the declared BYTE width (0xFF, exe xor-extends, ours mov cl with
  stale upper ECX, c534c10 rule); &out is a per-side stack local ->
  masked to 0; rets_writes feeds the sprite THROUGH the slot so the
  record reads are exercised (c432a10 rule).  rets scripts the retry
  sequences; the status constants need NO planting -- each side reads
  its own image .data ([0x85186c]=0, [0x851870]=4, [0x851871]=5,
  [0x851873]=0, pefile-verified == our CGameObjectArray SUCCESS/
  SHARED/DENIED/THREAD_ASYNCH).
- ReleaseShare receiver masked, flags byte-width, same rules.
- UtilAssert stubbed both sides with ALL args masked and 'noreturn'
  (exe jmps to CRT abort 0x7e9bb9, ours abort()): the line/file/
  expression pointers are compile-time constants that differ per build
  (0x7E6-0x7E9 vs ours' __LINE__); the terminating CALL itself (arm
  selection, masked args compared by the fix-3 terminated rule) is the
  observable.  The exe call sites' fallthrough after the assert is
  DEAD CODE and is not modeled (never model unreachable behavior).
- FINDING fixed in ours (src/CButtonData.h pack(2), test in
  test_action_bar.cpp): ours compiled CButtonData at default packing --
  m_abilityId at +0x1C (exe +0x1A), the BOOLEANs at +0x3C/+0x3D (exe
  +0x3A/+0x3B), sizeof 0x40 vs exe 0x3C (exe stride: 0x3828-0x360C =
  9*0x3C; ours was 9*0x40) -- so the first 13-run batch DIFFed at
  out-bytes 0x1A/0x1B in every full-record copy (ours' copy window
  starts at 0x1C and leaves 0x1A/0x1B unwritten; the ramped fixture
  bytes coincided on the shifted fields, masking it elsewhere).  The
  item/spell/song/ability arms now copy byte-identically.
- GetQuickWeapon/CheckToolTipItem stubbed both sides (record-only
  boundaries; the delegation call itself is the observable for the
  weapon arm).
- The gate/count, the chitin chain and the four quick arrays are
  planted at EACH side's own offset: exe = frozen listing literals
  (asserted against the src /* NNNN */ comments), ours = build-PDB
  nested/leaf offsets, never an ours-side literal.  Ours' CInfGame
  members drifted before (c432a10/c534c10: 0x4B40->0x4B00,
  0x3878->0x3830) so no equality assert below m_pObjectGame.

SET edges: each nType arm at an in-range buttonNum, the item assert
edge (buttonNum == 3 exactly at the limit is IN range -- jb, so 9
fires the item assert and BOTH SIDES abort at it), the default arms
(nType 0 underflows dec to 0xFFFFFFFF; nType 7 is in-shape default),
the empty-group early return (zero calls), a GetShare status outside
{0,4,5} (return WITHOUT ReleaseShare), and both retry statuses.
"""

import struct
from pathlib import Path

# exe side: frozen listing literals (0x587f85/f9d/fbf/fd0/0ea/05e/143/18f).
# ours side: resolved live in build().
EXE_GCHITIN = 0x8CF6DC        # g_pBaldurChitin
EXE_G_GAME_MEMBER = 0x1C54    # CBaldurChitin -> CInfGame*
EXE_GROUP_COUNT = 0x3896      # m_group 0x3884 + m_memberList 6 + count 0xC
EXE_SPELLS = 0x360C           # CGameSprite::m_quickSpells
EXE_ITEMS = 0x3828            # m_quickItems
EXE_INNATES = 0x38DC          # m_quickInnates
EXE_SONGS = 0x3AF8            # m_quickSongs
RECORD = 0x3C                 # sizeof(CButtonData)

CASE = {
    'name': 'CInfButtonArray::sub_587F80',
    'short': 'BtnArray::sub_587F80',
    'exe': 0x587F80,
    'ours': 'CInfButtonArray::sub_587F80',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': RECORD,      # the buttonData& output record: writes land
    'members': (),            # in the 'this' region (same blk both sides)
    'field_mapped': False,
    'extra': {
        'gsl_orig': 0x4060E0,   'gsl_ours': ('map', '?GetGroupList@CAIGroup@@QAEPAHXZ'),
        'del_orig': 0x7FC984,   'del_ours': ('map', '??_V@YAXPAX@Z'),
        'gs_orig': 0x599A50,    'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rel_orig': 0x599E70,   'rel_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'ua_orig': 0x780C00,    'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gqw_orig': 0x71D4B0,   'gqw_ours': ('map', '?GetQuickWeapon@CGameSprite@@QAEXEAAVCButtonData@@@Z'),
        'ctti_orig': 0x71B3B0,  'ctti_ours': ('map', '?CheckToolTipItem@CGameSprite@@QAEXE@Z'),
        'gchitin_orig': EXE_GCHITIN,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # exe inlines the chitin->game / game->group / game->array chain;
        # ours calls the real accessors (c534c10 rule)
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gg_ours': ('map', '?GetGroup@CInfGame@@QAEPAVCAIGroup@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
    'returns': 'void',
}

SRC = Path(__file__).resolve().parents[3] / 'src'


def rec(marker):
    """One 0x3C CButtonData record: identical bytes everywhere except the
    +0x3B marker, so a wrong-array read shows up as a byte diff."""
    b = bytearray(RECORD)
    b[0:8] = b'REF_ICON\0'                     # m_icon (CResRef)
    b[8:12] = struct.pack('<I', 0x11223344)    # m_name
    b[12:20] = b'LAU_ICON\0'                   # m_launcherIcon
    b[20:24] = struct.pack('<I', 0x55667788)   # m_launcherName
    b[24:26] = struct.pack('<H', 0x0102)       # +0x18 word
    b[26:26 + 0x1E] = bytes(range(0x40, 0x5E))  # m_abilityId (11 fields)
    b[0x3A] = 0                                # m_bDisabled
    b[0x3B] = marker
    return bytes(b)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # small fixtures in the blk area; the chitin/game/sprite objects are
    # big (sprite records reach +0x3D34) so they live in the 1MB heap
    # pool via preseed_heap -- identical order/sizes both sides, so the
    # heap offsets match (c405f60 rule)
    bdata = blk_alloc(RECORD)   # the CButtonData& out record
    btnval = blk_alloc(4)       # cdecl args by value
    ntypeval = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', bdata, RECORD,
                [('buttonNum', btnval, 4, 'val'),
                 ('buttonData', bdata, 4, 'ref'),
                 ('nType', ntypeval, 4, 'val')])
    m.set_arg('buttonNum', 0, struct.pack('<I', inp.get('btn', 0)))
    m.set_arg('nType', 0, struct.pack('<I', inp.get('ntype', 3)))
    chitin = m.preseed_heap(0x2000, b'\0' * 0x1FFF, 0)
    game = m.preseed_heap(0x8000, b'\0' * 0x7FFF, 0)
    sprite = m.preseed_heap(0x6000, b'\0' * 0x5FFF, 0)
    glist = m.preseed_heap(0x10, b'\0' * 0xF, 0)

    # per-side offsets: exe = frozen literals asserted against the src
    # comments; ours = build-PDB live offsets (never a literal)
    if side == 'orig':
        import layout
        off_game = EXE_G_GAME_MEMBER
        off_count = EXE_GROUP_COUNT
        cs = layout.exe_offsets_dir('CGameSprite', SRC)
        assert cs['m_quickSpells'] == EXE_SPELLS, 'exe m_quickSpells drifted'
        assert cs['m_quickItems'] == EXE_ITEMS, 'exe m_quickItems drifted'
        assert cs['m_quickInnates'] == EXE_INNATES, 'exe m_quickInnates drifted'
        assert cs['m_quickSongs'] == EXE_SONGS, 'exe m_quickSongs drifted'
        off_sp, off_it, off_in, off_so = (EXE_SPELLS, EXE_ITEMS,
                                          EXE_INNATES, EXE_SONGS)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        assert off_game == EXE_G_GAME_MEMBER, \
            f'ours m_pObjectGame drifted: {off_game:#x}'
        off_count = layout.nested_offset(
            pdb, 'CInfGame', ('m_group', 'm_memberList', 'm_nCount'))
        cs = layout.our_offsets(pdb, 'CGameSprite')
        off_sp = cs['m_quickSpells'][0]
        off_it = cs['m_quickItems'][0]
        off_in = cs['m_quickInnates'][0]
        off_so = cs['m_quickSongs'][0]

    # g_pBaldurChitin -> chitin -> game chain (exe reads it inline; ours
    # through the real accessors, both sides planted)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_game, struct.pack('<I', game))
    # the party gate: CAIGroup::GetCount() == m_memberList.m_nCount
    m.uc.mem_write(game + off_count,
                   struct.pack('<i', inp.get('count', 1)))
    # the four quick arrays + the OOB slot the item assert arm reads
    m.uc.mem_write(sprite + off_sp, rec(0xA1))
    m.uc.mem_write(sprite + off_it, rec(0xA2))
    m.uc.mem_write(sprite + off_in, rec(0xA3))
    m.uc.mem_write(sprite + off_so, rec(0xA4))
    m.uc.mem_write(sprite + off_it + 9 * RECORD, rec(0xA5))
    # GetGroupList result
    m.uc.mem_write(glist, struct.pack('<i', inp.get('id', 0x2A)))

    m.add_stub({'name': 'CAIGroup::GetGroupList', 'kind': 'code',
                'addr': addrs['gsl_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': glist}})
    m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    rcs = inp.get('rcs') or [inp.get('rc', 0)]
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                # receiver: exe lea game+0x372C vs ours' accessor fixture;
                # flags: BYTE width; &out: per-side stack local
                'arg_masks': [0, None, 0xFF, 0, None],
                'rets': rcs,
                'rets_writes': [[(2, [sprite])] for _ in rcs]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                # both real callees abort (exe jmp 0x7e9bb9, ours
                # abort()): the stub terminates and the fix-3
                # terminated rule compares the masked args
                'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    m.add_stub({'name': 'CGameSprite::GetQuickWeapon', 'kind': 'code',
                'addr': addrs['gqw_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::CheckToolTipItem', 'kind': 'code',
                'addr': addrs['ctti_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0xFF],
                'default': {'ret': 0}})
    if side == 'ours':      # exe inlines these chains (c534c10 rule)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': game}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetGroup', 'kind': 'code',
                    'addr': addrs['gg_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': game + off_group_ours(pdb)},
                    'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': game + off_array_ours(pdb)},
                    'inline_ok': True})
    return m


def off_group_ours(pdb):
    import layout
    return layout.our_offsets(pdb, 'CInfGame')['m_group'][0]


def off_array_ours(pdb):
    import layout
    return layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]


SETS = {
    # item arm, in range: CheckToolTipItem + full 0x3C inline copy
    'set1-item0': dict(ntype=3, btn=0),
    # spell arm at the last in-range slot (limit 9 -> btn 8)
    'set2-spell8': dict(ntype=2, btn=8),
    # ability arm: whole-record CButtonData::operator= path
    'set3-ability1': dict(ntype=4, btn=1),
    # song arm
    'set4-song2': dict(ntype=6, btn=2),
    # weapon arm: delegation call only (record filled by the stubbed
    # callee, out of scope)
    'set5-weapon0': dict(ntype=1, btn=0),
    # item assert edge: buttonNum 9 >= limit 3 fires the assert on both
    # sides (both abort; fix-3 terminated comparison) -- the OOB copy
    # after the assert is dead code, unmodeled
    'set6-assert-item9': dict(ntype=3, btn=9),
    # default arms: nType 7 -> dec/cmp above -> no arm; ReleaseShare still
    'set7-default7': dict(ntype=7, btn=0),
    # nType 5: jump-table entry 4 (pefile-verified 0x5881f5) targets the
    # same no-arm tail without taking the ja default
    'set7b-n5': dict(ntype=5, btn=0),
    # nType 0: dec underflows to 0xFFFFFFFF, same default arm
    'set8-n0': dict(ntype=0, btn=0),
    # empty group: return BEFORE any call (no GetShare, no ReleaseShare)
    'set9-empty': dict(count=0),
    # GetShare status outside {0,4,5}: return WITHOUT ReleaseShare
    'set10-share-fail': dict(rc=1),
    # retry: SHARED (4) then SUCCESS -- GetShare twice, ReleaseShare once
    'set11-retry-shared': dict(rcs=[4, 0]),
    # retry: DENIED (5) then SUCCESS
    'set12-retry-denied': dict(rcs=[5, 0]),
    # the other three assert arms: buttonNum 9 >= limit 9 fires the
    # assert on both sides (both abort; fix-3 terminated comparison) --
    # pins the jb 0x9 limits at 5880b8/588115/58815d
    'set13-spell9': dict(ntype=2, btn=9),
    'set14-ability9': dict(ntype=4, btn=9),
    'set15-song9': dict(ntype=6, btn=9),
}
