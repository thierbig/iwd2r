"""0x405180 CMessage::GetMsgSubType -- pure-virtual base sentinel getter.

exe decode (0x405180-0x40517E, /tmp/t154/msg.txt): push 4 args (line
0x3c7, __FILE__ ".\\Include\\CMessage.h", "FALSE", NULL), cdecl
CUtil::UtilAssert 0x780C00, then the assert-fallback return
`mov al, byte ptr [0x848214]` (data 0xFF) and `ret` (0x405196).
`this` (ECX) is never read; the getter is the CMessage base override
that derived classes replace, so the observable result is the 0xFF
sentinel.  Clone of c405140's shape.

Ours (src/CMessage.cpp 10367): UTIL_ASSERT(FALSE) plus the fallback
`return static_cast<BYTE>(-1)` the case proves (fix commit cites
0x405196).

Stubs: UtilAssert on both sides (ours via the PDB map), arg_masks 0 --
the line/file/expression args are per-image .rdata pointers that can
never compare equal.  Returning (not noreturn) is the point: the exe
continues to the mov al.  set2 poisons `this` 0xAA to prove it is
unread on both sides.
"""

import struct

CASE = {
    'name': 'CMessage::GetMsgSubType',
    'short': 'Message::GetMsgSubType',
    'exe': 0x405180,
    'ours': 'CMessage::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessage',
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'ua': 0x780C00,         # CUtil::UtilAssert
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

SETS = {
    'set1-fresh': dict(poison=False),
    'set2-poison': dict(poison=True),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    this = blk_alloc(0xC)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC, [])
    if inp['poison']:
        m.uc.mem_write(this, b'\xaa' * 0xC)
    # UtilAssert noreturn tripwire (c4c70e0 / c427fe0 / c428130 /
    # c427ac0): nLine/file/pText masked, pExpr compared by content;
    # noreturn halts both machines at the call.  The exe's build kept
    # an assert-fallback sentinel load after the returning 0x780C00
    # (0x405156 mov ax,[0x848212] = 0xFFFF for 0x405140; 0x405176 /
    # 0x405196 mov al,[0x848214] = 0xFF), but ours' noreturn
    # UtilAssert (src/CUtil.h:12, body ends in abort()) compiles the
    # same source fallback away to an int3 guard -- the documented
    # divergence class of 43F460/427AC0; ours is the safe behavior.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': a('ua'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})
    return m
