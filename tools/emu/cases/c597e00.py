"""0x597E00 CChitin::GetCurrentVideoMode() -> CVidMode*.

Exe: [ecx+0x3c4] (pActiveEngine); NULL gives 0, else [engine+4] (pVidMode).

The words around pVidMode in the engine hold decoys.
"""

import struct

CASE = {
    'name': 'CChitin::GetCurrentVideoMode',
    'short': 'GetCurrentVideoMode',
    'exe': 0x597E00,
    'ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': ('pActiveEngine',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    off = ctx['off'][side]
    engine = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    vm = 4
    if side == 'ours':
        import layout
        vm = layout.our_offsets(ctx['pdb'], 'CWarp')['pVidMode'][0]
    m.uc.mem_write(this, b'\xEE' * size)
    m.uc.mem_write(engine, b'\xDD' * 0x20)
    m.uc.mem_write(engine + vm, struct.pack('<I', inp['mode']))
    m.set_this(off['pActiveEngine'],
               struct.pack('<I', engine if inp['engine'] else 0))
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'engine': {'engine': 1, 'mode': 4660},
    'engine-no-mode': {'engine': 1, 'mode': 0},
    'no-engine': {'engine': 0, 'mode': 4660},
}
