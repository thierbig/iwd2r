"""0x6A48E0 CGameAnimationTypeTownStatic::CGameAnimationTypeTownStatic ctor.

animationID & 0xF00 switch: 0x000 low-nibble 0/2 (with high-nibble
string branches) + default assert; 0x100 low-nibble 0/1/2 + default
assert; 0x200..0x800 plain arms; default assert.  No ChangeDirection
call (m_currentBamDirection = facing).  Fixture: anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': 'CGameAnimationTypeTownStatic::CGameAnimationTypeTownStatic',
    'short': 'TownStatic::ctor',
    'exe': 0x6A48E0,
    'ours': 'CGameAnimationTypeTownStatic::CGameAnimationTypeTownStatic',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeTownStatic',
    'this_size': 0x520,
    'members': ('m_animationID', 'm_currentVidCell', 'm_currentVidCellBase',
                'm_g1VidCellBase', 'm_charPalette', 'm_falseColor',
                'm_bCanLieDown', 'm_pSndDeath'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_g1VidCellBase',
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {
    'g000-n0-lo': dict(id=0x000, facing=3),
    'g000-n0-hi': dict(id=0x010, facing=5),
    'g000-n2-lo': dict(id=0x002, facing=10),
    'g000-n2-hi': dict(id=0x012, facing=3),
    'g000-n1-assert': dict(id=0x001, facing=3),
    'g100-n0-lo': dict(id=0x100, facing=3),
    'g100-n0-hi': dict(id=0x110, facing=5),
    'g100-n1': dict(id=0x101, facing=7),
    'g100-n2-lo': dict(id=0x102, facing=3),
    'g100-n2-hi': dict(id=0x112, facing=3),
    'g100-n3-assert': dict(id=0x103, facing=3),
    'g200': dict(id=0x200, facing=3),
    'g300': dict(id=0x300, facing=5),
    'g400-lo': dict(id=0x400, facing=3),
    'g400-hi': dict(id=0x410, facing=3),
    'g500': dict(id=0x500, facing=3),
    'g600': dict(id=0x600, facing=3),
    'g700-lo': dict(id=0x700, facing=3),
    'g700-hi': dict(id=0x710, facing=3),
    'g800': dict(id=0x800, facing=3),
    'g900-default-assert': dict(id=0x900, facing=3),
}
