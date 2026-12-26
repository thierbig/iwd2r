"""0x584EF0 IcewindMisc::IsEnemyNearby(CGameSprite*) -> BOOLEAN [static].

Nearest-enemy probe (end 0x584F9D; SEH frame; `push esi` then arg1 =
[esp+0x50], bare `ret`):
  1. `mov ecx,[esi+0x12]` m_pArea; `test ecx,ecx; je 0x584F8D` (0x584F0D)
     -> FALSE with NO further calls.
  2. `call [edx+0x10]` (0x584F21) GetAIType on pSprite -> CAIObjectType&;
     `mov ecx,eax; call 0x40D730` (0x584F26) CAIObjectType::GetEnemyOf
     (sret thiscall: reads this->m_nEnemyAlly [esi+4], mirrors
     <=0x1E->0xC8 / >0xC8->0x1E, Set-copies into the sret temp).
  3. `mov edi,[esi+0x5C]` m_id; `mov ebx,[esi+0x12]` m_pArea; vcalls
     GetCanSeeInvisible [eax+0xB4] (0x584F43), GetTerrainTable
     [edx+0xA0] (0x584F50), GetVisualRange [eax+0x98] (0x584F5B).
  4. `call 0x46B160` (0x584F6A) CGameArea::GetNearest, 9 stack args
     right-to-left: m_id, &enemyOf temp, visualRange, terrainTable,
     FALSE, canSeeInvisible, FALSE, FALSE, FALSE (this = m_pArea).
  5. `cmp eax,[0x851878]` (0x584F6F) CGameObjectArray::INVALID_INDEX
     (= 0xFFFFFFFF in the exe) + `setne bl` (0x584F75); temp CString
     destructed via 0x7FCC1A (0x584F84); return bl.

Fixture: fake CGameSprite blob (0x5100) with synthetic vtable -- slots
+0x10/+0x98/+0xA0/+0xB4 = GetAIType/GetVisualRange/GetTerrainTable/
GetCanSeeInvisible hooks (per-set scalar rets), every other slot a
named noreturn tripwire; m_pArea and m_id seeded per side (exe literals
0x12/0x5C vs layout.our_offsets CGameObject); a minimal area block so
the GetNearest stub's recorded this is a live BLK pointer.  GetEnemyOf
and GetNearest are stubbed both sides ('code' at the real body / map
symbol) -- GetEnemyOf so the exe's Set/CString-share internals never
need the never-initialized 0x8C7748 ANYONE static, GetNearest to pin
the 9-arg order; the temp dtor (exe 0x7FCC1A helper / ours
CAIObjectType dtor) stubbed no-op since the stubbed GetEnemyOf leaves
the sret temp unwritten and the real dtor would free stack garbage.
INVALID_INDEX is watched via the image lane (exe 0x851878 vs ours
'sym' static member) so the compare pins both binaries' constant;
the GetNearest stub returns the set's value so a miss (-1) and a hit
diverge through the setne tail.  INVALID_INDEX has no image lane
watch: the const static has no S_LDATA32 storage record in ours' PDB
(and ours may fold it to an immediate); the s3 miss set pins it
instead -- the stub returns -1 and only an ours-side -1 constant
makes eax==constant hold, so any other ours constant flips s3 DIFF.
Return contract: BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsEnemyNearby',
    'short': 'IsEnemyNearby',
    'exe': 0x584EF0,
    'ours': ('map', '?IsEnemyNearby@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5100,        # fake CGameSprite blob
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {
        'gn_orig': 0x46B160,    # CGameArea::GetNearest (thiscall, 9 args)
        'gn_ours': ('map', '?GetNearest@CGameArea@@QAEHHABVCAIObjectType@@FPBEHHHEH@Z'),
        'geo_orig': 0x40D730,   # CAIObjectType::GetEnemyOf (sret thiscall)
        'geo_ours': ('map', '?GetEnemyOf@CAIObjectType@@QBE?AV1@XZ'),
        'dt_orig': 0x7FCC1A,    # temp CString destruct helper
        'dt_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
    },
}

# exe literals: m_pArea 0x12 (0x584F0D/0x584F30), m_id 0x5C (0x584F2D).
_EXE_OFFS = {'area': 0x12, 'id': 0x5C}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    spr = blk_alloc(0x5100)     # fake CGameSprite (arg1 + state anchor)
    vt = blk_alloc(0x100)       # its synthetic vtable (slots to +0xB4)
    ai = blk_alloc(0x10)        # GetAIType result block (m_typeAI stand-in)
    area = blk_alloc(0x10)      # minimal CGameArea stand-in (stubbed this)
    cells = blk_alloc(4)        # the 1 scalar arg cell
    AIV = STUB_PAGE + 0x400
    VRV, TTV, CSIV = STUB_PAGE + 0x440, STUB_PAGE + 0x480, STUB_PAGE + 0x4C0
    TRIPV = STUB_PAGE + 0x800

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        obj = layout.our_offsets(pdb, 'CGameObject')
        area_off = obj['m_pArea'][0]
        id_off = obj['m_id'][0]
        ai_off = obj['m_typeAI'][0]
    else:
        area_off = _EXE_OFFS['area']
        id_off = _EXE_OFFS['id']
        ai_off = 0x20           # m_typeAI (exe CGameObject layout)

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x5100,
                [('pSprite', cells, 4, 'val')])
    m.uc.mem_write(cells, pack('<I', spr))

    # seed the per-set fields at this side's offsets.
    m.uc.mem_write(spr + area_off,
                   pack('<I', area if inp['area'] else 0))
    m.uc.mem_write(spr + id_off, pack('<I', inp['sprId']))

    # synthetic vtable: 4 hooked slots, rest tripwires.
    m.uc.mem_write(spr, pack('<I', vt))
    for k in range(0x100 // 4):
        m.uc.mem_write(vt + 4 * k, pack('<I', TRIPV))
    m.uc.mem_write(vt + 0x10, pack('<I', AIV))
    m.uc.mem_write(vt + 0x98, pack('<I', VRV))
    m.uc.mem_write(vt + 0xA0, pack('<I', TTV))
    m.uc.mem_write(vt + 0xB4, pack('<I', CSIV))

    # inline_ok on every intermediate: ours (modern MSVC) evaluates the
    # GetNearest argument expression right-to-left (0x46E403 csi -> 0x46E41E
    # tt -> 0x46E42A vr -> 0x46E437 GetAIType -> 0x46E440 GetEnemyOf) while
    # the exe runs GetAIType/GetEnemyOf FIRST -- unspecified C++ argument
    # evaluation order, not a semantic difference.  Dropping these records
    # from calls_eq leaves the CGameArea::GetNearest record (this + all 9
    # stack args + ret) to pin the values regardless of evaluation order.
    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': AIV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'inline_ok': True, 'default': {'ret': spr + ai_off}})
    m.add_stub({'name': 'CGameObject::GetVisualRange', 'kind': 'code',
                'addr': VRV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'inline_ok': True, 'default': {'ret': inp['vr']}})
    m.add_stub({'name': 'CGameObject::GetTerrainTable', 'kind': 'code',
                'addr': TTV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'inline_ok': True, 'default': {'ret': inp['tt']}})
    m.add_stub({'name': 'CGameObject::GetCanSeeInvisible', 'kind': 'code',
                'addr': CSIV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'inline_ok': True, 'default': {'ret': inp['csi']}})
    m.add_stub({'name': 'CGameObject::vtable-unhooked-slot', 'kind': 'code',
                'addr': TRIPV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    # ret 'arg0' = the sret slot: ours' compiled body takes GetEnemyOf's
    # RETURN VALUE as the temp address (0x46E445 mov esi,eax -> 0x46E46D
    # push esi) and would otherwise push 0, while the exe pushes its own
    # lea'd &temp.  Both sides' values normalize to 'STACK*' with arg0.
    m.add_stub({'name': 'CAIObjectType::GetEnemyOf', 'kind': 'code',
                'addr': addrs['geo_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'ret': 'arg0', 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameArea::GetNearest', 'kind': 'code',
                'addr': addrs['gn_' + side], 'conv': 'thiscall',
                'nargs': 9, 'pop': 36, 'default': {'ret': inp['near']}})
    m.add_stub({'name': 'CAIObjectType::temp-dtor', 'kind': 'code',
                'addr': addrs['dt_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    return m


_BASE = dict(area=1, sprId=0x1234, vr=0x2A, tt=0x51, csi=0,
             near=0x0000ABCD)

SETS = {k: dict(_BASE, **v) for k, v in {
    # visible enemy found -> 0xABCD != INVALID_INDEX -> TRUE.
    's1-base':        dict(),
    # m_pArea NULL -> early FALSE, zero calls after the guard.
    's2-area-null':   dict(area=0),
    # GetNearest returns INVALID_INDEX (0xFFFFFFFF) -> setne -> FALSE.
    's3-nearest-miss': dict(near=0xFFFFFFFF),
    # canSeeInvisible flows as GetNearest arg 6.
    's4-csi':         dict(csi=1),
    # different visualRange / terrainTable scalars in args 3/4.
    's5-vr-tt':       dict(vr=0x7F, tt=0x33),
    # m_id 0 flows as GetNearest arg 1.
    's6-id-zero':     dict(sprId=0),
}.items()}
