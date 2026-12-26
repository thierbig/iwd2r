"""0x4F9590 CMessageAnimationChange::Run -- deny loop + search-map
reinsert + wholesale animation-type swap.

The exe Run (listing /tmp/119b/r5asm.txt): GetDeny do-while on
SHARED/DENIED (msg m_targetId [this+4], THREAD_ASYNCH flag byte); on
SUCCESS GetObjectType vcall [sprvt+4] compared against TYPE_SPRITE
0x31 (non-sprite jumps straight to ReleaseDeny), UnequipAll(1), area
cell [sprite+0x12] guard, GetListType vcall [edx+0x3C] compared
against LIST_FLIGHT byte 0x84C50E (=2), RemoveObject on
GetArea()->m_search (native callee 0x548020: grid cell + flag byte
writes compare), THEN the wholesale swap -- guard cmp [esi],0 at
0x4F9729 with esi=&m_animation.m_animation (lea [eax+0x50F0] at
0x4F971C), delete via push 1 + call [edx] slot-0 deleting dtor
0x4F972D/F, SetAnimationType factory 0x6A1800 at 0x4F9734 (static:
(W animId low word of ebp [this+0xC], BYTE* colors [sprite+0x5C8],
W dir [sprite+0x5380])), store mov [esi],eax at 0x4F9739 -- then the
same area/flight guards against the NEW animation pointer and
AddObject 0x547E60, EquipAll(1), JumpToPoint(x, y, 1) from a final
GetPos, ReleaseDeny(-1, &THREAD_ASYNCH, m_targetId) inside SUCCESS.

The fix under test (3760246e6): ours' port used to discard the
factory allocation (leak + stale m_animation) and read the sprite's
cached m_listType for the flight checks; it now deletes the old
animation and keeps the factory result, and checks
pSprite->m_animation.GetListType() (the animation's virtual) -- the
VLT vstub event below fires ONLY through the fixed data source.

Fixture: one shared 0x7500 sprite blob (flag/bump/anim/area/dir cells
land at identical absolute addresses both sides -- PDB confirms ours'
CGameSprite::m_animation 0x50EC with the CGameAnimationType* member
at +4 = 0x50F0 = exe cell, field_54A8/field_7430/m_pArea/m_nDirection
identical); one 0x60 animation vtable blob shared by the old and the
factory-returned new object (slot 0 DELV, +0x3C VLT, +0x5C PSV), so
the post-swap GetListType/GetPersonalSpace vcalls with the NEW
receiver prove the store happened; one area blob with m_search at
+0x76C both sides (receiver of the native Remove/Add); the message
blob is the `this` (vt dummy, m_targetId +4, m_sourceId +8, WORD
m_animationId +0xC -- identical layout both images).  GetDeny /
ReleaseDeny ride the c405f60 chitin->game seam (receiver == game +
0x372C both sides).  Remove/Add run NATIVE both sides (args not
compared; their cost-grid and flag-byte writes are).  UtilAssert is
NOT stubbed: m_animation is always planted non-NULL, so neither the
exe's four asserts nor ours' wrapper asserts fire.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageAnimationChange::Run',
    'short': 'CMessageAnimationChange::Run',
    'exe': 0x4F9590,
    'ours': 'CMessageAnimationChange::Run',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ue_orig': 0x71B460,
        'ue_ours': ('map', '?UnequipAll@CGameSprite@@QAEXH@Z'),
        'eq_orig': 0x71B5E0,
        'eq_ours': ('map', '?EquipAll@CGameSprite@@QAEXH@Z'),
        'jtp_orig': 0x745950,
        'jtp_ours': ('map', '?JumpToPoint@CGameSprite@@QAEFVCPoint@@H@Z'),
        'sat_orig': 0x6A1800,
        'sat_ours': ('map', '?SetAnimationType@CGameAnimationType@@SAPAV1@GPAEG@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'gx_orig': 0x84D6A0,
        'gx_ours': ('map', '?GRID_SQUARE_SIZEX@CPathSearch@@2EB'),
        'gy_orig': 0x84D6A1,
        'gy_ours': ('map', '?GRID_SQUARE_SIZEY@CPathSearch@@2EB'),
        'lf_orig': 0x84C50E,
        'lf_ours': ('map', '?LIST_FLIGHT@CGameObject@@2EB'),
        'ts_orig': 0x84C507,
        'ts_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'void',
    'sets': ['full-path', 'deny-miss', 'deny-retry', 'deny-denied',
             'non-sprite', 'area-null', 'flight', 'bump0', 'flag0',
             'ps0', 'animid-dir'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    PSV = STUB_PAGE + 0x100
    POSV = STUB_PAGE + 0x120
    AIV = STUB_PAGE + 0x140
    LOCKV = STUB_PAGE + 0x160
    UNLOCKV = STUB_PAGE + 0x180
    GTOT = STUB_PAGE + 0x1A0
    DELV = STUB_PAGE + 0x1C0
    VLT = STUB_PAGE + 0x1E0

    this = blk_alloc(0x10)
    area = blk_alloc(0x900)
    cpts = [blk_alloc(8)]
    aiobj = blk_alloc(8)
    critvt_o = blk_alloc(0x20)
    critvt_m = blk_alloc(0x20)
    animvt = blk_alloc(0x60)        # old animation object
    animvt2 = blk_alloc(0x60)       # SetAnimationType's fresh object
    avt = blk_alloc(0x60)           # shared animation vtable
    sprvt = blk_alloc(0x40)
    cost = blk_alloc(0x190)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Per-image layout seams (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).  c405f60 precedent.
    EXE_SPRITE_ANIM = 0x50F0        # &m_animation.m_animation cell
    EXE_SPRITE_BUMP = 0x54A8
    EXE_SPRITE_FLAG = 0x7430
    EXE_SPRITE_AREA = 0x12          # CGameObject m_pArea
    EXE_SPRITE_DIR = 0x5380         # CGameSprite m_nDirection
    EXE_AREA_SEARCH = 0x76C         # CGameArea m_search
    EXE_ARRAY_OFF = 0x372C          # CInfGame m_cObjectArray

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        spr = layout.our_offsets(pdb, 'CGameSprite')
        anim_off = spr['m_animation'][0]
        # ours' wrapper has a vfptr; the CGameAnimationType* member
        # sits at +4 (PDB CGameAnimation m_animation == 4).
        anim_cell = anim_off + 4
        bump_off = spr['field_54A8'][0]
        flag_off = spr['field_7430'][0]
        area_off = spr['m_pArea'][0]
        dir_off = spr['m_nDirection'][0]
        sbm = layout.our_offsets(pdb, 'CSearchBitmap')
        cost_off = sbm['m_pDynamicCost'][0]
        grid_off = sbm['m_GridSquareDimensions'][0]
        crit_off = sbm['m_critSect'][0]
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        anim_off = anim_cell = EXE_SPRITE_ANIM
        bump_off, flag_off = EXE_SPRITE_BUMP, EXE_SPRITE_FLAG
        area_off, dir_off = EXE_SPRITE_AREA, EXE_SPRITE_DIR
        cost_off, grid_off, crit_off = 0xBA, 0xE6, 0xC6
        game_in_chitin, game_pad = 0x1C54, 0

    # Sprite blob on the scratch heap (identical address both sides);
    # the flag/bump/anim cells land at identical absolute addresses
    # (confirmed: all offsets equal per side today).
    sprite = m.preseed_heap(0x7500, b'\x00' * 0x74FF, 0)
    pobj = sprite + (EXE_SPRITE_FLAG - flag_off)

    # Message blob = `this`: vt dummy, m_targetId +4, m_sourceId +8,
    # WORD m_animationId +0xC (identical layout both images).
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.uc.mem_write(this + 0x4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0x8, struct.pack('<I', 0))
    m.uc.mem_write(this + 0xC, struct.pack('<H', inp['animid'] & 0xFFFF))

    # World point (CPoint {x, y}); GetPos hands the blob address back.
    cpt = cpts[0]
    m.uc.mem_write(cpt, struct.pack('<ii', *inp['pt']))

    # CAIObjectType fixture: enemy-ally byte at +4.
    m.uc.mem_write(aiobj + 4, bytes([inp['enemy'] & 0xFF]))

    # Animation objects share one vtable blob: slot 0 deleting dtor,
    # +0x3C GetListType, +0x5C GetPersonalSpace.  The exe's vcall is
    # ecx=[cell] (object), edx=[ecx] (vfptr), call [edx+slot] -- so
    # the sprite cell holds the OBJECT address and the object's first
    # dword holds the table (both images; ours' wrappers forward to
    # the same slots after the UTIL_ASSERT on the planted pointer).
    m.uc.mem_write(animvt, struct.pack('<I', avt))
    m.uc.mem_write(animvt2, struct.pack('<I', avt))
    m.uc.mem_write(avt + 0x00, struct.pack('<I', DELV))
    m.uc.mem_write(avt + 0x3C, struct.pack('<I', VLT))
    m.uc.mem_write(avt + 0x5C, struct.pack('<I', PSV))

    # Sprite vtable: GetObjectType +0x4, GetAIType +0x10, GetPos
    # +0x1c (identical slot offsets both images).
    m.uc.mem_write(sprvt + 0x04, struct.pack('<I', GTOT))
    m.uc.mem_write(sprvt + 0x10, struct.pack('<I', AIV))
    m.uc.mem_write(sprvt + 0x1C, struct.pack('<I', POSV))
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))

    # Sprite fields, per image (all absolute-identical today).
    m.uc.mem_write(pobj + anim_cell, struct.pack('<I', animvt))
    m.uc.mem_write(pobj + bump_off, struct.pack('<I', inp['bumpable']))
    m.uc.mem_write(pobj + flag_off, bytes([inp['flag'] & 0xFF]))
    m.uc.mem_write(pobj + area_off,
                   struct.pack('<I', area if inp['area'] else 0))
    m.uc.mem_write(pobj + dir_off, struct.pack('<H', inp['dir'] & 0xFFFF))

    # CSearchBitmap fixture lives INSIDE the area blob at m_search
    # (+0x76C both sides): the native Remove/Add receiver, hence its
    # cost-grid + flag writes, must hit identical addresses.
    bm = area + EXE_AREA_SEARCH
    m.uc.mem_write(cost, bytes([inp['seed'] & 0xFF]) * 0x190)
    m.uc.mem_write(bm + cost_off, struct.pack('<I', cost))
    m.uc.mem_write(bm + grid_off, struct.pack('<II', 16, 12))
    if side == 'orig':
        m.uc.mem_write(bm + crit_off, struct.pack('<I', critvt_o))
        m.uc.mem_write(critvt_o + 0x0C, struct.pack('<I', LOCKV))
        m.uc.mem_write(critvt_o + 0x14, struct.pack('<I', UNLOCKV))
    else:
        m.uc.mem_write(bm + crit_off, struct.pack('<I', critvt_m))
        m.uc.mem_write(critvt_m + 0x04, struct.pack('<I', LOCKV))
        m.uc.mem_write(critvt_m + 0x08, struct.pack('<I', UNLOCKV))

    # Globals (c405e00/c405f60 seam); ours' constants map-resolved.
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
        gx, gy = 0x84D6A0, 0x84D6A1
        lf, ts = 0x84C50E, 0x84C507
    else:
        suc, shr, den, ta = (addrs['suc_ours'], addrs['shr_ours'],
                             addrs['den_ours'], addrs['ta_ours'])
        gx, gy = addrs['gx_ours'], addrs['gy_ours']
        lf, ts = addrs['lf_ours'], addrs['ts_ours']
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin, struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))        # SUCCESS
    m.uc.mem_write(shr, bytes([4]))        # retry state 1
    m.uc.mem_write(den, bytes([5]))        # retry state 2
    m.uc.mem_write(ta, bytes([4]))         # THREAD_ASYNCH flag
    m.uc.mem_write(gx, bytes([16]))        # grid cx
    m.uc.mem_write(gy, bytes([12]))        # grid cy
    m.uc.mem_write(lf, bytes([2]))         # LIST_FLIGHT
    m.uc.mem_write(ts, bytes([0x31]))      # TYPE_SPRITE

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'miss':
        gd['default'] = {'ret': 2}
    else:
        gd['default'] = {'writes': [(2, [pobj])], 'ret': 0}
        if inp['deny'] == 'retry':
            gd['rets'] = [4, 4]
        elif inp['deny'] == 'denied':
            gd['rets'] = [4, 5]
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': GTOT, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp['otype']}})

    gp = {'name': 'CGameObject::GetPos', 'kind': 'code',
          'addr': POSV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
          'arg_masks': [0], 'default': {'ret': cpt}}
    m.add_stub(gp)

    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': AIV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': aiobj}})

    # The animation's own virtuals, via the shared fixture vtable.
    # Ours reaches them natively (CGameAnimation::GetListType /
    # GetPersonalSpace wrappers run for real and vcall the same
    # slots), so one address serves both sides.
    m.add_stub({'name': 'CGameAnimationType::GetListType', 'kind': 'code',
                'addr': VLT, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp['vlt']}})
    m.add_stub({'name': 'CGameAnimationType::GetPersonalSpace',
                'kind': 'code', 'addr': PSV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp['ps'] & 0xFF}})
    # Slot-0 scalar deleting dtor: receiver COMPARED (the old
    # animation object -- proves ours deletes the same object the exe
    # deletes, and never the factory's fresh one).
    m.add_stub({'name': 'CGameAnimationType::scalar deleting dtor',
                'kind': 'code', 'addr': DELV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                'addr': LOCKV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                'addr': UNLOCKV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 1}})

    m.add_stub({'name': 'CGameSprite::UnequipAll', 'kind': 'code',
                'addr': addrs['ue_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::EquipAll', 'kind': 'code',
                'addr': addrs['eq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::JumpToPoint', 'kind': 'code',
                'addr': addrs['jtp_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    # Static factory, declared thiscall so the phantom ecx arg exists
    # and is masked; animId/dir masked to their 16-bit halves (the exe
    # pushes ebp/edi whole), colors masked (exe reads the +0x5C8 cell,
    # ours derives it through GetBaseStats()->m_colors).  Ret is the
    # fresh animation object, stored into the same 0x50F0 cell both
    # sides -- the write sequence proves the swap.
    m.add_stub({'name': 'CGameAnimationType::SetAnimationType',
                'kind': 'code', 'addr': addrs['sat_' + side],
                'conv': 'thiscall', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0xFFFF, 0, 0xFFFF],
                'default': {'ret': animvt2}})

    return m


W = dict(tid=0x1234, animid=0x1A, pt=(100, 80), ps=1, bumpable=1, flag=1,
         seed=0x14, enemy=1, dir=6, otype=0x31, vlt=0, area=1, deny='hit')

SETS = {
    # Deny hit on first try: the whole path -- Unequip, Remove,
    # delete+SetAnimationType+store, Add, Equip, JumpToPoint, Release.
    'full-path': dict(W),
    # GetDeny returns the miss status (2): single call, no release,
    # no sprite work.
    'deny-miss': dict(W, deny='miss'),
    # SHARED twice then SUCCESS: two loop rounds (retry writes pobj),
    # then the full path.
    'deny-retry': dict(W, deny='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'deny-denied': dict(W, deny='denied'),
    # GetObjectType != TYPE_SPRITE: straight to ReleaseDeny, no
    # Unequip/Remove/swap/Add/Equip/Jump.
    'non-sprite': dict(W, otype=0x30),
    # Area NULL: Unequip, the swap, Equip, Jump and the release still
    # run; Remove/Add skipped.
    'area-null': dict(W, area=0),
    # New (and old) animation list type == LIST_FLIGHT: Remove/Add
    # skipped, the swap still happens.
    'flight': dict(W, vlt=2),
    # Native-callee arms: bumpable 0 (Remove early-out per c405e00),
    # flag 0 (callee guard skips cells/Lock/Unlock/flag writes), and
    # personal space 0 (single-cell rect).
    'bump0': dict(W, bumpable=0),
    'flag0': dict(W, flag=0),
    'ps0': dict(W, ps=0),
    # Different animId/dir through the masked 16-bit halves.
    'animid-dir': dict(W, animid=0x8E, dir=3),
}
