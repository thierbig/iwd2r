"""Shared fixture of the small CRes* cases (c401150, c77e5f0, c78aa20, ...).

These functions read or write a handful of members and call at most one or two
others.  A case module declares what differs and calls build() below:

  CASE['stubs']  callees replaced on both sides: (name, key, stack args); the
                 addresses are CASE['extra'][key + '_orig' / '_ours'].  Each
                 call is compared with `this` and every argument.
  CASE['watch']  ((member, size), ...): read back by name on each side after
                 the run and compared, on top of the raw state of `this`.
  CASE['vtbl']   True: `this` must end up holding the class's own vtable,
                 extra vtbl_orig / vtbl_ours.
  CASE['dimm']   True: g_pChitin is planted so that its cDimm member, whose
                 offset differs, sits at one address on both sides.
  CASE['lock']   True: ours takes field_20 (a deliberate lock the exe lacks);
                 its critical section gets a scripted vtable, and every lock
                 must be given back.

A set holds:
  mem    {member: value} of `this`; a value is an int or a pointer spec below
  blk    {block: {offset: (struct format, value)}} blocks the pointers name
  args   stack arguments, in order
  ret    {stub: value to return}
  then   {stub: {member: value}} members the stubbed callee stores
A pointer spec is '@block', ('@block', offset) or '@this'; an argument may also be
('*', bytes), a pointer to those bytes, compared after the run, or ('s', bytes), a
CString holding them (one pointer to the text in both builds).  The blocks are
compared after the run too.

Member offsets come from the headers' comments (exe) and the build PDB (ours).  `this` starts filled with 0xA5, so a store that is
missing or too wide shows up in the watched members.
"""
import struct
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / 'src'
THIS_SIZE = 0x90
FILL = 0xA5


def build(case, side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    import layout

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pdb = Path(pe.path).with_suffix('.pdb')
    cls = case['this_class']
    offs = ctx['off'][side] if cls else {}
    size = layout.exe_members_dir(cls, SRC) if cls else {}
    room = max(THIS_SIZE, case['this_size'] + 0x20)
    this = blk_alloc(room)
    blocks = {name: blk_alloc(0x100) for name in sorted(inp.get('blk', {}))}

    def val(v):
        if v == '@this':
            return this
        if isinstance(v, str):
            return blocks[v[1:]]
        if isinstance(v, tuple):
            return blocks[v[0][1:]] + v[1]
        return v & 0xFFFFFFFF

    args, planted = [], []
    for i, a in enumerate(inp.get('args', ())):
        cell = blk_alloc(16)
        if isinstance(a, tuple) and a[0] == '*':
            planted.append((cell, a[1]))
            args.append((f'arg{i}', cell, len(a[1]), 'ref'))
        elif isinstance(a, tuple) and a[0] == 's':
            text = blk_alloc(16 + len(a[1])) + 12
            planted.append((text - 12, pack('<3i', 1, len(a[1]), len(a[1])) + a[1] + b'\0'))
            planted.append((cell, pack('<I', text)))
            args.append((f'arg{i}', cell, 4, 'ref'))
        else:
            planted.append((cell, pack('<I', val(a))))
            args.append((f'arg{i}', cell, 4, 'val'))
    m = Machine(side, pe, addrs[side], case['convention'], this, case['this_size'], args)
    for cell, data in planted:
        m.uc.mem_write(cell, data)
    m.uc.mem_write(this, inp.get('raw', bytes([FILL]) * room))
    for name, cells in inp.get('blk', {}).items():
        for off, (fmt, v) in cells.items():
            m.uc.mem_write(blocks[name] + off, pack('<' + fmt, val(v)))

    def plant(member, v):
        n = size[member][1]
        m.uc.mem_write(this + offs[member], pack('<I', val(v))[:n])

    for member, v in inp.get('mem', {}).items():
        plant(member, v)

    if case.get('dimm'):
        off = layout.our_offsets(pdb, 'CChitin')['cDimm'][0] if side == 'ours' else 0x542
        dimm = blk_alloc(16)
        m.uc.mem_write(addrs['gchitin_' + side], pack('<I', dimm - off))

    locks = []
    if case.get('lock') and side == 'ours':
        crit, enter, leave = blk_alloc(0x20), STUB_PAGE + 0x100, STUB_PAGE + 0x120
        for slot, addr in ((4, enter), (8, leave), (0xC, enter), (0x14, leave)):
            m.uc.mem_write(crit + slot, pack('<I', addr))
        m.uc.mem_write(this + offs['field_20'], pack('<I', crit))
        for name, addr, n, step in (('Lock', enter, 1, 1), ('Unlock', leave, 0, -1)):
            m.add_stub({'name': name, 'kind': 'code', 'addr': addr, 'conv': 'thiscall',
                        'nargs': n, 'pop': 4 * n,
                        'action': lambda _m, a, step=step: (locks.append(step) or 1, None)})

    for name, key, nargs in case.get('stubs', ()):
        def action(mach, raw, name=name):
            for member, v in inp.get('then', {}).get(name, {}).items():
                plant(member, v)
            rec = [mach._norm(v) for v in raw]
            if case.get('dimm') and raw[0] == dimm:
                rec[0] = 'cDimm'
            return val(inp.get('ret', {}).get(name, 0)), rec

        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action})

    def end():
        out = [f'locks left {sum(locks)}']
        for member, n in case.get('watch', ()):
            data = bytes(m.uc.mem_read(this + offs[member], n))
            out.append(f'{member}={m._norm(struct.unpack("<I", data)[0]) if n == 4 else data.hex()}')
        out += [f'{name}={bytes(m.uc.mem_read(blocks[name], 0x100)).hex()}' for name in blocks]
        if case.get('vtbl'):
            got = struct.unpack('<I', m.uc.mem_read(this, 4))[0]
            out.append('own vtable' if got == addrs['vtbl_' + side] else f'vtable {got:#x}')
        return ['after', out]

    m.at_end.append(end)
    return m
