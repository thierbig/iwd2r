"""CNetwork::AddModemAddressToList (exe 0x7A4660) - void thiscall(LPCTSTR): the
address goes into the next slot of the list at +0xAA (count at +0xA6)."""
import struct

import msg_model
import net_model

CASE = msg_model.message(
    0, 'CNetwork::AddModemAddressToList', 'AddModemAddressToList', 0x7A4660,
    ('map', '?AddModemAddressToList@CNetwork@@QAEXPBD@Z'), net_model.extra('ctorlen'))

SETS = {
    'first': dict(count=0, text=b'555-1234'),
    'later': dict(count=5, text=b'Standard Modem'),
    'empty': dict(count=2, text=b''),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import lib_model
    BLK_PTR[0] = BLK_LO
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(4), 0,
                [('lpAddress', blk_alloc(4), 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    w = net_model.Net(lib, pe, addrs)
    m.this_addr = w.net
    w.p32(w.net + 0xA6, inp['count'])
    for i in range(8):
        w.p32(w.net + 0xAA + 4 * i, lib.new_chars(b'old %d' % i))
    text = w.block('text', 0x40)
    m.uc.mem_write(text, inp['text'] + b'\0')
    m.set_arg('lpAddress', 0, struct.pack('<I', text))
    msg_model.ctor_len(w)
    w.skip['chitin'] = range(net_model.NET + 0xAA, net_model.NET + 0xCA)
    m.at_end.append(lambda: ['addresses', [lib.get(w.net + 0xAA + 4 * i) for i in range(8)]])
    w.snapshot()
    return m
