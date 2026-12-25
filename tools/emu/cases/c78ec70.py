"""0x78EC70 CChitin::AddEngine(CWarp*) -> void.

Exe: a non-NULL argument goes to AddTail (0x7fbe4e) of the list at [ecx+0x54]
(lEngines); ret 4.

Ours inlines the AddTail body (ours 0x4a20a0: operator new(0xC) via thunk
0x4089a9, the zeroed node ctor, then the identical head/tail/count stores
against +0x54/+0x58/+0x5c/+0x60), so the exe-side AddTail stub is an
'add_tail' action that performs and records the same stores in the same
order (node bump-allocated at the same VA via bump_new on ours), and the
stub is inline_ok for the one-sided call.  Ours' real operator new is
stubbed bump_new (the CRT heap is unbound); the exe allocates its node
inside the stub.  NULL argument: both sides return without touching the
list (exe 0x78ec76 je / ours 0x4a20ac je).
"""

import struct

CASE = {
    'name': 'CChitin::AddEngine',
    'short': 'AddEngine',
    'exe': 0x78EC70,
    'ours': ('map', '?AddEngine@CChitin@@QAEXPAVCWarp@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': (),
    'field_mapped': False,
    'extra': {
        'tail_orig': 0x7FBE4E,
        'tail_ours': ('map', '?AddTail@?$CList@PAVCObject@@PAV1@@@QAEPAU__POSITION@@PAVCObject@@@Z'),
        'new_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    off = ctx['off'][side]
    engine = blk_alloc(0x20)
    cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pNewEngine', cell, 4, 'val')])
    m.uc.mem_write(cell, struct.pack('<I', engine if inp['engine'] else 0))
    if side == 'ours':
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['tail_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'add_tail',
                'inline_ok': True})
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'engine': {'engine': 1},
    'null': {'engine': 0},
}
