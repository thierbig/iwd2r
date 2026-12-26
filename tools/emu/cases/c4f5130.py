"""0x4F5130 CMessageAddItem::CMessageAddItem(const CItem&, LONG, LONG).

exe: inlined CMessage(caller, target) base (base vtable 0x847B40 first,
derived 0x848BE8 last), calls CItem::CItem 0x4E7840 on this+0xC and
CItem::SetResRef 0x4E8350(&item.cResRef, TRUE), then copies five fields
straight from the source item (WORD +0x18/+0x1A/+0x1C/+0x1E, DWORD +0x20).
ret 0xC.

ours: same body (src/CMessage.cpp `// 0x4F5130`); the base ctor is a real
call on our side, CItem() is the implicit subobject ctor and SetResRef the
real member.  CItem's own contract is out of scope (Bart's lane): both
CItem::CItem and SetResRef are stubbed under shared names, so the item
subobject's resref/default-field bytes are sentinel on both sides and NOT
compared.  What IS compared: base comm/type fields, the five copied fields,
and the call sequence (ctor, SetResRef, no others).
"""
import struct

CASE = {
    'name': 'CMessageAddItem::CMessageAddItem',
    'short': 'AddItem ctor: inlined base + stubbed CItem ctor/SetResRef + 5 field copies',
    'exe': 0x4F5130,
    'ours': 'CMessageAddItem::CMessageAddItem',
    'convention': 'thiscall',
    'this_class': 'CMessageAddItem',
    'this_size': 0xFA,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'ictor_orig': 0x4E7840,          # exe CItem::CItem
        'ictor_ours': ('map', '??0CItem@@QAE@XZ'),
        'setref_orig': 0x4E8350,         # exe CItem::SetResRef(const CResRef&, BOOL)
        'setref_ours': ('map', '?SetResRef@CItem@@QAEXABVCResRef@@H@Z'),
    },
    'returns': 'void',
}

ITEM_SIZE = 0x28


def _item(t):
    """Source CItem image: vptr slot, cResRef span (+0xC, never read:
    SetResRef stubbed), the five copied fields at +0x18/+0x1A/+0x1C/
    +0x1E/+0x20."""
    return (struct.pack('<I', 0)                    # vptr slot
            + bytes([0xAA]) * (0x18 - 4)            # incl. cResRef at +0xC
            + struct.pack('<HHHH', t['u1'], t['u2'], t['u3'], t['wear'])
            + struct.pack('<I', t['flags']))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    item = blk_alloc(ITEM_SIZE)                # source item (arg)
    cb = blk_alloc(4)
    tb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('item', item, ITEM_SIZE, 'ref'),
                 ('caller', cb, 4, 'val'), ('target', tb, 4, 'val')])
    m.uc.mem_write(item, _item(inp))
    m.uc.mem_write(cb, struct.pack('<I', inp['caller']))
    m.uc.mem_write(tb, struct.pack('<I', inp['target']))

    def stub(name, addr, nargs, pop, conv='thiscall', inline=False,
             rets=None, ret=0):
        d = {'name': name, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': ret},
             'inline_ok': inline}
        if rets is not None:
            d['rets'] = rets
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    # CItem's own contract is out of scope; paired no-op stubs keep the
    # item subobject sentinel on both sides.
    stub('CItem::ctor', addrs['ictor_' + which], 0, 0)
    stub('CItem::SetResRef', addrs['setref_' + which], 2, 8)
    return m


SETS = {
    'plain': dict(u1=2, u2=3, u3=4, wear=5, flags=0x1C, caller=0x11,
                  target=0x22),
    'zero': dict(u1=0, u2=0, u3=0, wear=0, flags=0, caller=0, target=0),
    'extreme': dict(u1=0xFFFF, u2=0xFFFE, u3=0x8001, wear=0x7FFF,
                    flags=0xFFFF00FF, caller=0x89ABCDEF, target=0x2345678A),
}
