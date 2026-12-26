"""A fixture for small member functions that only read and store members.

The object is filled with 0xEE before the members a set names are planted, and
after the run every byte that changed is recorded as [offset, value], so a
store one side leaves out shows even when it stores zero (machine.py's final
state starts from a zeroed object and cannot tell the two apart).

A set is {'args': [...], 'members': {name: (format, value)}}.
"""
import struct

FILL = 0xEE


def machine_for(case, side, inp, pe, addrs, ctx, arg_formats=(), fill=FILL):
    """The machine with its by-value arguments and members planted.  Bytes of
    an argument slot above its own width are garbage, as VC6 leaves them."""
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(case['this_size'])
    slots = [(f'arg{i}', blk_alloc(4), 4, 'val') for i in range(len(arg_formats))]
    m = Machine(side, pe, addrs[side], case['convention'], this, case['this_size'], slots)
    for i, fmt in enumerate(arg_formats):
        m.set_arg(f'arg{i}', 0, struct.pack('<' + fmt, inp['args'][i]).ljust(4, b'\xCC'))
    m.set_this(0, bytes([fill]) * case['this_size'])
    for name, (fmt, value) in inp.get('members', {}).items():
        m.set_this(ctx['off'][side][name], struct.pack('<' + fmt, value))
    return m


def record_changes(m, case, skip=()):
    """Record the object's changed bytes at the end; call it after the last
    plant.  `skip` holds (offset, size) ranges compared some other way."""
    before = bytes(m.uc.mem_read(m.this_addr, case['this_size']))

    def decode():
        after = bytes(m.uc.mem_read(m.this_addr, case['this_size']))
        return ['changed', [[hex(i), hex(b)] for i, (a, b) in enumerate(zip(before, after))
                            if a != b and not any(o <= i < o + n for o, n in skip)]]
    m.at_end.append(decode)
    return m
