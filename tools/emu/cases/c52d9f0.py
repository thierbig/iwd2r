"""0x52D9F0 CProjectileExploding::Fire(pArea, source, target, targetPos,
nHeight, nType) -- the exploding projectile's launch (evidence
docs/evidence/52D9F0.md).

Exe 0x52D9F0 (thiscall, ret 0x1c): stores m_nHeight/m_nType/m_sourceId/
m_pArea/m_targetPos; GetShare(source, THREAD, &pSource, -1) retried while
the result equals the SHARED/DENIED globals (0x851870/0x851871) and
bails on non-SUCCESS (0x85186C) -- the bail jumps to 0x52DD54, the
epilogue's `pop esi`, so it SKIPS the final ReleaseShare (verified
0x52DA4A-0x52DA50 + tail disasm). GetSourcePosition(m_sourceId, &pt,
TRUE) (0x52A640), GOA::Add(&m_id, this, INFINITE) (0x59A0F0); on Add
failure: virtual dtor (slot 0, push 1) then ReleaseShare (0x599E70) and
return. DetermineHeight inline: !m_bHasHeight (0x16a) -> 0; sprite
type via vtable slot 4 vs ds:0x84C507 (TYPE_SPRITE 49) -> else 32;
[sprite+0x50F0] animation OBJECT, [*it] vtable slot 0xC4 GetCastHeight
(WORD) -- two derefs (0x52DB19-0x52DB21).
AddToArea (0x4C7BE0) with the list flag ds:0x84C50C. PlaySound inline:
CSound::Stop 0x7AA910 on m_sound (+0xEE); CResRef compare 0x78AB40 of
m_fireSoundRef (+0x152) vs the "" global 0x8C5CF8; SetResRef 0x4EBF40
(+0xF2 CRes part), SetLoopingFlag 0x7AA690 (m_loopFireSound +0x15a),
SetChannel 0x7AA4B0 (channel 15, m_pArea +0xEA), Play 0x7A9DB0 (m_pos
+6/+A). Then nDist = ftol(Hypotenuse 0x7E8034 + 0.5) (0x7E812C);
nDist==0 -> virtual OnArrival (slot 0x70, 0x52DC94); else
m_deltaX/m_deltaY from speed*nDist and CGameSprite::GetDirection
0x706DD0 (the x*3/y*4 scaling gated by parity byte 0x85EB66, planted 10
on both sides -- the exe .rdata WORD at 0x85EB66 is 10, equal to ours'
CParticle::RESOLUTION_INC, src/CParticle.cpp:18; GetDirection is cdecl,
the exe caller cleans 8 via `add esp,0x8` at 0x52DD23, so the stub pops
0). Final ReleaseShare(m_sourceId, THREAD_ASYNCH, INFINITE).

Ours (src/CProjectileBAM.cpp CProjectileExploding::Fire) is the same
body; ours inlines PlaySound's whole helper (no ?PlaySound@CProjectile
symbol exists), so ours' sound branch runs the inline CResRef compares
and reaches g_pChitin->cDimm.GetResObject, stubbed here to return NULL
(single side; the exe's helper is stubbed wholesale at 0x4EBF40, so the
sound subobject stays untouched on that side -- not a hidden semantic
difference, just the stub boundary; the sound subobject is excluded
from members). The sprite/animation walk needs per-side vtable slots:
exe slots are the literal dispatch offsets above; ours slots are located
by value-matching the built ??_7CGameSprite@@6B@ /
??_7CGameAnimation@@6B@ bytes (one E9 ILT hop deref) -- no pinned
ours-side slot numbers. `this` vtable slots 0 (dtor) and 0x70
(OnArrival) are identical on both sides (ours' build dispatches
call *(%eax) and call *0x70(%eax) -- see the case's own build). Stub
set H retries GetShare with rets [SHARED, DENIED, SUCCESS] to flip the
control-flow-driving stub ret; set F bails with share_rc 1 (non-SHARED/
DENIED, non-SUCCESS): loop exits pass 1 and takes the 0x52DD54 bail,
skipping ReleaseShare. Geometry sets use exact integer
distances (3-4-5 axis, 300/300 diagonal) so the x87-vs-SSE hypotenuse
paths agree.
returns 'void'.
"""

import struct
from pathlib import Path

EXE_OFF = {'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54,
           'goa_in_game': 0x372C}
OURS_OFF = {}

CASE = {
    'name': 'CProjectileExploding::Fire',
    'short': 'ProjectileExploding::fire',
    'exe': 0x52D9F0,
    'ours': ('map', '?Fire@CProjectileExploding@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileExploding',
    'this_size': 0x3E0,
    'members': ('m_id', 'm_sourceId', 'm_pArea', 'm_pos', 'm_targetPos',
                'm_posExactX', 'm_posExactY', 'm_speed', 'm_deltaX',
                'm_deltaY', 'm_nDirection', 'm_bHasHeight',
                'm_fireSoundRef', 'm_loopFireSound'),
    'field_mapped': True,
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'gsp_orig': 0x52A640,
        'gsp_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'gdir_orig': 0x706DD0,
        'gdir_ours': ('map', '?GetDirection@CGameSprite@@SAFABVCPoint@@0@Z'),
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'setres_orig': 0x4EBF40,
        'gro_orig': 0x4EBF40,  # unused alias; ours needs the CDimm stub
        'gro_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'setloop_orig': 0x7AA690,
        'setloop_ours': ('map', '?SetLoopingFlag@CSound@@QAEHH@Z'),
        'setchan_orig': 0x7AA4B0,
        'setchan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'ganim_ours': ('map', '?GetAnimation@CGameSprite@@QAEPAVCGameAnimation@@XZ'),
        'new_orig': 0x7FC95B, 'del_orig': 0x7FC984,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'dels_ours': ('map', '??3@YAXPAX@Z'),
        'memcpy_ours': ('import', 'memcpy'),
        'memmove_ours': ('import', 'memmove'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vtspr_ours': ('map', '??_7CGameSprite@@6B@'),
        'objtype_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        # ours: CGameAnimation does NOT derive from CGameAnimationType --
        # its vtable is ~0xA0 bytes and GetCastHeight is a direct
        # thiscall (?GetCastHeight@CGameAnimation@@QAEFXZ), while the exe
        # dispatches call [eax+0xC4] through the anim vtable.
        'casthan_ours': ('map', '?GetCastHeight@CGameAnimation@@QAEFXZ'),
    },
    'returns': 'void',
}


def _match_slots(pe, vtbl_sym, targets):
    """{stub_page_addr: byte slot} for ours' built vtable vtbl_sym:
    read the image bytes and value-match each slot's target through one
    E9 ILT-thunk hop."""
    fo = pe.foff(vtbl_sym - pe.image_base)
    def deref(v):
        if v in targets:
            return v
        try:
            fo2 = pe.foff(v - pe.image_base)
        except ValueError:
            return None
        if pe.data[fo2] == 0xE9:
            rel = struct.unpack_from('<i', pe.data, fo2 + 1)[0]
            return v + 5 + rel
        return None
    slots = {}
    for i in range(0x100 // 4):
        v = struct.unpack_from('<I', pe.data, fo + 4 * i)[0]
        t = deref(v)
        if t in targets and targets[t] not in slots:
            slots[targets[t]] = 4 * i
    missing = set(targets.values()) - set(slots)
    if missing:
        raise ValueError(f'vtable slots not found by value-match: '
                         f'{sorted(hex(s) for s in missing)}')
    return slots


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    p = struct.pack
    this = blk_alloc(size)
    vtbl = blk_alloc(0x100)
    area = blk_alloc(0x40)
    # pSource out of GetShare IS the target sprite (0x5100: exe reads the
    # animation ptr at sprite+0x50F0)
    psource = blk_alloc(0x5100)
    sprite = psource
    spr_vtbl = blk_alloc(0x100)
    an_vtbl = blk_alloc(0x100)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', blk_alloc(4), 4, 'val'),
                 ('source', blk_alloc(4), 4, 'val'),
                 ('target', blk_alloc(4), 4, 'val'),
                 ('tx', blk_alloc(4), 4, 'val'),
                 ('ty', blk_alloc(4), 4, 'val'),
                 ('nHeight', blk_alloc(4), 4, 'val'),
                 ('nType', blk_alloc(4), 4, 'val')])
    m.set_arg('pArea', 0, p('<I', area))
    m.set_arg('source', 0, p('<i', inp['source']))
    m.set_arg('target', 0, p('<i', inp['target']))
    m.set_arg('tx', 0, p('<i', inp['tx']))
    m.set_arg('ty', 0, p('<i', inp['ty']))
    m.set_arg('nHeight', 0, p('<i', inp['nHeight']))
    m.set_arg('nType', 0, p('<i', inp['nType']))

    o = ctx['off'][side]
    m.set_this(o['m_pArea'], p('<I', 0xDEAD0002))
    m.set_this(o['m_sourceId'], p('<i', inp['source']))
    m.set_this(o['m_bHasHeight'], p('<B', inp['hasheight']))
    m.set_this(o['m_fireSoundRef'],
               inp['resref'].encode()[:8].ljust(8, b'\0'))
    m.set_this(o['m_loopFireSound'], p('<B', inp['loop']))
    m.set_this(o['m_speed'], p('<i', inp['speed']))
    m.uc.mem_write(this, p('<I', vtbl))
    m.uc.mem_write(sprite, p('<I', spr_vtbl))

    # `this` vtable: slots 0 (dtor, delete-this arm) and 0x70 (OnArrival)
    # dispatch identically on both sides (exe call *(%edx)/call *0x70(%eax);
    # ours' build call *(%eax)/call *0x70(%eax)).
    this_slots = {STUB_PAGE + 0x100: 0, STUB_PAGE + 0x200: 0x70}
    for st, sl in this_slots.items():
        m.uc.mem_write(vtbl + sl, p('<I', st))
    for off in range(0, 0x100, 4):
        if off not in set(this_slots.values()):
            m.uc.mem_write(vtbl + off, p('<I', 0xDEADBEEF))

    # sprite/animation vtables: ours sprite slot by value-match (slot
    # unknown a priori), exe slots from the dispatch offsets in
    # 0x52DAE3-0x52DB47; the anim slot exists only on the exe side (ours
    # calls GetCastHeight directly -- see the extra comment).
    if side == 'ours':
        spr_slots = _match_slots(pe, addrs['vtspr_ours'],
                                 {addrs['objtype_ours']: STUB_PAGE + 0x300})
        an_slots = {}
    else:
        spr_slots = {STUB_PAGE + 0x300: 4}
        an_slots = {STUB_PAGE + 0x400: 0xC4}
    for st, sl in spr_slots.items():
        m.uc.mem_write(spr_vtbl + sl, p('<I', st))
    for off in range(0, 0x100, 4):
        if off not in set(spr_slots.values()):
            m.uc.mem_write(spr_vtbl + off, p('<I', 0xDEADBEEF))
    for st, sl in an_slots.items():
        m.uc.mem_write(an_vtbl + sl, p('<I', st))
    for off in range(0, 0x100, 4):
        if off not in set(an_slots.values()):
            m.uc.mem_write(an_vtbl + off, p('<I', 0xDEADBEEF))

    if side == 'orig':
        m.uc.mem_write(EXE_OFF['gchitin'], p('<I', chitin))
        m.uc.mem_write(chitin + EXE_OFF['game_in_chitin'], p('<I', game))
        # share-result enum globals, TYPE_SPRITE, list flag, x4/3 parity,
        # and the "" CResRef compared against m_fireSoundRef
        for a, v in ((0x85186C, 0), (0x851870, 4), (0x851871, 5),
                     (0x851873, 0), (0x84C507, 49), (0x84C50C, 0),
                     (0x85EB66, 10)):
            m.uc.mem_write(a, p('<I', v))
        m.uc.mem_write(0x8C5CF8, bytes(8))
        # the exe's dispatch derefs twice (0x52DB19-0x52DB21):
        # ecx = [sprite+0x50F0] = the embedded animation OBJECT,
        # edx = [ecx] = its vtable, call [edx+0xC4] = GetCastHeight
        an_obj = blk_alloc(4)
        m.uc.mem_write(an_obj, p('<I', an_vtbl))
        m.uc.mem_write(sprite + 0x50F0, p('<I', an_obj))
    else:
        import layout
        m.uc.mem_write(addrs['gchitin_ours'], p('<I', chitin))
        cdimm = layout.nested_offset(Path(pe.path).with_suffix('.pdb'),
                                     'CBaldurChitin', ('cDimm',))
        m.uc.mem_write(chitin + cdimm, p('<I', chitin + cdimm))
    goa = game + EXE_OFF['goa_in_game']

    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                'default': {'writes': [(2, [psource])],
                            'ret': inp['share_rc'],
                            'rets': inp.get('share_rets')}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::GetSourcePosition', 'kind': 'code',
                'addr': addrs['gsp_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'arg_masks': [None, 0, 0xFF],
                'default': {'writes': [(1, [inp['sx'], inp['sy']])],
                            'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, 0],
                'default': {'writes': [(0, [(inp['gid'], 2)])],
                            'ret': inp['add_rc']}})
    m.add_stub({'name': 'dtor', 'kind': 'code', 'addr': STUB_PAGE + 0x100,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'OnArrival', 'kind': 'code', 'addr': STUB_PAGE + 0x200,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + 0x300, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['spritetype']}})
    m.add_stub({'name': 'GetCastHeight', 'kind': 'code',
                # orig: the anim vtable plant points at STUB_PAGE+0x400 --
                # the stub MUST be hooked there (addrs['casthan_ours'] is
                # ours' mapped address and would leave the slot unhooked)
                'addr': addrs['casthan_ours'] if side == 'ours'
                else STUB_PAGE + 0x400,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                # receiver identity is a stub-boundary artifact (exe: the
                # [sprite+0x50F0] anim object; ours: the embedded animation
                # at sprite+manim) -- compare only the returned height
                'arg_masks': [0],
                'default': {'ret': inp['casth']}})
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::GetDirection', 'kind': 'code',
                'addr': addrs['gdir_' + side], 'conv': 'cdecl',
                # cdecl: the exe caller cleans 8 (`add esp,0x8` 0x52DD23);
                # a stub pop of 8 double-cleans and desyncs ESP -> the
                # epilogue `ret 0x1c` returns into the heap
                'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                'default': {'ret': inp['dir']}})
    m.add_stub({'name': 'CSound::Stop', 'kind': 'code',
                'addr': addrs['stop_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetLoopingFlag', 'kind': 'code',
                'addr': addrs['setloop_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['setchan_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    if side == 'orig':
        # the exe's inlined PlaySound calls the CRes helper wholesale
        # (ours performs the +0xF2 CRes-part update inline -- one-sided)
        m.add_stub({'name': 'CRes::SetResRef', 'kind': 'code',
                    'addr': addrs['setres_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    else:
        # ours inlines CResHelper::SetResRef; its GetResObject is the
        # only external touch -- NULL so the helper keeps pRes NULL
        m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                    'addr': addrs['gro_ours'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None],
                    'inline_ok': True, 'default': {'ret': 0}})
        import layout
        manim = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                   'CGameSprite')['m_animation'][0]
        m.add_stub({'name': 'CGameSprite::GetAnimation', 'kind': 'code',
                    'addr': addrs['ganim_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': sprite + manim}})
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dels_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memmove', 'kind': 'iat',
                    'addr': addrs['memmove_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
    return m


def _s(**kw):
    base = dict(source=0x1234, target=0x5678, tx=400, ty=100,
                nHeight=30, nType=1, sx=100, sy=100, speed=6, dir=7,
                gid=0x2A, hasheight=0, spritetype=3, casth=5, loop=0,
                resref='', share_rc=0, add_rc=0, share_rets=None)
    base.update(kw)
    return base


SETS = {
    # source (100,100) -> (400,100): dx=300 dy=0, dist 300 exact;
    # empty fire sound -> the whole PlaySound block skipped
    'A-axis-345': _s(),
    # diagonal with negative coords: dx=-300 dy=-150, dist 335;
    # non-empty fire sound + loop -> full sound block both sides
    'B-diagonal-sound': _s(sx=-100, sy=-50, tx=-400, ty=-200,
                           resref='M1FIRE', loop=1),
    # has-height, non-sprite target: bh=32 via the GetObjectType slot
    'C-height-non-sprite': _s(hasheight=1, spritetype=3),
    # has-height, sprite: animation GetCastHeight 5
    'D-height-sprite-casth': _s(hasheight=1, spritetype=49, casth=5),
    # target == source -> nDist==0 -> OnArrival slot 0x70
    'E-zero-dist-arrival': _s(tx=100, ty=100),
    # GetShare returns DENIED -> early bail before GetSourcePosition
    'F-bail-non-success': _s(share_rc=1),
    # GOA::Add fails -> dtor (slot 0) + ReleaseShare, no launch
    'G-add-fails': _s(add_rc=1),
    # GetShare spins on SHARED then DENIED before SUCCESS (ret-seq flip)
    'H-share-retry': _s(share_rets=[4, 5, 0]),
}
