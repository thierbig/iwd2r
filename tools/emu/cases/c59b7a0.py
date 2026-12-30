"""0x59B7A0 CGameRemoteObjectArray::UnmarshalControlChanges (differential emu).

Multiplayer SPEC 0xC7 control-change unmarshal: parses a wire blob
(`pData`, `dwSize`) of per-area control records plus per-change remap
entries, walks the fixed 7-slot area array, remaps each change's
player/object ids through the live game object, and forwards them to
ChangeControl.  Ours (src/CGameRemoteObjectArray.cpp) matches the exe
loop for loop; the pins below exercise match/miss on both the resref
compare and the GetShare result, the multi-area/multi-change scan with
its no-break outer loop, and the zero-area early-out.

Compared calls (same label both sides): LoadArea (1 per match),
CResRef::operator== (7 per walked change, 6 when a slot is NULL --
set7 plants a NULL m_pArea[i] exe-side and scripts ours' GetArea ret
to 0 at the same index so both sides take their pArea != NULL skip
arm), FindObjectId + GetShare + ReleaseShare (per share hit),
ChangeControl (per change), the CString
copy ctor (per match) and CString::operator= (per parsed area record),
and UtilAssert as a noreturn guard (dwSize is exact, so it must never
fire).

Codegen-shape asymmetries, stubbed inline_ok so they execute but are
dropped from comparison:
- exe (VC6) calls CString::CString(char const*, int) per parsed record
  and constructs the local CString array through the eh vector
  constructor/destructor iterator; ours (MSVC2022) constructs the same
  array through ??_L/??_M and reaches operator=(char const*) directly.
  Counts differ per compiler; the semantic pins (operator= count per
  record, copy ctor count per match) are carried by the compared stubs.
- CString dtor counts differ (slot temps); content is never read
  (operator== is stubbed), so the dtors are dropped.
- CBaldurChitin::GetObjectGame ordering/hoisting differs (exe calls it
  per match right before LoadArea; ours also needs it before the
  GetArea walk); both return the same `game` block, which is what
  LoadArea's compared `this` sees.
- ours calls GetArea + GetObjectArray (exe inlines the m_pArea[] walk
  and the m_pObjectArray fetch); exe's inline name copy (rep movsd) is
  ours' imported memcpy (action 'copy'; stack writes are dropped).

Fixture shape (per side, deterministic blk order): `this` 0x80, pData
0x60, chitin 0x1C58, game 0x3900 (rarray carved at game+0x3800),
pArea 0x430, pObject 0x70.  exe's walk base comes from the
CChitin::m_pObjectGame field plant: chitin+0x1C54 = rarray-0x372C, so
the exe's inline `add reg, 0x372C` lands on the same rarray token ours'
GetObjectArray stub returns, and its m_pArea[] plants
(game+0x38B6+i*4) are the addresses its fixed walk reads.  ours reads
no CInfGame fields directly (GetArea/GetObjectArray stubbed), so its
chitin field plant is unread.  The dead-slot pre-fill before LoadArea's
by-value CString arg differs (exe pre-fills from ECX=oldPlayerID, ours
from ECX=g_pBaldurChitin) -- reconciled by planting the matching wire
pids as the chitin block address (sets with a match use the 'chitin'
sentinel) so both pre-fills write the same value; the store itself is a
dropped stack write either way.  pArea offsets are per side: exe's
m_resRef at 0x1F0 / m_nFirstObject at 0x426 are frozen exe constants,
ours come from layout.our_offsets (no pinned ours offsets).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::UnmarshalControlChanges',
    'short': 'RemObjArray::Unmarshal',
    'exe': 0x59B7A0,
    'ours': 'CGameRemoteObjectArray::UnmarshalControlChanges',
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 0x80,
    'members': (),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'objgame_orig': 0x40CB10,
        'objgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'loadarea_orig': 0x5A24D0,
        'loadarea_ours': ('map', '?LoadArea@CInfGame@@QAEPAVCGameArea@@VCString@@EEE@Z'),
        'getarea_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@F@Z'),
        'objarr_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'resrefeq_orig': 0x78ABA0,
        'resrefeq_ours': ('map', '??8CResRef@@QBEHABVCString@@@Z'),
        'findoid_orig': 0x59ABD0,
        'findoid_ours': ('map', '?FindObjectId@CGameObjectArray@@QAEHF@Z'),
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'relshare_orig': 0x599E70,
        'relshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chgctrl_orig': 0x59B350,
        'chgctrl_ours': ('map', '?ChangeControl@CGameRemoteObjectArray@@QAEHIHIHE@Z'),
        'ccopy_orig': 0x7FC98F,
        'ccopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cassign_orig': 0x7FCD07,
        'cassign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'cdtor_orig': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
        # exe-only / ours-only codegen-shape helpers
        'ctorptrlen_orig': 0x7FA7F5,   # CString::CString(char const*, int)
        'arrayctor_orig': 0x7E79D2,    # VC6 eh vector constructor iterator
        'arraydtor_orig': 0x7E78DE,    # VC6 eh vector destructor iterator
        'arrctor_ours': ('map', '??_L@YGXPAXIIP6EX0@Z1@Z'),
        'arrdtor_ours': ('map', '??_M@YGXPAXIIP6EX0@Z@Z'),
        'memcpyiat_ours': ('import', 'memcpy'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

# exe-side frozen layout (ours' resolved live from the build PDB)
CHITIN_GAME_ORIG = 0x1C54      # CChitin::m_pObjectGame
AREA_RESREF_ORIG = 0x1F0       # CGameArea::m_resRef
AREA_FIRSTOBJ_ORIG = 0x426     # CGameArea::m_nFirstObject
OBJ_PID_ORIG = 0x62            # CGameObject::m_remotePlayerID
OBJ_OID_ORIG = 0x66            # CGameObject::m_remoteObjectID
RARRAY_ORIG = 0x372C           # CInfGame::m_pObjectArray
MPARRAY_ORIG = 0x37E2          # CInfGame::m_pArea[7]

RARRAY_CARVE = 0x3800          # rarray = game + carve (fits: < game size)
FIRST_OBJECT = 100             # planted CGameArea::m_nFirstObject
REMAP_PID = 0x77               # planted CGameObject::m_remotePlayerID
REMAP_OID = 0x88               # planted CGameObject::m_remoteObjectID


def make_wire(inp, chitin):
    """Serialize the SPEC 0xC7 payload; dwSize is its exact length."""
    wire = bytearray(b'\xC7\xC6\xC5')               # spec header (poison)
    wire += struct.pack('<H', len(inp['areas']))    # areaCount
    for name, pid, obj_start in inp['areas']:
        wire += struct.pack('<B', len(name)) + name
        pid = chitin if pid == 'chitin' else pid    # dead-slot pre-fill match
        wire += struct.pack('<I', pid)
        wire += struct.pack('<H', obj_start)
    wire += struct.pack('<H', len(inp['changes']))  # changeCount
    for old_pid, old_oid, new_pid, new_oid, blc in inp['changes']:
        old_pid = chitin if old_pid == 'chitin' else old_pid
        wire += struct.pack('<IiIiB', old_pid, old_oid, new_pid, new_oid, blc)
    return bytes(wire)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    exe_side = side == 'orig'

    if exe_side:
        chitin_game = CHITIN_GAME_ORIG
        area_resref = AREA_RESREF_ORIG
        area_firstobj = AREA_FIRSTOBJ_ORIG
        obj_pid = OBJ_PID_ORIG
        obj_oid = OBJ_OID_ORIG
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        area_resref = layout.our_offsets(pdb, 'CGameArea')['m_resRef'][0]
        area_firstobj = layout.our_offsets(pdb, 'CGameArea')['m_nFirstObject'][0]
        obj_pid = layout.our_offsets(pdb, 'CGameObject')['m_remotePlayerID'][0]
        obj_oid = layout.our_offsets(pdb, 'CGameObject')['m_remoteObjectID'][0]

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x80)
    pdata = blk_alloc(0x60)
    dwsize_blk = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    parea = blk_alloc(0x430)
    pobj = blk_alloc(0x70)
    rarray = game + RARRAY_CARVE

    wire = make_wire(inp, chitin)
    dwsize = len(wire)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x80,
                [('pData', pdata, 0x60, 'ref'),
                 ('dwSize', dwsize_blk, 4, 'val')])
    m.uc.mem_write(pdata, wire)
    m.set_arg('dwSize', 0, struct.pack('<I', dwsize))

    # g_pBaldurChitin global (exe's body derefs it for the walk base;
    # ours' body only passes it into the stubbed GetObjectGame)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    if exe_side:
        game_side = rarray - RARRAY_ORIG
        # exe's inline walk base: [chitin + 0x1C54] -- and a defensive
        # plant at game+0x1C54 covers either base register read
        m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
        m.uc.mem_write(game + CHITIN_GAME_ORIG, struct.pack('<I', game_side))
        # exe's fixed 7-slot m_pArea[] walk: game_side + 0x37E2 + i*4.
        # 'nullArea' plants a NULL slot so the exe's pArea != NULL guard
        # (test esi,esi 0x59b9be / je 0x59ba6e 0x59b9c0, before the
        # operator== call 0x78aba0 at 0x59b9d5) takes its skip arm; ours
        # takes the same arm through the scripted GetArea ret below.
        for i in range(7):
            slot = 0 if i == inp.get('nullArea') else parea
            m.uc.mem_write(game_side + MPARRAY_ORIG + 4 * i,
                           struct.pack('<I', slot))
        m.uc.mem_write(parea + area_resref, b'AR1000\0\0')
        m.uc.mem_write(parea + area_firstobj, struct.pack('<I', FIRST_OBJECT))
    else:
        # unread (GetObjectGame stubbed) -- plant defensively anyway
        m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
        m.uc.mem_write(parea + area_resref, b'AR1000\0\0')
        m.uc.mem_write(parea + area_firstobj, struct.pack('<I', FIRST_OBJECT))

    # remap source: the shared game object both sides GetShare returns
    m.uc.mem_write(pobj + obj_pid, struct.pack('<I', REMAP_PID))
    m.uc.mem_write(pobj + obj_oid, struct.pack('<I', REMAP_OID))

    # ---- compared pairs (same label both sides) ----
    m.add_stub({
        'name': 'CInfGame::LoadArea',
        'kind': 'code', 'addr': addrs['loadarea_' + side],
        'conv': 'thiscall', 'nargs': 4, 'pop': 16,
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CResRef::operator==',
        'kind': 'code', 'addr': addrs['resrefeq_' + side],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'default': {'ret': inp['resrefMatch']},
    })
    m.add_stub({
        'name': 'CGameObjectArray::FindObjectId',
        'kind': 'code', 'addr': addrs['findoid_' + side],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        # arg_masks are AND-bitmasks (machine._rec_args applies a &= mask):
        # the SHORT param's upper 16 bits are ABI-unspecified, so compare
        # the value at 16 bits and leave `this` at full width.
        'arg_masks': (None, 0xFFFF),
        'default': {'ret': inp['findRet']},
    })
    # GetShare: never return 4/5 -- the caller's do-while would retry the
    # stub forever.  0 = success (remap path), anything else = miss.
    m.add_stub({
        'name': 'CGameObjectArray::GetShare',
        'kind': 'code', 'addr': addrs['getshare_' + side],
        'conv': 'thiscall', 'nargs': 4, 'pop': 16,
        'arg_masks': (None, None, 0xFF, None, None),   # BYTE bShare (dirty-ECX push)
        'default': {'ret': inp['shareRet'], 'writes': [(2, [pobj])]},
    })
    m.add_stub({
        'name': 'CGameObjectArray::ReleaseShare',
        'kind': 'code', 'addr': addrs['relshare_' + side],
        'conv': 'thiscall', 'nargs': 3, 'pop': 12,
        'arg_masks': (None, None, 0xFF, None),   # BYTE bShare (dirty-ECX push)
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CGameRemoteObjectArray::ChangeControl',
        'kind': 'code', 'addr': addrs['chgctrl_' + side],
        'conv': 'thiscall', 'nargs': 5, 'pop': 20,
        'arg_masks': (None, None, None, None, None, 0xFF),   # BYTE bLocalControl
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CString::CString(const CString&)',
        'kind': 'code', 'addr': addrs['ccopy_' + side],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CString::operator=',
        'kind': 'code', 'addr': addrs['cassign_' + side],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CUtil::UtilAssert',
        'kind': 'code', 'addr': addrs['assert_' + side],
        'conv': 'cdecl', 'nargs': 4, 'pop': 0,
        'noreturn': True,               # must never fire (dwSize is exact)
    })

    # ---- codegen-shape helpers (inline_ok) ----
    m.add_stub({
        'name': 'CBaldurChitin::GetObjectGame',
        'kind': 'code', 'addr': addrs['objgame_' + side],
        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        'default': {'ret': game},
        'inline_ok': True,              # call ordering/hoisting differs
    })
    m.add_stub({
        'name': 'CString::CString(char const*, int)',
        'kind': 'code', 'addr': addrs['ctorptrlen_orig'],
        'conv': 'thiscall', 'nargs': 2, 'pop': 8,
        'default': {'ret': 0}, 'inline_ok': True,
    })
    m.add_stub({
        'name': 'CString::~CString',
        'kind': 'code', 'addr': addrs['cdtor_' + side],
        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        'default': {'ret': 0}, 'inline_ok': True,
    })
    if exe_side:
        m.add_stub({
            'name': 'eh vector ctor iterator',
            'kind': 'code', 'addr': addrs['arrayctor_orig'],
            'conv': 'cdecl', 'nargs': 5, 'pop': 20,
            'default': {'ret': 0}, 'inline_ok': True,
        })
        m.add_stub({
            'name': 'eh vector dtor iterator',
            'kind': 'code', 'addr': addrs['arraydtor_orig'],
            'conv': 'cdecl', 'nargs': 4, 'pop': 16,
            'default': {'ret': 0}, 'inline_ok': True,
        })
    else:
        m.add_stub({
            'name': 'eh vector ctor iterator (??_L)',
            'kind': 'code', 'addr': addrs['arrctor_ours'],
            'conv': 'cdecl', 'nargs': 5, 'pop': 20,
            'default': {'ret': 0}, 'inline_ok': True,
        })
        m.add_stub({
            'name': 'eh vector dtor iterator (??_M)',
            'kind': 'code', 'addr': addrs['arrdtor_ours'],
            'conv': 'cdecl', 'nargs': 4, 'pop': 16,
            'default': {'ret': 0}, 'inline_ok': True,
        })
        getarea = {
            'name': 'CInfGame::GetArea',
            'kind': 'code', 'addr': addrs['getarea_ours'],
            'conv': 'thiscall', 'nargs': 1, 'pop': 4,
            'default': {'ret': parea},
            'inline_ok': True,          # exe inlines the m_pArea[] walk
        }
        if 'nullArea' in inp:
            # one NULL slot: the walk calls GetArea(otherArea) in order
            # 0..6 once per matched walk, so script the NULL at that
            # index (matches the exe-side plant above; one change + one
            # matched area = exactly 7 calls, no exhaustion).
            rets = [parea] * 7
            rets[inp['nullArea']] = 0
            getarea['rets'] = rets
        m.add_stub(getarea)
        m.add_stub({
            'name': 'CInfGame::GetObjectArray',
            'kind': 'code', 'addr': addrs['objarr_ours'],
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'default': {'ret': rarray},
            'inline_ok': True,          # exe inlines the +0x372C fetch
        })
        m.add_stub({
            'name': 'memcpy',
            'kind': 'iat', 'addr': addrs['memcpyiat_ours'],
            'conv': 'cdecl', 'nargs': 3, 'pop': 0,
            'action': 'copy',           # exe's rep movsd is inline
            'inline_ok': True,
        })

    return m


SETS = {
    # oldPlayerID never matches any areasPlayerID: parse-only, ChangeControl
    # forwards the raw wire ids, no walk calls.
    'set1-no-areamatch': {
        'areas': [(b'AR1000', 0x51, 5)],
        'changes': [(0x50, 7, 0x60, 8, 1)],
        'resrefMatch': 1,
        'shareRet': 0,
        'findRet': 0x1234,
    },
    # full hit path: LoadArea once, 7x (op==/Find/GetShare/ReleaseShare),
    # objectID evolves 102..231 identically, remap 0x77/0x88 -> ChangeControl.
    'set2-sharehit': {
        'areas': [(b'AR1000', 'chitin', 5)],
        'changes': [('chitin', 7, 0x60, 8, 1)],
        'resrefMatch': 1,
        'shareRet': 0,
        'findRet': 0x1234,
    },
    # resref compare misses on all 7 slots: LoadArea still fires, no
    # Find/GetShare, ChangeControl forwards the raw wire ids.
    'set3-resref-miss': {
        'areas': [(b'AR1000', 'chitin', 5)],
        'changes': [('chitin', 7, 0x60, 8, 0)],
        'resrefMatch': 0,
        'shareRet': 0,
        'findRet': 0x1234,
    },
    # GetShare returns non-zero (not 4/5, so no do-while retry): walk runs,
    # no ReleaseShare, no remap, ChangeControl forwards raw ids.
    'set4-share-miss': {
        'areas': [(b'AR1000', 'chitin', 5)],
        'changes': [('chitin', 7, 0x60, 8, 1)],
        'resrefMatch': 1,
        'shareRet': 1,
        'findRet': 0x1234,
    },
    # two area records (only the first matches) and two changes: the
    # no-break outer scan yields one full walk + one ChangeControl each.
    'set5-multi': {
        'areas': [(b'AR1000', 'chitin', 5), (b'AR2000', 0x52, 6)],
        'changes': [('chitin', 7, 0x60, 8, 1), ('chitin', 9, 0x61, 9, 0)],
        'resrefMatch': 1,
        'shareRet': 0,
        'findRet': 0x1234,
    },
    # areaCount 0: the outer scan is skipped entirely (exe tests the count
    # word before entering); ChangeControl still forwards the single change.
    'set6-zero-areas': {
        'areas': [],
        'changes': [(0x50, 7, 0x60, 8, 1)],
        'resrefMatch': 1,
        'shareRet': 0,
        'findRet': 0x1234,
    },
    # one NULL m_pArea slot (exe plant + ours' GetArea ret script): the
    # pArea != NULL guard skips operator== for that slot, so the compared
    # op== count drops to 6 while the walk still covers all 7 indices.
    'set7-null-area-slot': {
        'areas': [(b'AR1000', 'chitin', 5)],
        'changes': [('chitin', 7, 0x60, 8, 1)],
        'resrefMatch': 0,
        'shareRet': 0,
        'findRet': 0x1234,
        'nullArea': 3,
    },
}
