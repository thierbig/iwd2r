"""CMessage90::GetCommType (exe 0x66F250) - SHORT thiscall(), a virtual: who gets the message.

The body is `mov ax,5`: this one class has the number in the code, where the others load a
constant.  5 is BROADCAST_FORCED_OTHERS.
No input: the whole result is the returned value.
"""

CASE = {
    'name': 'CMessage90::GetCommType',
    'short': 'CMessage90::GetCommType',
    'exe': 0x66f250,
    'ours': ('map', '?GetCommType@CMessage90@@UAEFXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}

SETS = {'constant': dict()}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    return Machine(side, pe, addrs[side], 'thiscall', blk_alloc(0x10), 0x10, [])
