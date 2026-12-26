"""0x5453F0 CRuleTables::GetCustomSound(this, CString& name, BYTE sound),
__thiscall ret 8.

The name is the sound's number, two digits and counted from 1 (0x54543D lea
eax,[esi+1]; cmp eax,0Ah); the CSOUND.2DA cell at (0, sound) is only the
return value.
"""
import struct

import effect_fixture as fx
import lib_model

CASE = fx.case(0x5453F0, 'CRuleTables', name='GetCustomSound', sig='QBEHAAVCString@@E@Z',
               this_size=0x3000, extra={
                   **lib_model.extra('cstring'),
                   'cell_orig': 0x403440,
                   'cell_ours': ('map', '?GetAtLong@C2DArray@@QBEHABVCPoint@@@Z'),
               })


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, name, snd = blk_alloc(0x3000), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x3000,
                [('sName', name, 4, 'ref'), ('sound', snd, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    lib.quiet_store = True
    m.set_arg('sName', 0, struct.pack('<I', lib.empty))
    m.set_arg('sound', 0, struct.pack('<I', inp['sound']))

    def cell(mc, raw):
        x, y = struct.unpack('<ii', mc.uc.mem_read(raw[1], 8))
        return inp['cell'], [x, y]
    m.add_stub(dict(name='GetAtLong', kind='code', addr=addrs['cell_' + side],
                    conv='thiscall', nargs=1, pop=4, action=cell))
    m.at_end.append(lambda: ['name', [lib.get(name)]])
    return m


SETS = {f'set-{n}-{c}': dict(sound=n, cell=c)
        for n in (0, 1, 8, 9, 10, 40, 99, 255) for c in (0, 7, 23)}
