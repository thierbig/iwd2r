"""0x6B63C0 CGameAnimationTypeMonsterMulti::GetCastHeight(this) -> SHORT

Exe 0x6B63C0-0x6B642A: loads m_animationID (WORD at +4), switches on
& 0xF00:
  * 0x000 or 0x100 -> AX = 35 (0x23);
  * 0x200 -> switch & 0xF, 0..8 -> AX = 144 (0x90), else UtilAssert
    (line 0x2991, file/expr pushed) and falls on the 35 epilogue;
  * anything else -> UtilAssert (line 0x2996) and falls on 35.
Ours (src/CGameAnimationTypeMonsterMulti.cpp:528) is the same switch with
UTIL_ASSERT(FALSE) in both defaults (lines 10641/10646, file ObjAnimation).
The UtilAssert stub is noreturn on BOTH sides with all 4 args masked
(c6eda20/c6e7df0 rule: the exe's returning assert is not walked), so
assert sets terminate at the same callee.  The animationID is planted at
each side's live offset (ctx['off'], exe +4 / ours +4).  Returns 'u16'
(AX; the exe's mov ax leaves identically-wide low 16 bits).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterMulti::GetCastHeight',
    'short': 'Multi::GetCastHeight',
    'exe': 0x6B63C0,
    'ours': 'CGameAnimationTypeMonsterMulti::GetCastHeight',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterMulti',
    'this_size': 0x820,
    'members': ('m_animationID',),
    'field_mapped': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    m.set_this(off['m_animationID'], struct.pack('<H', inp['id'] & 0xFFFF))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    return m


SETS = {
    'g000-n0':   dict(id=0x0000),
    'g000-n13':  dict(id=0x000D),
    'g100-n0':   dict(id=0x0100),
    'g100-nff':  dict(id=0x01FF),
    'g120-n1':   dict(id=0x1201),
    **{f'g200-n{n}': dict(id=0x0200 | n) for n in range(9)},
    'g200-n9-assert':  dict(id=0x0209),
    'g200-n15-assert': dict(id=0x020F),
    'g300-assert':     dict(id=0x0300),
    'g400-assert':     dict(id=0x0400),
    'gb00-assert':     dict(id=0x0B00),
    'gf00-assert':     dict(id=0x0F00),
}
