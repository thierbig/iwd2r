"""Shared fixture of the one-object cases: small member functions whose whole
effect is a few stores into `this`, a returned member or one forwarded call.

Every byte of `this` starts as FILL on both sides, so a store that one side
leaves out shows up even when the value stored is zero.  A BYTE argument is
passed with garbage in its upper bytes, as VC6 and MSVC both push it.
"""
import struct

FILL = 0xA5


def byte_arg(value):
    """A BYTE parameter as a pushed dword with undefined upper bytes."""
    return 0xCCCCCC00 | (value & 0xFF)


def word_arg(value):
    return 0xCCCC0000 | (value & 0xFFFF)


def make(case, side, pe, addrs, ctx, seeds=None, args=(), blocks=()):
    """(machine, {block name: address}) with `this` filled and seeded.

    seeds   {member: bytes}, placed at each side's own member offset
    args    [(name, int | bytes)]; an int is pushed by value, bytes become a
            block passed by reference (its writes are compared)
    blocks  [(name, size)] extra memory, at equal addresses on both sides
    """
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(case['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    addr = {name: blk_alloc(n) for name, n in blocks}
    specs, data = [], {}
    for name, value in args:
        by_ref = isinstance(value, bytes)
        data[name] = value if by_ref else struct.pack('<I', value & 0xFFFFFFFF)
        addr[name] = blk_alloc(len(data[name]))
        specs.append((name, addr[name], len(data[name]), 'ref' if by_ref else 'val'))
    m = Machine(side, pe, addrs[side], case['convention'], this, size, specs)
    m.uc.mem_write(this, bytes([FILL]) * size)
    off = (ctx['off'] or {}).get(side, {})
    for member, value in (seeds or {}).items():
        m.set_this(member if isinstance(member, int) else off[member], value)
    m.this_init = bytes(m.uc.mem_read(this, size))
    for name, value in data.items():
        m.set_arg(name, 0, value)
        m.block_init[name] = value
    return m, addr


def poke(m, addr, *dwords):
    m.uc.mem_write(addr, struct.pack('<%dI' % len(dwords),
                                     *[d & 0xFFFFFFFF for d in dwords]))


def stub(m, name, addr, conv, nargs, ret=0, masks=None, pop=None):
    """A compared callee: name, `this` and arguments go into the call stream."""
    m.add_stub({'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
                'nargs': nargs,
                'pop': (0 if conv == 'cdecl' else 4 * nargs) if pop is None else pop,
                'default': {'ret': ret},
                **({'arg_masks': masks} if masks else {})})


def game_chain(side, m, addrs, ctx, chitin, game):
    """g_pBaldurChitin -> chitin -> m_pObjectGame (exe +0x1C54)."""
    import layout
    at = (0x1C54 if side == 'orig' else
          layout.our_offsets(ctx['pdb'], 'CBaldurChitin')['m_pObjectGame'][0])
    poke(m, addrs['chitin_' + side], chitin)
    poke(m, chitin + at, game)


def decoded_stub(m, name, addr, conv, kinds, ret=0, writes=(), kind='code'):
    """A compared callee whose arguments are recorded by content.

    kinds, one per argument (a thiscall's receiver first):
      'p' pointer, by identity     'i' dword    'b' BYTE    'w' WORD
      's' C string                 '-' not compared
      'pt' CPoint&                 'rc' CRect&  ('xN': N raw bytes behind it)
    writes  [(argument index, bytes)] the callee's output arguments
    """
    nargs = len(kinds) - (conv == 'thiscall')

    def show(mm, k, a):
        if k in 'ps':
            return mm._norm(a) if k == 'p' else mm._cstr_at(a)
        if k in 'ibw':
            return '%#x' % (a & {'i': 0xFFFFFFFF, 'b': 0xFF, 'w': 0xFFFF}[k])
        n = {'pt': 8, 'rc': 16}.get(k) or int(k[1:])
        raw = bytes(mm.uc.mem_read(a, n))
        return (str(struct.unpack('<%di' % (n // 4), raw)) if k in ('pt', 'rc')
                else raw.hex())

    def action(mm, raw):
        out = [show(mm, k, a) for k, a in zip(kinds, raw) if k != '-']
        for i, data in writes:
            mm.uc.mem_write(raw[i], data)
        return (ret(mm, raw) if callable(ret) else ret), out
    m.add_stub({'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
                'nargs': nargs, 'pop': 0 if conv == 'cdecl' else 4 * nargs,
                'action': action})
