"""0x5114D0 CMessageVisualEffect::Run(), emulated against our port of the
same message handler (src/CMessage.cpp CMessageVisualEffect::Run).

Shape (exe 0x5114D0..0x51163A, scratch listing exe-5114D0.txt; ours at
?Run@CMessageVisualEffect@@UAEXXZ): GetDeny the message target (retry
while SHARED/DENIED, bail silently when the code is not SUCCESS), then
when the object is TYPE_SPRITE: effect type 3 stores the property into
the sprite's mirror-image count, type 0x17 (23) stores it into the
stone-skins count and -- when nonzero -- calls the sprite's
SetColorRange(14), and when zero runs the 8-entry color loop (colors
0..6 from CCreatureFileHeader m_colors, entry 7 from m_effectVersion,
pushed into the sprite's CGameAnimation SetColorRange together with
the loop index, then ClearColorEffectsAll); ReleaseDeny in every arm
that got past the deny gate.

Waivers, all listing-verified (exe-5114D0.txt / ours-5114d0.txt):
1.  Sprite base pad: ours' derived-stats block sits deeper in
    CGameSprite than the exe's absolute stone/mirror addresses
    (0xA08/0xA60).  The GetDeny stub hands ours a base pointer shifted
    by EXE_SPRITE_STONE minus the live PDB nested
    (m_derivedStats, m_nStoneSkins) offset; every field access through
    either side's own offsets then lands on identical absolute
    addresses -- the mirror arm re-derives the same pad from
    m_nMirrorImages, and the color reads coincide too (ours'
    m_baseStats + m_colors == exe's 0x5C8 array, m_effectVersion even
    shares exe's color[7] byte at 0x5CF).
2.  Receiver masks: GetObjectType (fake vtable dispatch, sprite base
    differs by the pad), CGameSprite::SetColorRange(14) and the two
    CGameAnimation calls (exe receiver is the planted animation
    pointer, ours is the real GetAnimation() return -- a different
    address by construction) get mask 0; the stubs never dereference
    their receivers (c515cc0 class).  Range/color arguments and
    ReleaseDeny arguments compare for real.
3.  GetDeny seam: ours pushes full ECX after `mov cl,[THREAD_ASYNCH]`
    (upper bits are leftovers from the GetObjectArray call), the exe
    zeroes EDX first -- deny-byte slot masked 0xff.  &ppObj is a
    caller-stack address that differs between the frames -- masked 0,
    the stub delivers the sprite pointer via 'writes' INTO that slot.
4.  Animation dispatch: the exe calls through the planted animation
    vtable ([anim+0xA4] SetColorRange / [anim+0x98]
    ClearColorEffectsAll, stub addresses planted in VT_ANIM); ours
    calls the same-named functions directly -- the ours-side stubs
    hook the real mapped functions, the exe-side stubs hook the
    planted vtable slots, names match, calls compare.
5.  Accessor chain: ours' CBaldurChitin::GetObjectGame,
    CInfGame::GetObjectArray, CGameSprite::GetBaseStats /
    GetDerivedStats / GetAnimation are real out-of-line calls over
    planted memory and produce no stub events; the exe inlines all of
    them (c4282c0 class).
6.  Status byte / TYPE_SPRITE / chitin globals are pre-run plants on
    both images and never compared; the compared state is everything
    the run itself writes (the stone/mirror/color stores land on the
    shared absolute addresses from waiver 1).

Undriven arms: the two NULL-animation UtilAssert arms (exe 0x83f in
the color loop and 0x83c before ClearColorEffectsAll) -- ours has no
assert there and would dereference a NULL animation pointer, so the
fixture keeps the animation pointer non-NULL on both sides rather than
fabricate behavior; the unbounded deny retry is bounded by 'rets'
exhausting to SUCCESS.

Fixture note: ours-side offsets (message fields, sprite nested stats,
chitin members) are read live from the PDB via layout; nothing
hard-codes an ours-side offset.  The message field offsets were
verified identical to the exe's (targetId +4, type +0xC, property
+0xD) and are planted at both the live and the literal offsets.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch exe-5114D0.txt)
EXE_ARRAY_OFF = 0x372C
EXE_CHITIN_GAME = 0x1C54
EXE_SPRITE_STONE = 0xA08
EXE_SPRITE_MIRROR = 0xA60
EXE_SPRITE_COLORS = 0x5C8
EXE_SPRITE_ANIMPTR = 0x50F0
VT_SPR = 0x800          # fake sprite vtable: [+4] = GetObjectType
VT_ANIM = 0x900         # fake animation vtable: [+0xA4]/[+0x98] stubs

CASE = {
    'name': 'CMessageVisualEffect::Run',
    'short': 'Run() applies mirror/stone-skin/color-range visual effects',
    'exe': 0x5114D0,
    'ours': ('map', '?Run@CMessageVisualEffect@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageVisualEffect',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'sscr_orig': 0x765BD0,
        'sscr_ours': ('map', '?SetColorRange@CGameSprite@@QAEXE@Z'),
        'ascr_ours': ('map', '?SetColorRange@CGameAnimation@@QAEXEE@Z'),
        'aclr_ours': ('map', '?ClearColorEffectsAll@CGameAnimation@@QAEXXZ'),
        'ic_orig': 0x84C507,
        'ic_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gchitinb_orig': 0x8CF6DC,
        'gchitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x10)
    sarr = blk_alloc(0x5200)    # sprite storage; spans exe anim-ptr +4
    anim = blk_alloc(0x100)
    vtbl = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cs = layout.our_offsets(pdb, 'CMessageVisualEffect')
        tgt_off = cs['m_targetId'][0]
        etype_off = cs['m_nEffectType'][0]
        eprop_off = cs['m_nEffectProperty'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        # live nested offsets within CGameSprite (absolute from sprite)
        stone_rel = layout.nested_offset(
            pdb, 'CGameSprite', ('m_derivedStats', 'm_nStoneSkins'))
        mirror_rel = layout.nested_offset(
            pdb, 'CGameSprite', ('m_derivedStats', 'm_nMirrorImages'))
        colors_rel = layout.nested_offset(
            pdb, 'CGameSprite', ('m_baseStats', 'm_colors'))
        anim_rel = layout.our_offsets(pdb, 'CGameSprite')['m_animation'][0]
        # pad so ours' stone store lands on the exe's absolute address;
        # the mirror arm derives the same pad (asserted below)
        pad = EXE_SPRITE_STONE - stone_rel
        assert pad == EXE_SPRITE_MIRROR - mirror_rel
    else:
        tgt_off, etype_off, eprop_off = 4, 0xC, 0xD
        game_pad = 0
        ch_game = EXE_CHITIN_GAME
        stone_rel = EXE_SPRITE_STONE
        colors_rel = EXE_SPRITE_COLORS
        anim_rel = None             # exe reads the pointer field instead
        pad = 0

    # ours' sprite base shifted so its deeper fields land on the exe's
    # absolute field addresses (waiver 1)
    spr = sarr + 0x10 + pad

    # chitin: both globals alias one blob; game pointer carries the pad
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['gchitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))

    # message fields (waiver note: live + literal plants coincide)
    m.uc.mem_write(this + tgt_off, pack('<I', inp['moid']))
    m.uc.mem_write(this + etype_off, bytes([inp['etype']]))
    m.uc.mem_write(this + eprop_off, bytes([inp['eprop']]))

    # sprite: fake vtable blob for the GetObjectType dispatch (slot +4
    # holds the stub-page hook address, c59aef0 pattern), the shared
    # color array, and the animation pointer (both sides, at their own
    # offsets -- receivers are masked, waiver 2, but non-NULL keeps
    # ours' color-loop path alive)
    animvt = blk_alloc(0x100)
    m.uc.mem_write(spr, pack('<I', vtbl))
    m.uc.mem_write(vtbl + 4, pack('<I', STUB_PAGE + VT_SPR + 4))
    for i in range(8):
        m.uc.mem_write(spr + colors_rel + i, bytes([inp['c%d' % i]]))
    if side == 'ours':
        m.uc.mem_write(spr + anim_rel, pack('<I', anim))
    else:
        m.uc.mem_write(spr + EXE_SPRITE_ANIMPTR, pack('<I', anim))
        m.uc.mem_write(anim, pack('<I', animvt))
        m.uc.mem_write(animvt + 0xA4, pack('<I', STUB_PAGE + VT_ANIM + 0xA4))
        m.uc.mem_write(animvt + 0x98, pack('<I', STUB_PAGE + VT_ANIM + 0x98))

    # status byte constants the deny loop reloads every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5),
                    ('ta', 0), ('ic', 49)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # deny byte: ours full ECX after a byte mov; &ppObj:
          # caller-stack slot differs, sprite delivered via writes
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp['deny'] == 'retry':
        gd['rets'] = [4, 5]     # SHARED, DENIED, then exhaust -> SUCCESS
    elif inp['deny'] == 'fail':
        gd['default'] = {'writes': [(2, [spr])], 'ret': 2}
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + VT_SPR + 4, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp['objtype']}})

    # sprite SetColorRange(14): exe direct call, ours direct call
    m.add_stub({'name': 'CGameSprite::SetColorRange', 'kind': 'code',
                'addr': addrs['sscr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})

    if side == 'ours':
        ascr_addr = addrs['ascr_ours']
        aclr_addr = addrs['aclr_ours']
    else:
        # through the planted animation vtable
        ascr_addr = STUB_PAGE + VT_ANIM + 0xA4
        aclr_addr = STUB_PAGE + VT_ANIM + 0x98
    m.add_stub({'name': 'CGameAnimation::SetColorRange', 'kind': 'code',
                'addr': ascr_addr, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameAnimation::ClearColorEffectsAll',
                'kind': 'code', 'addr': aclr_addr, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    return m


W = dict(moid=0x1234, objtype=49, deny='ok', eprop=0,
         c0=0x10, c1=0x21, c2=0x32, c3=0x43,
         c4=0x54, c5=0x65, c6=0x76, c7=0x87)

SETS = {
    # effect type 3: mirror-image count store, then ReleaseDeny
    'run-mirror': dict(W, etype=3, eprop=0xAA),
    # type 23, property nonzero: stone-skins store + SetColorRange(14)
    'run-stone-nonzero': dict(W, etype=23, eprop=0x37),
    # type 23, property zero: stone-skins store + 8x anim SetColorRange
    # (colors 0..6 = m_colors, 7 = m_effectVersion) + ClearColorEffectsAll
    'run-stone-zero': dict(W, etype=23, eprop=0),
    # effect type neither 3 nor 23: deny, sprite check, ReleaseDeny only
    'run-other-type': dict(W, etype=5),
    # object is not TYPE_SPRITE: straight to ReleaseDeny
    'run-nonsprite': dict(W, etype=3, objtype=7),
    # GetDeny SHARED then DENIED then SUCCESS (rets exhaust) -> full path
    'run-deny-retry': dict(W, etype=3, deny='retry'),
    # GetDeny returns 2: not SUCCESS -> silent return, no ReleaseDeny
    'run-deny-fail': dict(W, etype=3, deny='fail'),
}
