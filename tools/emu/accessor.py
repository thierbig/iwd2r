"""Shared fixture for the one-line member functions: getters, setters,
constant returns and plain forwards (cases c40caf0, c45b600, c4530f0, ...).

The receiver is filled with seeded noise and only the members a case names are
planted, so reading or writing any other member gives another value.  Offsets
come from ctx['off'] (the exe's from the header offset comments, ours from the
build PDB): a header offset that disagrees with the exe's instruction is a
DIFF, because the exe side then reads noise.
"""
import random
import struct

# An object a case only hands around; never inside a compared block.
SENTINEL = 0x12000000 + 0x8000

FMT = {1: '<B', 2: '<H', 4: '<I'}


def noise(size, seed):
    return random.Random(seed).randbytes(size)


def machine(side, pe, addrs, size, args=(), seed=1, pad=0, conv='thiscall', sents=None):
    """A Machine with a noise-filled receiver of `size` bytes, `pad` bytes into
    the block area.  args: [(name, int pushed by value | bytes of a block whose
    address is pushed)]."""
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO + pad
    this = blk_alloc(size)
    blocks = [(n, blk_alloc(4 if isinstance(v, int) else len(v)),
               4 if isinstance(v, int) else len(v),
               'val' if isinstance(v, int) else 'ref') for n, v in args]
    m = Machine(side, pe, addrs[side], conv, this, size, blocks, sents)
    poke(m, this, noise(size, seed))
    for (_n, addr, _s, _mode), (_n2, v) in zip(blocks, args):
        poke(m, addr, struct.pack('<I', v & 0xFFFFFFFF) if isinstance(v, int) else v)
    return m


def poke(m, addr, data):
    """Write input bytes and make them part of the compared initial state."""
    m.uc.mem_write(addr, data)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    m.block_init = {n: bytes(m.uc.mem_read(a, s)) for n, a, s, _ in m.arg_blocks}


def show(m, off, value, width=4):
    """Set a member that is only read, at the offset of this side.  It is not
    put into the compared initial state: that would differ where the two
    layouts do.  A store by the function still counts."""
    m.uc.mem_write(m.this_addr + off, struct.pack(FMT[width], value & (1 << 8 * width) - 1))


def plant(m, off, value, width=4):
    poke(m, m.this_addr + off, struct.pack(FMT[width], value & (1 << 8 * width) - 1))


def peek(m, addr, width=4):
    return struct.unpack(FMT[width], m.uc.mem_read(addr, width))[0]


def size_of(case, ctx):
    """One size for both sides, large enough for the longer object."""
    return max(case['this_size'], ctx.get('our_end') or 0)


def getter(side, inp, pe, addrs, ctx, case, member, width=4):
    """return this->member; the verdict is EAX at the declared width."""
    m = machine(side, pe, addrs, size_of(case, ctx), seed=inp.get('seed', 1))
    show(m, ctx['off'][side][member], inp['value'], width)
    return m


def address_getter(side, inp, pe, addrs, ctx, case, member):
    """return &this->member.  Reported as the distance of EAX from that member
    (0 when right), so the case survives a layout where the offsets differ."""
    m = machine(side, pe, addrs, size_of(case, ctx), seed=inp['seed'], pad=inp['pad'])
    off = ctx['off'][side][member]
    m.at_end.append(lambda: (f'EAX - &{member}', [m.ret - m.this_addr - off]))
    return m


def setter(side, inp, pe, addrs, ctx, case, member, width=4):
    """this->member = argument.  The argument is pushed as a whole dword, so a
    narrow parameter arrives with rubbish above it.  The whole receiver is
    compared, and the member itself is read back by name."""
    m = machine(side, pe, addrs, size_of(case, ctx), args=[('value', inp['value'])])
    off = ctx['off'][side][member]
    m.at_end.append(lambda: (member, [peek(m, m.this_addr + off, width)]))
    return m


def constant(side, inp, pe, addrs, ctx, case, args=0):
    """A body that reads nothing: same answer whatever the receiver holds."""
    rnd = random.Random(inp['seed'] + 1000)
    return machine(side, pe, addrs, size_of(case, ctx), seed=inp['seed'],
                   args=[(f'a{i}', rnd.getrandbits(32)) for i in range(args)])


def stub(m, name, addr, conv='thiscall', nargs=0, ret=0, masks=None, cdecl_pop=0, **kw):
    """A recorded callee: its name, receiver and arguments are compared."""
    spec = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv, 'nargs': nargs,
            'pop': cdecl_pop if conv == 'cdecl' else 4 * nargs, 'ret': ret}
    if masks:
        spec['arg_masks'] = masks
    spec.update(kw)
    m.add_stub(spec)


def vtable(m, slots):
    """A table of `slots` entries in the stub page, each its own address;
    returns (table address, [slot addresses])."""
    from machine import STUB_PAGE, blk_alloc
    code = [STUB_PAGE + 0x800 + 0x10 * i for i in range(slots)]
    table = blk_alloc(4 * slots)
    m.uc.mem_write(table, struct.pack(f'<{slots}I', *code))
    return table, code
