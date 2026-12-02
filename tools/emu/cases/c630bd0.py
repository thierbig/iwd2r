"""0x630BD0 CScreenInventory::MapButtonIdToInventoryId(nButtonId).

The inverse of MapInventoryIdToButtonId (0x630EB0) with 15 callers in
the inventory screen: a switch over INT nButtonId mapping 47 ids
(0xe->0x0, 0xb->0x1, 0x15->0x2, 0x19->0x3, 0x18->0x4, 0xc->0x5,
0xd->0x6, 0x16->0x7, 0x17->0x8, 0x5->0xf, 0x6->0x10, 0x7->0x11,
0x1e->0x12 ... 0x6c->0x32; see evidence 630BD0.md for the full table)
and every other id through the UtilAssert default arm, then -1.
Neither side reads `this`.

The UtilAssert stub is noreturn (fix 3): a default-arm set ends AT the
assert on both sides (same callee + equal args; the masked arguments
hide the per-image line/file/expr values -- vanilla IDs like 0x2286 vs
ours __LINE__; the pText NULL is compared for real).  Our build declares
UtilAssert __declspec(noreturn), so a returning stub would walk into
unmapped memory; the default arm's -1 tail is therefore not measured on
those sets -- every mapped id is.

Returns 'u32' -- INT in EAX (default-arm sets terminate instead).
"""

CASE = {
    'name': 'CScreenInventory::MapButtonIdToInventoryId',
    'short': 'ScreenInventory::MapButtonIdToInventoryId',
    'exe': 0x630BD0,
    'ours': 'CScreenInventory::MapButtonIdToInventoryId',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    anchor = blk_alloc(8)
    bid = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', anchor, 8,
                [('nButtonId', bid, 4, 'val')])
    m.set_arg('nButtonId', 0, struct.pack('<i', inp['id']))

    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, None]})
    return m


import struct

# the full mapped table of evidence 630BD0.md (inverse of 630EB0's)
_TABLE = [(0xe, 0x0), (0xb, 0x1), (0x15, 0x2), (0x19, 0x3), (0x18, 0x4),
          (0xc, 0x5), (0xd, 0x6), (0x16, 0x7), (0x17, 0x8),
          (0x5, 0xf), (0x6, 0x10), (0x7, 0x11),
          (0x1e, 0x12), (0x1f, 0x13), (0x20, 0x14), (0x21, 0x15),
          (0x22, 0x16), (0x23, 0x17), (0x24, 0x18), (0x25, 0x19),
          (0x26, 0x1a), (0x27, 0x1b), (0x28, 0x1c), (0x29, 0x1d),
          (0x2a, 0x1e), (0x2b, 0x1f), (0x2c, 0x20), (0x2d, 0x21),
          (0x49, 0x22), (0x4a, 0x23), (0x4b, 0x24), (0x4c, 0x25),
          (0x4d, 0x26), (0x4e, 0x27), (0x4f, 0x28), (0x50, 0x29),
          (0x65, 0x2b), (0x66, 0x2c), (0x67, 0x2d), (0x68, 0x2e),
          (0x69, 0x2f), (0x6a, 0x30), (0x6b, 0x31), (0x6c, 0x32)]

SETS = {}
for _btn, _inv in _TABLE:
    SETS['btn-0x%02x' % _btn] = dict(id=_btn)
# default-arm edges: 0-4 (below the first mapped id), 0x8/0x9/0xa, the
# 0x12-0x14 hole, 0x2e (one past the 0x2b-0x2d run), 0x51 (one past the
# 0x49-0x50 run), the int extremes, and a negative id
for _btn in (0x0, 0x1, 0x4, 0x8, 0x9, 0xa, 0x12, 0x14, 0x2e, 0x51,
             0x7fffffff, -1):
    SETS['btn-0x%08x-default' % (_btn & 0xffffffff)] = dict(id=_btn)
