"""0x4F80B0 CMessageAddAction::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    CAIObjectType objectType(0,...,0,-1,0,0);          (11-arg ctor, stubbed:
        neither side lays the temp out -- ours' CAIObjectType is 64 bytes vs
        the exe's 60 (issue #218 family), so the object is NEVER given
        physical writes on either side; all field traffic through it is
        stub-swallowed and the verdict rests on the body's own writes)
    UTIL_ASSERT(pData != NULL);                        (conditional call; the
        NULL set drives it.  NB the exe's UtilAssert RETURNS and would walk
        on into `mov ecx,[esi+edi+4]` reads of the NULL wire -- emulating
        that segfault is neither possible nor interesting, so the stub is
        noreturn on BOTH sides: assert == halt, both record the same
        termination and the exe's continue-into-NULL UB is documented here
        rather than copied)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH (3);        (bytes [0:3] never read)
    remotePlayerID   = *(PLAYER_ID*)(pData+3);
    remoteObjectID   = *(LONG*)(pData+7);
    if (!Find(remotePlayerID, remoteObjectID, &localObjectID)) return FALSE;
                                                       (0x59b300 / 0x5a0ae0;
                                                       miss set returns 0)
    m_targetId = localObjectID;                        (stub's rets_writes put
        findLocals[0] in the caller's &localObjectID slot, so the recorded
        this-write carries it -- compared in state)
    m_action.m_actionID = *(SHORT*)(pData+0xB);        (this+0xC both sides)
    for index in 0..2:
        nameLength = *(SHORT*)(pData+cnt); cnt += 2;
        CString sName(pData+cnt, nameLength);          (ctor stubbed; `this`
            and args equal on both sides -- the name bytes themselves are
            never observed, only cnt arithmetic via the later SetSpecialCase
            arg pointer)
        objectType.m_sName = sName;                    (operator= stubbed)
        9 selector bytes -> m_nEnemyAlly/General/Race/SubRace/Class/
            Specific/Gender/Alignment/AvClass          (byte reads, unobserved)
        objectType.m_nClassMask = *(DWORD*)(pData+cnt); cnt += 4;
        instancePlayerID = *(PLAYER_ID*)(pData+cnt); cnt += 4;
        instanceObjectID = *(LONG*)(pData+cnt); cnt += 4;
        if (Find(...) == TRUE) m_nInstance = instance; (temp write, unobserved)
        else if (!instancePlayerID && instanceObjectID == INVALID_INDEX(-1))
            m_nInstance = INVALID_INDEX;               (continue)
        else return FALSE;                             (miss set, mid-loop)
        objectType.SetSpecialCase(pData+cnt); cnt += 5;   (arg pins cnt after
            the 9+4+4+4 payload -- the real wire-layout test; `this` is the
            objectType stack temp on both sides -> STACK*, equal)
        Set(objectType) -> m_actorID / m_acteeID / m_acteeID2 by index
            (Set stubbed.  The recorded `this` is the member address: exe
            0xE/0x4A/0x86 -- stride 0x3C, the exe CAIObjectType is 60 bytes
            and packs 2-aligned right after the SHORT actionID -- vs ours
            0x10/0x50/0x90 -- stride 0x40, ours' CAIObjectType is 64 bytes
            4-aligned.  That is the known CAIObjectType 60-vs-64 layout
            divergence (issue #218 family, not this lane), so the stub
            masks the this arg; what stays compared is the call ORDER
            actor -> actee -> actee2 per block index.  No state rides on
            the address: Set is stubbed write-free on both sides.)
    m_specificID/2/3 = 3 x LONG;                       (exe this+0xC2/0xC6/0xCA
        vs ours 0xD0/0xD4/0xD8 -- field_mapped bridges)
    string1: SHORT len + bytes -> SetString1(CString(...))   (BY VALUE: VC6
        pushes the 4-byte temp object itself (junk first dword) while ours'
        MSVC constructs it in the arg slot (push ecx; mov ecx,esp; call
        ctor) -- the recorded arg dword differs by construction, folded
        with arg_masks [None, 0]; the ctor call itself records equal: `this`
        is a stack slot on both sides)
    string2: same -> SetString2
    m_dest.x / m_dest.y = 2 x LONG;                    (exe 0xD6/0xDA vs ours
        0xE4/0xE8 -- field_mapped)
    UTIL_ASSERT(cnt == dwSize);                        (dwSize-off set drives)
    return TRUE;

CMessageAddAction codec, twin of c501420; evidence 4F80B0.md.  Wire consumed here is produced by the MarshalMessage
family (c4fae00/c50b680 precedent): header-3 + remote id pair + actionID +
3 x (2 + nameLen + 9 + 4 + 4 + 4 + 5) + 12 + two length-prefixed strings +
dest pair; dwSize must equal the exact byte count (assert).

this is allocated 0x100 on BOTH sides: exe object ends ~0xE2, ours at 0xF0;
neither side touches [0xF0,0x100).  ours' security cookie (__security_check_cookie)
runs NATIVE in the emu (image .data intact -> cookie compares equal -> ret);
VC6 has no cookie, so no stub is registered for it.

CString/CAIObjectType dtor shapes legitimately differ (the exe inlines
CAIObjectType's dtor into its CString member dtor -- 0x7fcc1a at 0x5016fa;
ours calls ??1CAIObjectType@ then the CString dtor; the exe also dtors its
sName temp right after operator= where ours dtors it at iteration end) --
every dtor stub is inline_ok on both sides, which drops all of them from
the call-sequence compare without touching state.

ours outlines CBaldurChitin::GetObjectGame (`mov eax,[ecx+0x1c54]; ret`
at 0x48ef30) where
the exe inlines `mov edx,[0x8cf6dc]; mov edx,[edx+0x1c54]` -- ours-only
inline_ok stub defaulting to game_side (= rarray - game_rarray), so
ours' `lea ecx,[eax+0x370c]` lands on the same rarray the exe builds from
[chitin+0x1c54]+0x375a.  Find's recorded `this` compares equal both sides.

Returns BOOL (u32): TRUE 1 / FALSE 0.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).  The hand pins this case
# carried before (m_pObjectGame 0x17EC, m_cRemoteObjectArray 0x36D4) were
# right for the 2026-12-03 build but rotted when main landed the CChitin
# pack(2) (532e51c32) and MFC-order CList (ae989a6df) fixes: ours' real
# offsets moved (m_pObjectGame to 0x1C54 -- now IDENTICAL to the exe's --
# m_cRemoteObjectArray to 0x370C) and the stale seeds zeroed ours' game
# pointer, so the Find arg came out the bare immediate.  layout.our_offsets
# with the max-index-wins PDB pick (c552f532a) returns exactly the linked
# codegen's immediates and self-heals future layout work.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)
THIS_SIZE = 0x100                                # see docstring

CASE = {
    'name': 'CMessageAddAction::UnmarshalMessage',
    'short': 'CMessageAddAction::Unmarshal',
    'exe': 0x4F80B0,
    'ours': 'CMessageAddAction::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageAddAction',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_sourceId', 'm_action'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'getgame_ours': ('map',
                               '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'caictor_orig': 0x40AE80,
              'caictor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
              'caidtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
              'setspecial_orig': 0x40D430,
              'setspecial_ours': ('map',
                                  '?SetSpecialCase@CAIObjectType@@QAEXPBE@Z'),
              'set_orig': 0x40B6E0,
              'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
              'setstring1_orig': 0x41CD60,
              'setstring1_ours': ('map',
                                  '?SetString1@CAIAction@@QAEXVCString@@@Z'),
              'setstring2_orig': 0x41CD10,
              'setstring2_ours': ('map',
                                  '?SetString2@CAIAction@@QAEXVCString@@@Z'),
              'ctorstr_orig': 0x7FA7F5,
              'ctorstr_ours': ('map', '??0CString@@QAE@PBDH@Z'),
              'operatoreq_orig': 0x7FCD07,
              'operatoreq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def _wire(inp):
    """Build the exact byte stream UnmarshalMessage consumes."""
    w = bytearray(3)                       # SPEC_MSG_HEADER_LENGTH, never read
    w += struct.pack('<i', inp['player'])            # remotePlayerID
    w += struct.pack('<i', inp['target'])            # remoteObjectID
    w += struct.pack('<h', inp['actionId'])
    for blk in inp['blocks']:
        w += struct.pack('<h', len(blk['name'])) + blk['name']
        w += bytes(blk['sel'])                       # 9 selector bytes
        w += struct.pack('<I', blk['mask'])
        w += struct.pack('<i', blk['player'])
        w += struct.pack('<i', blk['obj'])
        w += bytes(blk['special'])                   # SetSpecialCase payload
    w += struct.pack('<iii', inp['spec1'], inp['spec2'], inp['spec3'])
    w += struct.pack('<h', len(inp['str1'])) + inp['str1']
    w += struct.pack('<h', len(inp['str2'])) + inp['str2']
    w += struct.pack('<ii', inp['destX'], inp['destY'])
    return bytes(w), len(w)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
    BLK_PTR[0] = BLK_LO
    wire, wire_len = _wire(inp)
    this = blk_alloc(THIS_SIZE)              # alloc the max BOTH sides so
    if inp.get('null'):                      # the bases align (see docstring)
        pdata = blk_alloc(4)                 # zeroed block: 'val' pushes NULL
        pdata_size = 4
    else:
        pdata = blk_alloc(max(0x100, wire_len))
        pdata_size = max(0x100, wire_len)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    rarray = game + 0x3800
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('pData', pdata, pdata_size,
                  'val' if inp.get('null') else 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    off = ctx['off'][side]
    m.set_arg('dwSize', 0, struct.pack('<I', inp.get('dwOverride', wire_len)))
    if not inp.get('null'):
        m.uc.mem_write(pdata, wire)
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEAD0000))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': inp['findRets'],
                'rets_writes': [[(2, [loc])] if ret == 1 else []
                                for ret, loc in zip(inp['findRets'],
                                                    inp['findLocals'])]})
    m.add_stub({'name': 'CString::CString(char const *, int)', 'kind': 'code',
                'addr': addrs['ctorstr_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['operatoreq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})   # dtor shapes differ (see docstring)
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['caictor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'ret': 'ecx'})
    m.add_stub({'name': 'CAIObjectType::SetSpecialCase', 'kind': 'code',
                'addr': addrs['setspecial_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'arg_masks': [0, None]})   # member address rides the 60-vs-64
                                           # CAIObjectType size (docstring)
    m.add_stub({'name': 'CAIAction::SetString1', 'kind': 'code',
                'addr': addrs['setstring1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'arg_masks': [None, 0]})   # by-value CString arg (docstring)
    m.add_stub({'name': 'CAIAction::SetString2', 'kind': 'code',
                'addr': addrs['setstring2_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'arg_masks': [None, 0]})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})   # line/file/expr RVAs differ
    if side == 'ours':
        # exe inlines the CAIObjectType dtor into its CString member dtor;
        # ours calls the outline (see docstring) -- inline_ok both shapes.
        m.add_stub({'name': 'CAIObjectType::~CAIObjectType', 'kind': 'code',
                    'addr': addrs['caidtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        # exe inlines the chitin->game getter chain; ours outlines it and
        # the rarray comes from the stub's ret (see docstring).
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game_side},
                    'inline_ok': True})
    return m


def _blk(name=b'', sel=(0, 0, 0, 0, 0, 0, 0, 0, 0), mask=0, player=0, obj=0,
         special=b'\0\0\0\0\0'):
    return dict(name=name, sel=sel, mask=mask, player=player, obj=obj,
                special=special)


SETS = {
    # full decode: all three blocks hit, distinct names/selectors/masks/ids,
    # non-empty strings, extreme dest -- exercises every recorded arg
    'set1-full-decode': dict(
        player=0xAAAA, target=0x3333, actionId=0x2C1,
        blocks=[_blk(b'NPC001', (1, 2, 3, 4, 5, 6, 7, 8, 9), 0x0000000F,
                     0x11, 0x22, b'\x01\x02\x03\x04\x05'),
                _blk(b'', (0xFF,) * 9, 0x80000000, -1, -2, b'\xAA' * 5),
                _blk(b'X', (0,) * 9, 0xFFFFFFFF, 0x7FFFFFFF, -0x80000000,
                     b'\x55\x66\x77\x88\x99')],
        spec1=0x0C0DE001, spec2=-2, spec3=0x7FFFFFFF,
        str1=b'REF1', str2=b's2',
        destX=-0x80000000, destY=0x7FFFFFFF,
        findRets=[1, 1, 1, 1], findLocals=[0x777, 0x888, 0x999, 0xAAA]),
    # target Find miss: return FALSE before any wire write, one Find call
    'set2-target-miss': dict(
        player=0xBEEF, target=-700, actionId=0x111,
        blocks=[_blk()] * 3,
        spec1=0, spec2=0, spec3=0, str1=b'', str2=b'', destX=0, destY=0,
        findRets=[0], findLocals=[0]),
    # instance miss mid-loop: block 0's ids are NOT (0,-1) -> return FALSE
    'set3-instance-miss': dict(
        player=0x55, target=0x66, actionId=0x22,
        blocks=[_blk(b'A', (1,) * 9, 1, 0x55, 0x66),
                _blk(), _blk()],
        spec1=0, spec2=0, spec3=0, str1=b'', str2=b'', destX=0, destY=0,
        findRets=[1, 0], findLocals=[0x777, 0]),
    # INVALID_INDEX arm: Find misses but ids are (0,-1) -> m_nInstance=-1
    # and the decode continues to completion
    'set4-instance-invalid': dict(
        player=0x1234, target=0x5678, actionId=0x333,
        blocks=[_blk(b'B2', (2,) * 9, 0x10, 0, -1),
                _blk(b'C3', (3,) * 9, 0x20, 0x99, 0xAA),
                _blk(b'D4', (4,) * 9, 0x30, -5, -6)],
        spec1=-1, spec2=-0x80000000, spec3=0x12345678,
        str1=b'INVA', str2=b'LID',
        destX=0x555, destY=-0x555,
        findRets=[1, 0, 1, 1], findLocals=[0x777, 0, 0x999, 0xAAA]),
    # all-zero boundary: empty names/strings, zero selectors, Find hits 0s
    'set5-all-zero': dict(
        player=0, target=0, actionId=0,
        blocks=[_blk()] * 3,
        spec1=0, spec2=0, spec3=0, str1=b'', str2=b'', destX=0, destY=0,
        findRets=[1, 1, 1, 1], findLocals=[0, 0, 0, 0]),
    # edge values: 8-char names, saturated selectors/mask/ids, 32/16-byte
    # strings, saturated dests -- long names push cnt arithmetic through
    # every width
    'set6-edge-values': dict(
        player=-1, target=0x7FFFFFFF, actionId=-3,
        blocks=[_blk(b'AX1X2X3X', (0xFF, 0, 0xFF, 0, 0xFF, 0, 0xFF, 0, 0xFF),
                     0xFFFFFFFF, -1, 0x7F001, b'\xFF\x00\x7F\x80\x01'),
                _blk(b'B2B2B2B2', (0x80,) * 9, 0x80000001, -2, -2,
                    b'\x00\xFF\x80\x7F\x40'),
                _blk(b'C3D4E5F6', (0x7F,) * 9, 0x7FFFFFFF, 0x7FFFFFFF, -1,
                    b'\x7F\x80\xFF\x00\x55')],
        spec1=-0x80000000, spec2=0x7FFFFFFF, spec3=-0x0F0F0F10,  # 0xF0F0F0F0
        str1=b'S' * 32, str2=b'T' * 16,
        destX=0x7FFFFFFF, destY=-0x80000000,
        findRets=[1, 1, 1, 1], findLocals=[0x1357, 0x2468, 0x1357, 0x9ABC]),
    # pData == NULL: both sides terminate at the first assert (noreturn
    # stub; the exe's real code would continue into a NULL-wire deref --
    # documented, not emulated)
    'set7-pdata-null': dict(
        player=0xAAAA, target=0x3333, actionId=0x2C1,
        blocks=[_blk()] * 3,
        spec1=0, spec2=0, spec3=0, str1=b'', str2=b'', destX=0, destY=0,
        findRets=[0], findLocals=[0], null=True),
    # dwSize off by one past the true wire length: full decode succeeds,
    # then the final cnt == dwSize assert fires on both sides
    'set8-dwsize-off': dict(
        player=0xAAAA, target=0x3333, actionId=0x2C1,
        blocks=[_blk(b'NPC001', (1, 2, 3, 4, 5, 6, 7, 8, 9), 0xF, 0x11, 0x22),
                _blk(), _blk()],
        spec1=1, spec2=2, spec3=3, str1=b'R1', str2=b'',
        destX=4, destY=5,
        findRets=[1, 1, 1, 1], findLocals=[0x777, 0x888, 0x999, 0xAAA],
        dwOverride=0x1000),
}
