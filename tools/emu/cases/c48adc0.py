"""0x48ADC0 CGameDoor::Marshal(CAreaFileDoorObject** ppDoorObject).

    if (ppDoorObject == NULL) UtilAssert(0x770, ...);   (noreturn)
    record = operator new(200);                          (cdecl, ONE address
        0x7FC95B for the record AND all four arrays)
    if (record == NULL) UtilAssert(0x776, ...);
    *ppDoorObject = record;
    memset(record, 0, 200);                              (exe: two inline
        50-dword zero loops; ours: ctor memset + explicit memset through the
        vcruntime IAT -- stubbed 'fill')
    four point arrays, in order closedSearch / openSearch /
    closedPolygon / openPolygon:
        cnt = *(WORD*)(this + m_nXxx);
        if (cnt != 0) {
            arr = operator new(cnt * 4);   (new[] on ours -- same bump ABI)
            if (arr == NULL) UtilAssert(0x77B/0x787/0x793/0x79F, ...);
            zero loop: (x, y) WORD pairs over cnt entries;
            copy loop: x = *(WORD*)(*(int*)(this + m_pXxx) + i*8);
                       y = *(WORD*)(*(int*)(this + m_pXxx) + i*8 + 4);
        }
    GetResRef(&record->doorID,      &this->m_resID);      (NATIVE both sides:
        exe 0x78AEB0, ours 0x6EEBE0 -- the latter is a 2-dword copy, no
        calls; the 8-byte resref lands in the record and is compared)
    record->closedBoundingRect = m_rClosedBounding (L, T, R-1, B-1 as WORDs);
    record->openBoundingRect   = m_rOpenBounding   (L, T, R-1, B-1);
    record->cursorType  = m_cursorType;
    record->dwFlags     = m_dwFlags;
    record->walkTo[0]   = m_ptDest1 (x, y as WORDs);
    record->walkTo[1]   = m_ptDest2;
    record->m_script[0] = m_scriptRes first dword;        (inlined pair)
    record->m_script[1] = m_scriptRes second dword;
    _strncpy(record->scriptName, this->m_scriptName, 0x20);
        (exe: native VC6 _strncpy; ours: vcruntime IAT strncpy -- stubbed
        'copy'; the seeded 0x20-byte name is NUL-padded so copy == strncpy)
    record->hitPoints    = m_hitPoints;      (WORD)
    record->armourClass  = m_armourClass;    (WORD)
    GetResRef(&record->openSound,  &this->m_openSound);
    GetResRef(&record->closeSound, &this->m_closeSound);
    record->trapDetectionDifficulty  = m_trapDetectionDifficulty;   (WORD)
    record->trapDisarmingDifficulty  = m_trapDisarmingDifficulty;
    record->trapActivated            = m_trapActivated;
    record->trapDetected             = m_trapDetected;
    record->trapOrigin.x             = m_posXTrapOrigin;
    record->trapOrigin.y             = m_posYTrapOrigin;
    GetResRef(&record->keyType, &this->m_keyType);
    record->detectionDifficulty = m_detectionDifficulty;   (DWORD)
    record->lockDifficulty      = m_lockDifficulty;
    record->strNotPickable      = m_strNotPickable;

Evidence 48ADC0.md.  Caller 0x471630 CGameArea::Marshal (call 0x471A22).

EQUAL(state) on purpose:
  - record zero-init: the exe inlines two 50-dword loops; ours calls memset
    through the vcruntime IAT, stubbed 'fill' (one bulk store) -- final
    bytes identical, write sequence differs.
  - scriptName: the exe's native _strncpy walks bytes; ours' IAT strncpy is
    stubbed 'copy' (one bulk store over the full 0x20) -- same final bytes.
  - MarshalPtr: ours stores uint32 marshal handles in the 32-bit record
    fields (compat/marshal_ptr.h; evidence exemption -- only the heap
    pointers in record fields became handles, CGameArea::Marshal resolves
    them on load).  Stubbed identity (ret = arg0, inline_ok) so ours stores
    the same raw block pointers the exe stores.
Array source stride differs per side and is seeded accordingly: the exe
reads 8-byte entries (x dword at i*8, y dword at i*8+4) as WORD pairs; ours
reads CAreaPoint[] (WORD x, WORD y -- 4-byte stride).  Fixture values are
identical per index, so the marshalled wire matches.

this_size 0x800: the exe object ends at 0x664; ours' compiled layout drifts
+0x3C on the tail fields (ends ~0x6A0).  Each side only reads its own
fields, so the shared base covers both; the drifted strncpy source arg is
masked from the recorded call args.

Returns 'void' -- `virtual void Marshal(CAreaFileDoorObject**)`:
EAX is not part of the contract.
"""

import struct

THIS_SIZE = 0x800       # see docstring
NAME_SIZE = 0x20        # scriptName width, exe strncpy n
REC_SIZE = 200          # CAreaFileDoorObject, exe operator new + ours sizeof

CASE = {
    'name': 'CGameDoor::Marshal',
    'short': 'CGameDoor::Marshal',
    'exe': 0x48ADC0,
    'ours': 'CGameDoor::Marshal',
    'convention': 'thiscall',
    'this_class': 'CGameDoor',
    'this_size': THIS_SIZE,
    'members': ('m_resID', 'm_rOpenBounding', 'm_rClosedBounding',
                'm_cursorType', 'm_dwFlags',
                'm_pOpenPolygon', 'm_nOpenPolygon',
                'm_pClosedPolygon', 'm_nClosedPolygon',
                'm_pOpenSearch', 'm_nOpenSearch',
                'm_pClosedSearch', 'm_nClosedSearch',
                'm_ptDest1', 'm_ptDest2', 'm_scriptRes', 'm_scriptName',
                'm_hitPoints', 'm_armourClass', 'm_openSound',
                'm_closeSound', 'm_trapDetectionDifficulty',
                'm_trapDisarmingDifficulty', 'm_trapActivated',
                'm_trapDetected', 'm_posXTrapOrigin', 'm_posYTrapOrigin',
                'm_keyType', 'm_detectionDifficulty', 'm_lockDifficulty',
                'm_strNotPickable'),
    'field_mapped': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        # ONE exe address serves record + all four arrays; ours splits
        # operator new / new[] -- both stubs share the NAME so the
        # name-keyed call tokens still match in order.
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'newarr_ours': ('map', '??_U@YAPAXI@Z'),
        'marshalptr_ours': ('map', '?MarshalPtr@iwd2r@@YAIPBX@Z'),
        'memset_ours': ('map', '_memset'),
        'strncpyiat_ours': ('import', 'strncpy'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    pp = blk_alloc(4)
    arrblk = blk_alloc(0x400)      # shared point-array fixture
    null_pp = inp.get('nullPP', False)
    pp_arg = blk_alloc(4) if null_pp else pp   # zeroed -> 'val' pushes NULL
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('ppDoorObject', pp_arg, 4,
                  'val' if null_pp else 'ref')])
    off = ctx['off'][side]

    def words(base, vals):
        for i, v in enumerate(vals):
            m.set_this(base + i * 2, struct.pack('<H', v & 0xFFFF))

    def dwords(base, vals):
        for i, v in enumerate(vals):
            m.set_this(base + i * 4, struct.pack('<i', v))

    cs, os_, cp, op = inp['counts']
    resrefs = {'m_resID': inp['resID'], 'm_openSound': inp['openSound'],
               'm_closeSound': inp['closeSound'], 'm_keyType': inp['keyType']}
    for name, rr in resrefs.items():
        m.set_this(off[name], rr.ljust(8, b'\0'))
    m.set_this(off['m_scriptRes'], inp['scriptRes'].ljust(8, b'\0'))
    m.set_this(off['m_scriptName'],
               inp['scriptName'].ljust(NAME_SIZE, b'\0'))
    m.set_this(off['m_cursorType'], struct.pack('<i', inp['cursor']))
    m.set_this(off['m_dwFlags'], struct.pack('<I', inp['flags']))
    dwords(off['m_rOpenBounding'], inp['openRect'])
    dwords(off['m_rClosedBounding'], inp['closedRect'])
    for pname, cname, cnt in (('m_pOpenPolygon', 'm_nOpenPolygon', op),
                              ('m_pClosedPolygon', 'm_nClosedPolygon', cp),
                              ('m_pOpenSearch', 'm_nOpenSearch', os_),
                              ('m_pClosedSearch', 'm_nClosedSearch', cs)):
        m.set_this(off[pname], struct.pack('<I', arrblk if cnt else 0))
        m.set_this(off[cname], struct.pack('<H', cnt))
    dwords(off['m_ptDest1'], inp['walk1'])
    dwords(off['m_ptDest2'], inp['walk2'])
    words(off['m_hitPoints'], [inp['hitPoints'] & 0xFFFF])
    words(off['m_armourClass'], [inp['armourClass'] & 0xFFFF])
    words(off['m_trapDetectionDifficulty'], [inp['traps'][0]])
    words(off['m_trapDisarmingDifficulty'], [inp['traps'][1]])
    words(off['m_trapActivated'], [inp['traps'][2]])
    words(off['m_trapDetected'], [inp['traps'][3]])
    words(off['m_posXTrapOrigin'], [inp['traps'][4]])
    words(off['m_posYTrapOrigin'], [inp['traps'][5]])
    m.set_this(off['m_detectionDifficulty'],
               struct.pack('<i', inp['detection']))
    m.set_this(off['m_lockDifficulty'], struct.pack('<i', inp['lock']))
    m.set_this(off['m_strNotPickable'],
               struct.pack('<i', inp['strNotPickable']))

    # exe reads 8-byte entries (x @ i*8, y @ i*8+4); ours CAreaPoint = 4.
    stride = 8 if side == 'orig' else 4
    for i in range(max(cs, os_, cp, op)):
        x = (0x1000 + i * 3) & 0xFFFF
        y = (0x2000 + i * 5) & 0xFFFF
        m.uc.mem_write(arrblk + i * stride,
                       struct.pack('<HH', x, y))
    m.uc.mem_write(pp, struct.pack('<I', 0xEEEEEEEE))

    new_ret0 = inp.get('nullRecord', False)
    new_common = {'name': 'operator new', 'kind': 'code', 'conv': 'cdecl',
                  'nargs': 1, 'pop': 0,
                  'default': {'ret': 0} if new_ret0
                  else {'action': 'bump_new'}}
    m.add_stub(dict(new_common, addr=addrs['new_orig']))
    m.add_stub(dict(new_common, addr=addrs['new_ours']))
    m.add_stub(dict(new_common, addr=addrs['newarr_ours']))
    # ours converts record-array pointers to marshal handles; identity here
    # keeps the stored dwords equal to the exe's raw pointers (see docstring).
    m.add_stub({'name': 'iwd2r::MarshalPtr', 'kind': 'code',
                'addr': addrs['marshalptr_ours'], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'ret': 'arg0', 'inline_ok': True})
    if side == 'ours':
        # exe inlines the 200-byte zero (two 50-dword loops); ours calls
        # memset through the vcruntime IAT (call -> jmp [slot] thunk).
        m.add_stub({'name': 'memset', 'kind': 'code',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
        # exe runs its native VC6 _strncpy; ours imports strncpy -- the
        # seeded name is NUL-padded to 0x20 so copy == strncpy.  The source
        # pointer sits at ours' drifted m_scriptName offset: mask it.
        m.add_stub({'name': 'strncpy', 'kind': 'iat',
                    'addr': addrs['strncpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'arg_masks': [None, 0, None], 'inline_ok': True})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})   # line/file/expr RVAs drift
    return m


SETS = {
    # full pass: all four arrays, every tail field, resrefs, traps
    'set1-full': dict(
        counts=(3, 2, 1, 4), scriptName=b'DOOR0001', flags=0x80100204,
        cursor=8, hitPoints=40, armourClass=-12,
        openRect=(0, 0, 320, 200), closedRect=(10, 10, 300, 190),
        walk1=(100, 200), walk2=(300, 400),
        resID=b'AR0010', openSound=b'SDW_DRM1', closeSound=b'SDW_DRM2',
        keyType=b'KEY_0001', traps=(30, 25, 1, 0, 100, 120),
        detection=50, lock=40, strNotPickable=500,
        scriptRes=b'SCRIPTY1'),
    # every count zero: no array allocations, zeroed pointer fields
    'set2-zero-counts': dict(
        counts=(0, 0, 0, 0), scriptName=b'D', flags=0,
        cursor=0, hitPoints=0, armourClass=0,
        openRect=(0, 0, 0, 0), closedRect=(0, 0, 0, 0),
        walk1=(0, 0), walk2=(0, 0),
        resID=b'', openSound=b'', closeSound=b'', keyType=b'',
        traps=(0, 0, 0, 0, 0, 0), detection=0, lock=0, strNotPickable=0,
        scriptRes=b''),
    # only closedSearch allocated (the FIRST array arm)
    'set3-only-closed-search': dict(
        counts=(1, 0, 0, 0), scriptName=b'X', flags=1,
        cursor=1, hitPoints=1, armourClass=1,
        openRect=(1, 1, 1, 1), closedRect=(1, 1, 1, 1),
        walk1=(1, 1), walk2=(1, 1),
        resID=b'A', openSound=b'B', closeSound=b'C', keyType=b'D',
        traps=(1, 1, 1, 1, 1, 1), detection=1, lock=1, strNotPickable=1,
        scriptRes=b'E'),
    # mixed: gaps in the allocation order (closedSearch, no openSearch,
    # closedPolygon, openPolygon) -- bump addresses must stay in step
    'set4-mixed-counts': dict(
        counts=(2, 0, 1, 3), scriptName=b'MIXED01', flags=0xF0F0F0F0,
        cursor=-1, hitPoints=-1, armourClass=-2,
        openRect=(-1, -1, -1, -1), closedRect=(-2, -3, -4, -5),
        walk1=(-100, -200), walk2=(0x7FFF, -0x8000),
        resID=b'AR30', openSound=b'AMBIEN1', closeSound=b'DOORCL01',
        keyType=b'', traps=(0xFFFF, 0, 0xFFFF, 0, 0xFFFF, 0),
        detection=-1, lock=-2, strNotPickable=-1,
        scriptRes=b'DR'),
    # empty name + empty resrefs: strncpy still pads 0x20 zero bytes,
    # GetResRef copies 8 zero bytes
    'set5-empty-name-resrefs': dict(
        counts=(0, 1, 0, 0), scriptName=b'', flags=0x40000000,
        cursor=0x7F, hitPoints=32767, armourClass=-32768,
        openRect=(0x10000, -0x10000, 0x10000, -0x10000),
        closedRect=(0x12345678, -0x12345678, 0x7FFFFFFF, -0x80000000),
        walk1=(-1, -1), walk2=(-1, -1),
        resID=b'', openSound=b'', closeSound=b'', keyType=b'',
        traps=(2, 3, 4, 5, 6, 7), detection=0x1234, lock=0x5678,
        strNotPickable=0x9ABCDEF0 - 0x100000000,
        scriptRes=b''),
    # edge values: R=B=0 -> stored WORD 0xFFFF after the -1; full-width
    # name (no early NUL -> strncpy copies all 0x20); max counts
    'set6-edge-values': dict(
        counts=(16, 16, 16, 16), scriptName=b'A' * 0x1F, flags=0xFFFFFFFF,
        cursor=-1, hitPoints=-32768, armourClass=32767,
        openRect=(0, 0, 0, 0), closedRect=(0xFFFF, 0xFFFF, 0, 0),
        walk1=(0x12345678, -1), walk2=(0x89ABCDEF - 0x100000000,
                                       0x7F7F7F7F),
        resID=b'\xff' * 8, openSound=b'\x00' * 8,
        closeSound=b'\x80' * 8, keyType=b'KEYTYPE8',
        traps=(0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF),
        detection=-1, lock=-1, strNotPickable=-1,
        scriptRes=b'\x7f' * 8),
    # ppDoorObject == NULL -> assert 0x770 BEFORE anything else
    'set7-pp-null': dict(
        counts=(1, 1, 1, 1), scriptName=b'N', flags=0,
        cursor=0, hitPoints=0, armourClass=0,
        openRect=(0, 0, 0, 0), closedRect=(0, 0, 0, 0),
        walk1=(0, 0), walk2=(0, 0),
        resID=b'A', openSound=b'B', closeSound=b'C', keyType=b'D',
        traps=(0, 0, 0, 0, 0, 0), detection=0, lock=0, strNotPickable=0,
        scriptRes=b'E', nullPP=True),
    # operator new returns NULL -> assert 0x776 fires BEFORE *pp is
    # written; *pp keeps its 0xEEEEEEEE sentinel on both sides
    'set8-null-record': dict(
        counts=(1, 1, 1, 1), scriptName=b'N', flags=0,
        cursor=0, hitPoints=0, armourClass=0,
        openRect=(0, 0, 0, 0), closedRect=(0, 0, 0, 0),
        walk1=(0, 0), walk2=(0, 0),
        resID=b'A', openSound=b'B', closeSound=b'C', keyType=b'D',
        traps=(0, 0, 0, 0, 0, 0), detection=0, lock=0, strNotPickable=0,
        scriptRes=b'E', nullRecord=True),
    # 0xFF entries per array: 0x3FC-byte allocations, bump allocator at
    # its largest here; walk extremes saturate the WORD stores
    'set9-max-counts': dict(
        counts=(0xFF, 0xFF, 0xFF, 0xFF), scriptName=b'BIGDOOR1',
        flags=0x00080000, cursor=0x1F, hitPoints=250, armourClass=20,
        openRect=(-32768, -32768, 32768, 32768),
        closedRect=(-40000, 40000, -32768, 32768),
        walk1=(-1, 0), walk2=(0, -1),
        resID=b'AR6200', openSound=b'SDW_SWRD1', closeSound=b'SDW_SWRD2',
        keyType=b'KEYLOCK5', traps=(99, 100, 1, 1, -32768, 32767),
        detection=100, lock=90, strNotPickable=12345,
        scriptRes=b'BS1'),
}
