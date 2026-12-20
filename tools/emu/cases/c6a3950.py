"""0x6A3950 CGameAnimationTypeFlying::CGameAnimationTypeFlying ctor.

animationID & 0xF00 switch over 0x000 (AEAG), 0x100 (AGUL), 0x200 (AVUL),
0x300/0x400 (ABIR), default UtilAssert; a false-color setup then
ChangeDirection(facing) (left real on both sides so the SequenceSet
receives the per-arm sequence; m_falseColor is cleared before the
palette SetPaletteEntry branch, so the transparent-color path is not
taken).  Fixture: tools/emu/anim_ctor.py (c55cd70 Explosion2 shape)."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': 'CGameAnimationTypeFlying::CGameAnimationTypeFlying',
    'short': 'Flying::ctor',
    'exe': 0x6A3950,
    'ours': 'CGameAnimationTypeFlying::CGameAnimationTypeFlying',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeFlying',
    'this_size': 0x520,
    'members': ('m_animationID', 'm_currentVidCell', 'm_currentVidCellBase',
                'm_g1VidCellBase', 'm_charPalette', 'm_currentBamSequence',
                'm_currentBamDirection', 'm_falseColor',
                'm_extendDirectionTest'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_g1VidCellBase',
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {
    'id-000': dict(id=0x000, facing=3),
    'id-100': dict(id=0x100, facing=5),
    'id-200': dict(id=0x200, facing=10),
    'id-300': dict(id=0x300, facing=3),
    'id-400': dict(id=0x400, facing=10),
    'id-500-default-assert': dict(id=0x500, facing=3),
}
