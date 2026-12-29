"""One builder for the small member functions: getters, setters and forwarders.

A case that only reads or stores a member, answers a constant or hands its
arguments on needs a table, not a hand-written fixture.  Its CASE carries:

  objects  {name: class or None}: the objects the function reaches, 'this'
           first.  Each lies in a zone the framework does not compare, is
           filled with a byte pattern (a read of the wrong place shows) and is
           checked whole after the run.
  size     {name: bytes}, for an object other than the 0x5000 default.
  fields   {label: (object, exe offset, (our member path), bytes)}.  The exe
           offset is the listing's; ours comes from the build's PDB, plus any
           number in the path (bytes into an array member); no path means the
           same offset, in a block that is no class of ours.  An embedded
           object that is only a receiver has 0 bytes: it gives the name.
  vtables  {object: extra key} of the real vtable of each side (`key` and
           `key_ours`), so virtual calls dispatch and run for real.
  globals  {extra key: object} pointers to plant in the images.
  image    {label: (extra key, bytes)}: plain globals the function reads.
  args     [(name, kind)]: 'val' passes the input's number (or the address of
           an object given as '&name' or a field as '@label',
           or of characters given as bytes), 'string' a CString cell, 'dword' the
           address of a dword the callee may write, 'block' the address of a
           pointer it sets to a new block (the block's content is compared),
           'exe this' a `this` on the stack that only the exe's function takes.
  ret      'u32' | 'u16' | 'u8' | 'void' | 'addr' (an address, reported by the
           field or object it names) | 'cstr' (the characters) | 'string' (the
           text of the CString it points to).
  null_page  True maps page 0, so that a set with a NULL object gets past an
           assertion that is a stub here.
  callees  [(name, extra key, convention, [argument kinds])], kinds as in ret
           plus 'rect', 'point' and 'resref' for what one points at, 'gone' for an argument the callee ignores and 'out' for one it
           fills with the set's 'out' {callee: number, or bytes for a CString, or
           a tuple of dwords, or a list of those, one per call,
           or {argument index: any of those}, or a function of the raw arguments}.
           'exe only' is an argument that ours does not pass.
           Convention 'win32' is an import cell in the exe (stdcall) and a cdecl
           function in ours; 'crt' a function linked into the exe and an import
           cell (cdecl) in ours.  Convention 'virtual' has (object, slot) in place of
           the extra key: the object gets a vtable of stubs.  An argument kind
           may be a function (machine, at, value) -> what to show.
           A fifth item, 'quiet', leaves the call out of the stream (library
           plumbing); it answers its receiver.  'end' ends the run there
           (an assertion, which our compiler takes as not returning), and so
           does the name 'UtilAssert' without it.  'ours only' is a call the exe
           does not have (iwd2r's own); it is left out of the stream.
  lists    {label: (object, exe offset, (our member path))}: CPtrList members.  The
           set gives the elements; the links are planted, both builds' own list
           code runs, and the elements are read back at the end.
  messages {exe vtable: (class, {label: (exe offset, (our member path), bytes)})} of the
           objects the function allocates: operator new hands out memory that is
           not compared, and an argument of kind 'message' shows the object by
           class and by these members.
  static   {extra key: init key} CString statics: the program's own
           initialiser runs first, so the text is the image's, not the case's.

`default` holds what every set shares.

A set gives the fields and arguments by name (a CString member as bytes), an object's whole content as bytes
under the object's name (a table: it is then reported whole), 'ret' for what the
callees answer (a number, or {callee: number, a list with one per call, a
function of the arguments shown, or ('arg', i) for argument i itself, as a
function that returns an object does}) and 'ini' {(section, key): number} for GetPrivateProfileIntA.

The compared stream is: each callee with its receiver and arguments, then the
return value, every field's value, any byte changed outside the fields and
the argument cells.
"""
import functools
import struct

import lib_model

GPPI = {'gppi_orig': 0x847310, 'gppi_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z')}
WIDTH = {'u32': 0xFFFFFFFF, 'u16': 0xFFFF, 'u8': 0xFF}


@functools.lru_cache(None)
def pattern(size):
    return bytes((i * 37 + (i >> 8) * 5 + 11) & 0xFF for i in range(size))


@functools.lru_cache(None)
def member_at(pdb, cls, path):
    import layout                           # each call reads the layout cache from disk
    return layout.nested_offset(pdb, cls, path)


def builder(case):
    def build(side, inp, pe, addrs, ctx):
        return _build(case, side, inp, pe, addrs, ctx)
    return build


def _build(case, side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, ESP0, RET_MAGIC, STACK_LO, STACK_SZ, UC_X86_REG_EBP, UC_X86_REG_EIP,
                         UC_X86_REG_ESP, Machine, blk_alloc)
    u32 = lambda v: struct.pack('<I', v & 0xFFFFFFFF)
    at = lambda key: addrs.get(key if side == 'orig' else key + '_ours')

    inp = {**case.get('default', {}), **inp}
    BLK_PTR[0] = BLK_LO
    kinds = [(n, kind) for n, kind in case.get('args', ()) if kind != 'exe this' or side == 'orig']
    args = [(n, blk_alloc(4), 4, 'ref' if kind in ('string', 'dword', 'block') else 'val')
            for n, kind in kinds]
    m = Machine(side, pe, addrs[side], 'thiscall', lib_model.BIG_LO, 0, args)
    lib = lib_model.Lib(m, side, addrs)
    if case.get('null_page'):
        m.uc.mem_map(0, 0x1000)
    rd = lambda a, n: int.from_bytes(m.uc.mem_read(a, n), 'little') if n else 0

    base, size = {}, {}
    for name in case['objects']:
        size[name] = case.get('size', {}).get(name, 0x5000)
        base[name] = lib.big_block(size[name])
        m.uc.mem_write(base[name], pattern(size[name]))
    assert base['this'] == m.this_addr

    def ours_at(obj, path):
        names = tuple(p for p in path if isinstance(p, str))
        plus = sum(p for p in path if isinstance(p, int))
        # an object that is no class of ours has numbers only
        return plus + (member_at(ctx['pdb'], case['objects'][obj], names) if names else 0)

    where = {}
    for label, (obj, exe_off, path, width) in case.get('fields', {}).items():
        off = exe_off
        if side == 'ours' and path:         # no path: plain memory of the case's own
            off = ours_at(obj, path)
        assert off + width <= size[obj], label
        where[label] = (base[obj] + off, width)

    def value(v):
        if isinstance(v, str):      # '&object' or '@field'
            return base[v[1:]] if v[0] == '&' else where[v[1:]][0]
        return v

    for obj, key in case.get('vtables', {}).items():
        m.uc.mem_write(base[obj], u32(at(key)))
    slots = {}
    for _name, key, conv, *_rest in case.get('callees', ()):
        if conv == 'virtual' and key[0] not in slots:
            slots[key[0]] = lib.big_block(0x200)
            m.uc.mem_write(base[key[0]], u32(slots[key[0]]))
    if 'empty_orig' in addrs and side == 'orig':
        m.uc.mem_write(addrs['empty_orig'], u32(lib.empty))    # afxEmptyString, the inlined CString()
    for key, obj in case.get('globals', {}).items():
        m.uc.mem_write(at(key), u32(base[obj]))
    for label, (addr, width) in where.items():
        # a member the set leaves out holds the same bytes on both sides
        v = value(inp[label]) if label in inp else 0x5B3D1F00 + list(where).index(label)
        if isinstance(v, bytes):
            lib.put(addr, v)
        elif width:
            m.uc.mem_write(addr, (v & (1 << 8 * width) - 1).to_bytes(width, 'little'))
    for obj in base:
        if obj in inp:
            assert len(inp[obj]) == size[obj], obj
            m.uc.mem_write(base[obj], inp[obj])
    image = case.get('image') or {}
    if isinstance(image, list):
        # run.py's image-globals lane ([{name, orig, ours, size}]): those
        # statics are watched and compared by machine.run_case, nothing to
        # plant here.
        pass
    else:
        for label, (key, width) in image.items():
            m.uc.mem_write(at(key), (value(inp[label]) & (1 << 8 * width) - 1).to_bytes(width, 'little'))
    for name, cell, _s, mode in args:
        kind = dict(kinds)[name]
        if kind == 'string':
            lib.put(cell, inp[name].encode())
        elif kind == 'exe this':
            m.uc.mem_write(cell, u32(base['this']))
        elif isinstance(inp[name], bytes):
            m.uc.mem_write(cell, u32(lib.new_chars(inp[name])))
        else:
            m.uc.mem_write(cell, u32(value(inp[name])))
    cells = {cell: name for name, cell, _s, _m in args}

    def named(addr):
        """What an address points at, in words both sides share."""
        if not addr:
            return 'NULL'
        for label, (a, _w) in where.items():
            if a == addr:
                return label
        for obj, a in base.items():
            if a == addr:
                return obj
        if addr in lib.blocks:
            return 'new block %s' % lib.blocks[addr]
        if STACK_LO <= addr < STACK_LO + STACK_SZ:
            return 'a local'
        return cells.get(addr, 'unnamed %#x' % addr)

    def message(v):
        vt = rd(v, 4)
        for exe_vt, (cls, members) in case['messages'].items():
            if vt == (exe_vt if side == 'orig' else addrs['vt %s_ours' % cls]):
                return [cls] + [(label, named(x) if x in base.values() else x) for label, x in (
                    (label, rd(v + (off if side == 'orig' else member_at(ctx['pdb'], cls, path)), n))
                    for label, (off, path, n) in members.items())]
        return 'unknown vtable %#x' % vt

    def shown(kind, v):
        if callable(kind):
            return kind(m, at, v)
        if kind in WIDTH:
            return v & WIDTH[kind]
        if kind == 'addr':
            return named(v)
        if kind == 'cstr':
            return lib.chars(v)
        if kind == 'string':
            return lib.get(v)
        if kind == 'message':
            return message(v)
        if kind == 'resref':
            return bytes(m.uc.mem_read(v, 8)).split(b'\0')[0]
        if kind in ('rect', 'point'):
            return struct.unpack('<4i' if kind == 'rect' else '<2i',
                                 m.uc.mem_read(v, 16 if kind == 'rect' else 8)) if v else 'NULL'
        assert kind in ('gone', 'out'), kind
        return '-'

    times = {}

    def callee(name, key, conv, kinds, quiet=None):
        if quiet == 'ours only' and side == 'orig':
            return
        if name == 'UtilAssert' and quiet != 'end':     # the run ends there, on both sides
            m.add_stub({'name': name, 'kind': 'code', 'addr': at(key), 'conv': conv, 'nargs': 0,
                        'pop': 0, 'noreturn': True})
            return
        if side == 'ours':
            kinds = [k for k in kinds if k != 'exe only']
        iat = conv == 'virtual' or (conv, side) in (('win32', 'orig'), ('crt', 'ours'))
        conv = {'virtual': 'thiscall', 'win32': 'stdcall' if iat else 'cdecl', 'crt': 'cdecl'}.get(conv, conv)
        this = ['addr'] if conv == 'thiscall' else []

        def action(_m, raw):
            if quiet == 'ours only':
                return 0, None
            if quiet == 'quiet':
                return raw[0], None
            for i, (k, v) in enumerate(zip(this + kinds, raw)):
                if k == 'out' and name in inp.get('out', {}):
                    new = inp['out'][name]
                    if callable(new):
                        new = new(raw)
                    if isinstance(new, list):       # one per call
                        times[name] = times.get(name, -1) + 1
                        new = new[times[name]]
                    if isinstance(new, dict):
                        new = new[i - len(this)]
                    if isinstance(new, bytes):
                        lib.put(v, new)
                    elif isinstance(new, tuple):    # a RECT and the like
                        m.uc.mem_write(v, b''.join(map(u32, new)))
                    else:
                        m.uc.mem_write(v, u32(value(new)))
            seen = [shown(k, v) for k, v in zip(this + kinds, raw) if k != 'exe only']
            ret = inp.get('ret', 0)
            ret = ret.get(name, 0) if isinstance(ret, dict) else ret
            if isinstance(ret, list):               # one per call
                times[name, 0] = times.get((name, 0), -1) + 1
                ret = ret[times[name, 0]]
            if isinstance(ret, tuple):              # ('arg', i): the argument itself, a returned object
                ret = raw[len(this) + ret[1]]
            return value(ret(seen) if callable(ret) else ret) & 0xFFFFFFFF, seen
        addr = slots[key[0]] + key[1] if isinstance(key, tuple) else at(key)
        m.add_stub({'name': name, 'kind': 'iat' if iat else 'code', 'addr': addr, 'conv': conv,
                    'noreturn': quiet == 'end', 'arg_masks': [0] * len(kinds),
                    'nargs': len(kinds), 'pop': 0 if conv == 'cdecl' else 4 * len(kinds),
                    'action': action})

    for spec in case.get('callees', ()):
        callee(*spec)

    if 'gppi_' + side in addrs:
        def gppi(_m, a):
            sect, key = lib.chars(a[0]).decode(), lib.chars(a[1]).decode()
            return inp['ini'].get((sect, key), a[2]), [sect, key, a[2], lib.chars(a[3])]
        m.add_stub({'name': 'GetPrivateProfileIntA', 'kind': 'iat' if side == 'orig' else 'code',
                    'addr': addrs['gppi_' + side], 'conv': 'stdcall' if side == 'orig' else 'cdecl',
                    'nargs': 4, 'pop': 16 if side == 'orig' else 0, 'action': gppi})

    if case.get('messages'):
        m.add_stub({'name': 'new', 'kind': 'code', 'addr': at('new'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': lambda _m, a: (lib.big_block(a[0]), None)})

    lists = {}
    for label, (obj, exe_off, path) in case.get('lists', {}).items():
        lists[label] = at_ = base[obj] + (exe_off if side == 'orig' else ours_at(obj, path))
        nodes = [lib.big_block(12) for _ in inp[label]]
        for i, (node, v) in enumerate(zip(nodes, inp[label])):
            m.uc.mem_write(node, u32((nodes + [0])[i + 1]) + u32(([0] + nodes)[i]) + u32(value(v)))
        m.uc.mem_write(at_ + 4, u32(nodes[0] if nodes else 0) + u32(nodes[-1] if nodes else 0)
                       + u32(len(nodes)) + u32(0) + u32(0) + u32(10))
    if lists:
        # node memory: the exe's CPlex::Create(head, count, size), ours operator new
        def plex(_m, a):
            block = lib.big_block(4 + a[1] * a[2])
            m.uc.mem_write(block, u32(rd(a[0], 4)))
            m.uc.mem_write(a[0], u32(block))
            return block, None
        if side == 'orig':
            m.add_stub({'name': 'plex', 'kind': 'code', 'addr': 0x7FB7A8, 'conv': 'stdcall', 'nargs': 3,
                        'pop': 12, 'action': plex})
        else:
            for key, act in (('??2@YAPAXI@Z', lambda _m, a: (lib.big_block(12), None)
                              if a[0] == 12 else lib.m_new(_m, a)),
                             ('??3@YAXPAXI@Z', lambda _m, a: (0, None) if a[0] >= lib_model.BIG_LO
                              else lib.m_delete(_m, a))):
                m.add_stub({'name': 'm_new' if 'YAPAX' in key else 'm_delete', 'kind': 'code',
                            'addr': at('node ' + key), 'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': act})

    def elements(addr):
        """The list's elements, its links and its count checked."""
        out, prev, node = [], 0, rd(addr + 4, 4)
        while node and len(out) < 100:
            assert rd(node + 4, 4) == prev, 'back link'
            v = rd(node + 8, 4)
            out.append(named(v) if v in base.values() else v)
            prev, node = node, rd(node, 4)
        return out, rd(addr + 8, 4) == prev, rd(addr + 12, 4)

    for key, init in case.get('static', {}).items():
        # `atexit` only registers the destructor
        m.add_stub({'name': 'atexit', 'kind': 'code', 'addr': at('atexit'), 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': lambda _m, _a: (0, None)})
        m.entry_esp = ESP0 - 4
        m.uc.mem_write(ESP0 - 4, u32(RET_MAGIC))
        m.uc.reg_write(UC_X86_REG_ESP, ESP0 - 4)
        m.uc.reg_write(UC_X86_REG_EBP, ESP0)
        m.uc.emu_start(at(init), RET_MAGIC, count=10000)
        assert m.uc.reg_read(UC_X86_REG_EIP) == RET_MAGIC, 'initialiser did not return'
        assert lib.get(at(key)), 'initialiser left the string empty'
    m.calls.clear()
    m.writes.clear()

    before = {o: bytes(m.uc.mem_read(base[o], size[o])) for o in base}

    def end():
        out = [('returns', shown(case['ret'], m.ret) if case['ret'] != 'void' else '-')]
        for label, (addr, width) in where.items():
            v = rd(addr, width)
            out.append((label, lib.get(addr) if isinstance(inp.get(label), bytes) else
                        named(v) if v in base.values() else v))
        out += [(label, elements(addr)) for label, addr in lists.items()]
        for obj, old in before.items():
            now = bytes(m.uc.mem_read(base[obj], size[obj]))
            if obj in inp:
                out.append((obj, now))
                continue
            if old == now:
                continue
            known = {a - base[obj] + i for a, w in list(where.values()) + [(a, 0x1C) for a in lists.values()]
                     for i in range(w)}
            out += [('%s+%#x' % (obj, i), now[i]) for i in range(len(old))
                    if old[i] != now[i] and i not in known]
        for name, cell, _s, mode in args:
            if mode == 'ref':
                kind, v = dict(kinds)[name], rd(cell, 4)
                out.append((name, lib.get(cell) if kind == 'string' else
                            v if kind == 'dword' or not v else
                            bytes(m.uc.mem_read(v, lib.sizes[v]))))
        return ['at the end', out]
    m.at_end.append(end)
    m.lib, m.objects = lib, base        # for a case that adds a stub of its own
    m.named, m.value = named, value
    return m
