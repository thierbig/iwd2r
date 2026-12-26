"""0x6B4180 CGameAnimationTypeMonsterMulti::CGameAnimationTypeMonsterMulti ctor.

animationID & 0xF00 switch 0x000 (MWYV), 0x100 (MTAN), 0x200 (MDR1,
9 quadrants, split BAMs; low nibble 0..8 arms incl. the five
MDR1_GR/AQ/BL/BR/MC/PU CVidBitmap SetResRef blocks) + default assert.
The CVidCell array new[]/construct_array and the CString suffix ops are
stubbed; SetResRef/SetPalette inline_ok; ChangeDirection real.
Fixture: anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': ('CGameAnimationTypeMonsterMulti::'
             'CGameAnimationTypeMonsterMulti'),
    'short': 'MonsterMulti::ctor',
    'exe': 0x6B4180,
    'ours': 'CGameAnimationTypeMonsterMulti::CGameAnimationTypeMonsterMulti',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterMulti',
    'this_size': 0x820,
    'members': ('m_animationID', 'm_resRef', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_g1VidCellBase',
                'm_g2VidCellBase', 'm_g3VidCellBase', 'm_g4VidCellBase',
                'm_g5VidCellBase', 'm_charPalette', 'm_falseColor',
                'm_nQuadrants', 'm_bSplitBams', 'm_bDoubleBlit',
                'field_446', 'field_44E', 'field_508', 'field_5C2',
                'field_67C', 'field_736'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_charPalette',
    'heap_cells_mode': 'multi',
    'heap_cells': lambda inp: ([9] if (inp['id'] & 0xF00) == 0x200 else [1]),
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {'g000': {'facing': 3, 'id': 0},
 'g000-facing10': {'facing': 10, 'id': 0},
 'g100': {'facing': 3, 'id': 256},
 'g200-n0': {'facing': 3, 'id': 512},
 'g200-n1': {'facing': 3, 'id': 513},
 'g200-n2': {'facing': 3, 'id': 514},
 'g200-n3-gr': {'facing': 3, 'id': 515},
 'g200-n4-aq': {'facing': 3, 'id': 516},
 'g200-n5-bl': {'facing': 3, 'id': 517},
 'g200-n6-br': {'facing': 3, 'id': 518},
 'g200-n7-mc': {'facing': 3, 'id': 519},
 'g200-n8-pu': {'facing': 3, 'id': 520},
 'g200-n9-assert': {'facing': 3, 'id': 521},
 'g300-default-assert': {'facing': 3, 'id': 768}}
