"""0x630EB0 CScreenInventory::MapInventoryIdToButtonId(nInventoryId).

The inventory-slot -> UI-button mapping behind SwapWithPortrait (caller
0x6305B0 at 0x63065B): a switch over INT nInventoryId mapping 47 ids
(0x0->0xe, 0x1->0xb, 0x2->0x15, 0x3->0x19, 0x4->0x18, 0x5->0xc,
0x6->0xd, 0x7->0x16, 0xb->0xf, 0xc->0x10, 0xd->0x11, 0xf->5, 0x10->6,
0x11->7, 0x12->0x1e ... 0x32->0x6c; see evidence 630EB0.md for the full
table) and every other id through the UtilAssert default arm, then -1.
Neither side reads `this`.

The UtilAssert stub is noreturn (fix 3): a default-arm set ends AT the
assert on both sides (same callee + equal args; the masked arguments
hide the per-image line/file/expr values -- vanilla IDs like 0x2332 vs
ours __LINE__; the pText NULL is compared for real).  Our build declares
UtilAssert __declspec(noreturn), so a returning stub would walk into
unmapped memory; the default arm's -1 tail is therefore not measured on
those sets -- every mapped id is.

Returns 'u32' -- INT in EAX (default-arm sets terminate instead).
"""

CASE = {
    'name': 'CScreenInventory::MapInventoryIdToButtonId',
    'short': 'ScreenInventory::MapInventoryIdToButtonId',
    'exe': 0x630EB0,
    'ours': 'CScreenInventory::MapInventoryIdToButtonId',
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
    iid = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', anchor, 8,
                [('nInventoryId', iid, 4, 'val')])
    m.set_arg('nInventoryId', 0, struct.pack('<i', inp['id']))

    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, None]})
    return m


import struct

# the full mapped table of evidence 630EB0.md
_TABLE = [(0x0, 0xe), (0x1, 0xb), (0x2, 0x15), (0x3, 0x19), (0x4, 0x18),
          (0x5, 0xc), (0x6, 0xd), (0x7, 0x16),
          (0xb, 0xf), (0xc, 0x10), (0xd, 0x11),
          (0xf, 5), (0x10, 6), (0x11, 7),
          (0x12, 0x1e), (0x13, 0x1f), (0x14, 0x20), (0x15, 0x21),
          (0x16, 0x22), (0x17, 0x23), (0x18, 0x24), (0x19, 0x25),
          (0x1a, 0x26), (0x1b, 0x27), (0x1c, 0x28), (0x1d, 0x29),
          (0x1e, 0x2a), (0x1f, 0x2b), (0x20, 0x2c), (0x21, 0x2d),
          (0x22, 0x49), (0x23, 0x4a), (0x24, 0x4b), (0x25, 0x4c),
          (0x26, 0x4d), (0x27, 0x4e), (0x28, 0x4f), (0x29, 0x50),
          (0x2b, 0x65), (0x2c, 0x66), (0x2d, 0x67), (0x2e, 0x68),
          (0x2f, 0x69), (0x30, 0x6a), (0x31, 0x6b), (0x32, 0x6c)]

SETS = {}
for _inv, _btn in _TABLE:
    SETS['inv-0x%02x' % _inv] = dict(id=_inv)
# default-arm edges: 0x8/0x9/0xa (inside the first gap), 0xe (between the
# two runs), 0x2a (between the 0x22-0x29 and 0x2b-0x32 runs), 0x33 (one
# past the last mapped id), the int extremes, and a negative id
for _inv in (0x8, 0x9, 0xa, 0xe, 0x2a, 0x33, 0x48, 0x7fffffff, -1):
    SETS['inv-0x%08x-default' % (_inv & 0xffffffff)] = dict(id=_inv)
