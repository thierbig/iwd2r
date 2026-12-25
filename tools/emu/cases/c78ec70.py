"""0x78EC70 CChitin::AddEngine(CWarp*) -> void.

Exe: a non-NULL argument goes to AddTail (0x7fbe4e) of the list at [ecx+0x54]
(lEngines); ret 4.

AddTail is stubbed on both sides and records the list, relative to the object,
and the engine.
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
    m.add_stub({'name': 'CObList::AddTail', 'kind': 'code',
                'addr': addrs['tail_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0x7766}})
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'engine': {'engine': 1},
    'null': {'engine': 0},
}
