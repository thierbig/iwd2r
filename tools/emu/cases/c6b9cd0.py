"""0x6B9CD0 CGameAnimationTypeMonsterQuadrant::CGameAnimationTypeMonsterQuadrant ctor.

animationID & 0xF00 switch 0x000 (MWYV/MWY2, 4 quadrants, no extend),
0x100 (MTAN, 4 quadrants, base+extend arrays), 0x200 (MDR1, 6
quadrants, no extend) + default assert.  new CVidCell[3*n] arrays go
through bump_new and the array element ctor through construct_array
(both stubbed); SetResRef / SetPalette inline_ok; ChangeDirection real.
Fixture: anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': ('CGameAnimationTypeMonsterQuadrant::'
             'CGameAnimationTypeMonsterQuadrant'),
    'short': 'MonsterQuadrant::ctor',
    'exe': 0x6B9CD0,
    'ours': ('CGameAnimationTypeMonsterQuadrant::'
             'CGameAnimationTypeMonsterQuadrant'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterQuadrant',
    'this_size': 0x470,
    'members': ('m_animationID', 'm_resRef', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_currentVidCellExtend',
                'm_g1VidCellBase', 'm_g2VidCellBase', 'm_g3VidCellBase',
                'm_charPalette', 'm_falseColor', 'm_bCaster',
                'm_bExtendDir', 'm_nQuadrants', 'm_pathSmooth'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_charPalette',
    'heap_cells_mode': 'quadrant',
    'heap_cells': lambda inp: ([4] if (inp['id'] & 0xF00) == 0x000 else
                               [6] if (inp['id'] & 0xF00) == 0x200 else
                               ([4, 4] if not inp.get('mirror') else [4])),
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {
    'g000-n0': dict(id=0x000, facing=3),
    'g000-n1': dict(id=0x001, facing=10),
    'g100': dict(id=0x100, facing=3),
    'g100-mirror': dict(id=0x100, facing=10, mirror=1),
    'g200': dict(id=0x200, facing=3),
    'g200-mirror': dict(id=0x200, facing=3, mirror=1),
    'g300-default-assert': dict(id=0x300, facing=3),
}
