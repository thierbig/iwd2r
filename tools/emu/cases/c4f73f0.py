"""0x4F73F0 CMessageHandler::ImportantMessage -- pure predicate.

Exe 0x4F73F0: reads pData[CNetwork::SPEC_MSG_FLAG] via the index global
at 0x85e674 (image .data == 0), compares against the 0xFF constant at
0x85e680, then pData[SPEC_MSG_TYPE] (index global 0x85e678 == 1)
against 0x43, then pData[SPEC_MSG_SUBTYPE] (index global 0x85e67C == 2)
against the accepted set {0, 1, 5, 8, 12, 18, 27, 28, 39, 40, 44, 45,
52, 57, 58} -- 0 enters through `test al,al` (0x4F741A) / `je accept`
(0x4F741C).  `ret 8` (0x4F745B): two stack args, ECX ignored.  Ours
(CMessage.cpp:10539) matches after adding case 0 (de85e85e4); dwSize is
never read on either side.

`this` is never dereferenced (non-static member, unused ECX), so the
verdict rides on EAX alone.  Sets cover every accepted subtype (the
whole cmp chain), each rejection arm, and prove dwSize is dead.
"""

import struct

CASE = {
    'name': 'CMessageHandler::ImportantMessage',
    'short': 'CMessageHandler-ImportantMessage',
    'exe': 0x4F73F0,
    'ours': 'CMessageHandler::ImportantMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageHandler',
    'this_size': 4,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(4)
    buf = blk_alloc(8)
    sz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 4,
                [('pData', buf, 4, 'ref'), ('dwSize', sz, 4, 'val')])
    m.set_arg('pData', 0, bytes(inp['buf']).ljust(8, b'\xAA'))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwSize']))
    return m


def _msg(sub, flag=0xFF, typ=67):
    return dict(buf=[flag, typ, sub], dwSize=3)


SETS = {
    # every accepted subtype (exe cmp chain 0x4F741A-0x4F7452)
    **{f'acc-sub-{s}': _msg(s) for s in
       (0, 1, 5, 8, 12, 18, 27, 28, 39, 40, 44, 45, 52, 57, 58)},
    # rejected subtypes: not in chain, neighbours of accepted values
    'rej-sub-2': _msg(2),
    'rej-sub-59': _msg(59),
    'rej-sub-ff': _msg(0xFF),
    'rej-all-zero': _msg(0, flag=0, typ=0),
    # wrong flag byte (SPEC_MSG_FLAG_ENABLED is 0xFF)
    'rej-flag-fe': _msg(1, flag=0xFE),
    'rej-flag-0-sub0': _msg(0, flag=0),
    # wrong type byte (67 == 'C'); neighbours
    'rej-type-66': _msg(1, typ=66),
    'rej-type-68-sub0': _msg(0, typ=68),
    # dwSize is never read: same buffer, extreme sizes
    'dwsize-zero': dict(buf=[0xFF, 67, 1], dwSize=0),
    'dwsize-huge': dict(buf=[0xFF, 67, 1], dwSize=0xFFFFFFFF),
}
