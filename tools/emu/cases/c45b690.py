"""0x45B690 CGameAnimation::GetAnimationId() -> USHORT.

exe 0x45B690: `mov eax,[esi+4]` (m_animation, this+4), NULL test ->
CUtil::UtilAssert(0x843 /* line 2115 */, expr 0x8A64F0, file 0x8A650C,
0) at 0x45B6AB (noreturn), then `mov ax, word ptr [ecx+4]` reads the
anim object's m_animationID (exe CGameAnimationType /* 0004 */).
ours (src/CGameAnimation.cpp:92) is the same shape through UTIL_ASSERT;
the only semantic observable is the returned word.

Sets:
  id        : anim block planted, m_animationID 0x1234 -> ret 0x1234
  id-zero   : m_animationID 0 -> ret 0 (pins the word load width)
  null-anim : m_animation NULL -> UtilAssert noreturn both sides,
              expr cstr compared by content
"""

import struct

EXE_ANIM = 0x4      # exe m_animation at this+4
EXE_ANIM_ID = 0x4   # exe CGameAnimationType::m_animationID at +4

SETS = {
    'id':        dict(v=0x1234, null=False),
    'id-zero':   dict(v=0x0, null=False),
    'null-anim': dict(v=0x4321, null=True),
}

CASE = {
    'name': 'CGameAnimation::GetAnimationId',
    'short': 'CGameAnimation-GetAnimationId',
    'exe': 0x45B690,
    'ours': ('map', '?GetAnimationId@CGameAnimation@@QAEGXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimation',
    'this_size': 0x8,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'vptr_norm': True,
    'extra': {
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])
    if side == 'orig':
        off_anim = EXE_ANIM
        off_id = EXE_ANIM_ID
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_anim = layout.our_offsets(pdb, 'CGameAnimation')['m_animation'][0]
        off_id = layout.our_offsets(pdb, 'CGameAnimationType')['m_animationID'][0]

    anim = 0
    if not inp['null']:
        anim = blk_alloc(0x8)
        m.uc.mem_write(anim + off_id, struct.pack('<H', inp['v']))
    m.uc.mem_write(this + off_anim, struct.pack('<I', anim))

    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})
    return m
