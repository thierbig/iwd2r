"""0x4FACF0 CMessageColorUpdate::Run() (evidence docs/evidence/4FACF0.md;
scratch listings /tmp/{exe,ours}-4facf0.txt, all addresses
listing-verified).

Shape (both sides, arm-for-arm identical): deny-lock m_targetId via
CGameObjectArray::GetDeny(id, ta, &ppSprite, -1) -- retry while SHARED
(4) or DENIED (5); a status that is neither those nor SUCCESS (0)
bails to the epilogue WITHOUT any release.  On deny SUCCESS: query the
object's type through vtable slot 1 (+0x4, GetObjectType -- planted
STUB_PAGE pocket); only TYPE_SPRITE (49, baked constant in both
images: exe compares '1' at 0x4FAD3F, ours CGameObject.cpp:40) takes
the paint path: colors = pSprite->GetBaseStats()->m_colors, then 7x
pSprite->GetAnimation()->SetColorRange(index, colors[index]) (virtual
slot 0x29, +0xA4 of the animation object), then CColorRanges::Apply
(this+0xC receiver) and CColorEffects::Apply (this+0x28 receiver).
Every SUCCESS path closes with ReleaseDeny(m_targetId).

Structure waivers (deliberate, both noted in the sources): the exe
inlines CGameSprite::GetBaseStats and GetAnimation to plain data
reads -- its animation is a POINTER at sprite+0x50F0 -- while ours
calls the real un-inlined helpers (CGameSprite.cpp:36159 GetAnimation
returns &m_animation, embedded at ours-live m_animation; ours
GetBaseStats returns &m_baseStats).  Neither side records a stub for
the two helpers (c5765f0 doctrine); the fixture plants the animation
per side (exe: pointer cell whose vftable is the pocket; ours: pocket
vftable written straight into the embedded object) and the color
bytes at each side's own read site (exe sprite+0x5C8 flat; ours
sprite+m_baseStats+0x24, both offsets live via layout).  The compare
signal rides the SetColorRange stub args (index, colors[index]) -- a
mis-reconstructed ours offset would read unplanted zero bytes and
DIFF.

The GetObjectGame/GetObjectArray chain ours re-walks per retry is
real code on ours and plain data reads on the exe -- neither side
records a stub call for it; the game_pad trick lands both sides on
the same computed-never-dereferenced receiver game+0x372C.

SETS cover: full paint path (7 SetColorRange + Apply x2 + Release);
deny SHARED-retries twice into the paint path; deny NO_MEMORY bail
(no release at all); non-sprite type (ReleaseDeny only, no paint);
one retry on each code into the paint path; and all-zero colors
(loop still runs all 7 calls).
"""

import struct
from pathlib import Path

# exe-side frozen literals (listing-verified; evidence 4FACF0.md)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin::m_pObjectGame exe offset
EXE_ARRAY_OFF = 0x372C     # CInfGame::m_cObjectArray exe offset
EXE_SPRITE_TYPE = 0x50F0   # CGameSprite::m_animation pointer (exe)
EXE_BASESTATS = 0x5A4      # CGameSprite::m_baseStats (exe)
CCFH_COLORS = 0x24         # CCreatureFileHeader::m_colors (both images)

# STUB_PAGE pockets, identical addresses both sides (planted vtables).
# A vtable slot CELL holds a POINTER to the stub entry (the entry itself
# is zeros; the code hook fires there) -- c4fd1d0 doctrine.
OFF_GV = 0x110             # sprite vftable (slot-1 cell at +0x4)
OFF_GS = 0x150             # GetObjectType stub entry
OFF_AV = 0x190             # animation vftable (SetColorRange cell at +0xA4)
OFF_SC = 0x260             # SetColorRange stub entry
OFF_ANIM = 0x210           # exe-side animation pointer cell

CASE = {
    'name': 'CMessageColorUpdate::Run',
    'short': 'ColorUpdate::Run',
    'exe': 0x4FACF0,
    'ours': ('map', '?Run@CMessageColorUpdate@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageColorUpdate',
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ra_orig': 0x442F90,
        'ra_ours': ('map', '?Apply@CColorRanges@@QAEXPAVCGameSprite@@@Z'),
        'ea_orig': 0x4431C0,
        'ea_ours': ('map', '?Apply@CColorEffects@@QAEXPAVCGameSprite@@@Z'),
        'sc_ours': ('map', '?SetColorRange@CGameAnimation@@QAEXEE@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    # 0x5400: sprite spans past the 0x50F0 animation-pointer cell;
    # 0x1D00: chitin spans past the 0x1C54 m_pObjectGame cell; the two
    # together must stay under the 0x8000 block-area sentinel
    this = blk_alloc(size)
    spr = blk_alloc(0x5400)
    anim_obj = blk_alloc(0x10)
    game = blk_alloc(0x10)
    chb = blk_alloc(0x1D00)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        tid_rel = layout.our_offsets(
            pdb, 'CMessageColorUpdate')['m_targetId'][0]
        base_rel = layout.our_offsets(pdb, 'CGameSprite')['m_baseStats'][0]
        anim_rel = layout.our_offsets(pdb, 'CGameSprite')['m_animation'][0]
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        tid_rel = 0x4
        base_rel = EXE_BASESTATS
        anim_rel = EXE_SPRITE_TYPE
        ch_game = EXE_CHITIN_GAME
        game_pad = 0

    # message field: m_targetId (sprite to repaint)
    m.uc.mem_write(this + tid_rel, pack('<I', inp['tid']))

    # sprite vtable: GetObjectType at slot 1 (+0x4), stub pocket
    m.uc.mem_write(spr, pack('<I', STUB_PAGE + OFF_GV))

    # colors: 7 bytes at each side's own read site (structure waiver)
    colors = bytes(inp['colors'])
    m.uc.mem_write(spr + base_rel + CCFH_COLORS, colors)

    # sprite vtable slot cell -> GetObjectType stub entry (c4fd1d0
    # doctrine: cell holds a pointer, entry is hooked zeros)
    m.uc.mem_write(STUB_PAGE + OFF_GV + 0x4, pack('<I', STUB_PAGE + OFF_GS))

    # the animation: exe keeps a pointer at sprite+0x50F0 into a cell
    # whose vftable is the pocket (its dispatch is a real virtual);
    # ours stores a CGameAnimation* at live m_animation and calls its
    # NON-virtual SetColorRange directly (QAEX at 0x4dd310) -- the
    # pointer value is the same anim_obj cell on both sides so the
    # stub receiver compares equal while the dispatch differs
    m.uc.mem_write(STUB_PAGE + OFF_AV + 0xA4,
                   pack('<I', STUB_PAGE + OFF_SC))
    if side == 'ours':
        m.uc.mem_write(spr + anim_rel, pack('<I', anim_obj))
    else:
        m.uc.mem_write(anim_obj, pack('<I', STUB_PAGE + OFF_AV))
        m.uc.mem_write(spr + anim_rel, pack('<I', anim_obj))

    # chitin -> game chain; both sides end at the same computed-never-
    # dereferenced receiver game+0x372C (c405A10 doctrine)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chb))
    if side == 'ours':
        m.uc.mem_write(chb + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    # GetDeny: scripted status codes (0 SUCCESS, 4 SHARED, 5 DENIED,
    # 6 NO_MEMORY -- baked constants in both images); the sprite
    # pointer is delivered to the &ppObj slot (stack index 2) on the
    # SUCCESS code only
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': list(inp['dq']),
                'rets_writes': [[(2, [spr])] if c == 0 else []
                                for c in inp['dq']]})

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny',
                'kind': 'code', 'addr': addrs['rd_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    # CColorRanges::Apply / CColorEffects::Apply -- stubbed both sides
    # (they walk the applied list and drive the sprite's animation
    # palette; the SetColorRange stub above already carries the paint
    # signal, the Apply receivers carry the message-layout signal)
    m.add_stub({'name': 'CColorRanges::Apply', 'kind': 'code',
                'addr': addrs['ra_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CColorEffects::Apply', 'kind': 'code',
                'addr': addrs['ea_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})

    # planted sprite vtable: GetObjectType (slot 1) -- ret is the
    # per-set sprite type (49 = TYPE_SPRITE, baked in both images)
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + OFF_GS, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': inp['objType']}})

    # SetColorRange: called 7x with (index, colors[index]). The exe
    # reaches the pocket entry through the planted animation vtable
    # (virtual slot 0x29, +0xA4); ours reaches its own non-virtual
    # CGameAnimation::SetColorRange. Same stub NAME on both sides so
    # the calls lanes compare (per-side stub, inline_ok).
    m.add_stub({'name': 'SetColorRange', 'kind': 'code',
                'addr': (STUB_PAGE + OFF_SC if side == 'orig'
                         else addrs['sc_' + side]),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'inline_ok': True,
                'default': {'ret': 0}})
    return m


W = dict(tid=0x4001, objType=49,
         colors=(0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77),
         dq=(0,))

SETS = {
    # full path: deny ok, sprite, 7 SetColorRange, Apply x2, ReleaseDeny
    'ok': dict(W),
    # deny SHARED-retries twice then succeeds; full paint path
    'deny-retry2': dict(W, dq=(4, 4, 0)),
    # deny NO_MEMORY: bail with NO release of anything
    'deny-fail': dict(W, dq=(6,)),
    # non-sprite type: skip the paint entirely, ReleaseDeny only
    'not-sprite': dict(W, objType=0x21),
    # one retry on each code into the full paint path
    'mixed': dict(W, dq=(5, 4, 0)),
    # all-zero colors: the loop still runs all 7 calls
    'zero-colors': dict(W, colors=(0, 0, 0, 0, 0, 0, 0)),
}
