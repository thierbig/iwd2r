"""A CNetworkWindow message queue for the cases of its queue functions
(0x7A2100, 0x7A2370, 0x7A2510, 0x7A2DE0, 0x7A3380).

plant() gives the window real list nodes, which both sides walk with their own
GetHead/GetNext/GetAt.  Taking an entry out differs in the two builds only below
the list: the exe returns the node to its CPlex pool, ours deletes it.  So the
exe's RemoveHead and RemoveAt are models that unlink the node for real, ours run
as compiled with the delete of a node left out of the record.  Which entries
went, and in what order, shows in the deletes of the entries and their data and
in the list fields, which are part of the compared final state.

Every entry is a tuple (from, to, payload-with-header, pad): `pad` bytes follow
the message in memory without counting in its size.
"""
import struct

import lib_model

SIZE = 0x88                          # sizeof(CNetworkWindow), asserted in src/CChitin.h
LIST = {'in': 0x2E, 'out': 0x4A}     # asserted in src/CNetwork.h
HEAD, TAIL, COUNT = 4, 8, 0xC        # CPtrList, exe 0x7FB239 and compat/mfc_list.h

EXTRA = {
    **lib_model.extra('cstring', 'mem', 'mem_ours', without=('s_format',)),
    'format_orig': 0x7FAEE8, 'format_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
    'chitin_orig': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'enter_orig': 0x8472CC, 'enter_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'leave_orig': 0x8472C8, 'leave_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'assert_orig': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    'mg_orig': 0x8FB9CC, 'mg_ours': ('map', '?MG@CNetwork@@2VCString@@B'),
    'jm_orig': 0x8FB9D0, 'jm_ours': ('map', '?JM@CNetwork@@2VCString@@B'),
    'jb_orig': 0x8FB9C8, 'jb_ours': ('map', '?JB@CNetwork@@2VCString@@B'),
}
REMOVERS = {'rmhead_orig': 0x7FBE77, 'rmat_orig': 0x7FB3E3}


def mg(body, flags=0):
    """A whole message: 12 bytes of header with "MG" at +10 and the compressed
    flag at +5, then the body."""
    return bytes([1, 2, 3, 4, 0x15, flags, 6, 7, 8, 9]) + b'MG' + body


def jm(count, body, flags=0):
    """The first fragment of a message in `count` pieces: "JM", the count and
    this fragment's length, both big-endian, then the body."""
    return bytes([0x81, 2, 3, 4, 0x25, flags, 6, 7, 8, 9]) + b'JM' \
        + struct.pack('>HH', count & 0xFFFF, len(body)) + body


def jb(body, flags=0):
    """A later fragment."""
    return bytes([0x91, 2, 3, 4, 0x35, flags, 6, 7, 8, 9]) + b'JB' + body


def _format(lib):
    def action(m, a):
        fmt, args, out = lib.chars(a[1]).decode(), 2, ''
        parts = fmt.split('%')
        out = parts[0]
        for part in parts[1:]:
            value = lib.u32(m.uc.reg_read(_esp()) + 4 + 4 * args)
            args += 1
            out += {'s': lambda v: lib.chars(v).decode(),
                    'd': lambda v: str(struct.unpack('<i', struct.pack('<I', v))[0]),
                    'x': lambda v: f'{v:x}'}[part[0]](value) + part[1:]
        lib.put(a[0], out.encode())
        return 0, None
    return action


def _esp():
    from unicorn.x86_const import UC_X86_REG_ESP
    return UC_X86_REG_ESP


def plant(m, side, addrs, this, queue, which='in', extend=0):
    """Lay `queue` out in the window's incoming or outgoing list and hook the
    callees.  `extend` adds that many nodes holding the last entry again, for long
    queues that are only counted.  Returns the lib_model.Lib."""
    from machine import blk_alloc
    pack = struct.pack
    lib = lib_model.Lib(m, side, addrs)
    chitin = lib.big_block(0x2000)
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    for name in ('mg', 'jm', 'jb'):
        m.uc.mem_write(addrs[f'{name}_{side}'], pack('<I', lib.new_chars(name.upper().encode())))

    # The window's numbers, all different: the misorder report prints them.
    m.set_this(0, b'\x01')
    m.set_this(3, pack('<BHHHH', 5, 0x1111, 0x2222, 0x3333, 0x4444))
    m.set_this(0x6E, pack('<H', 0x5555))

    nodes = [blk_alloc(12) for _ in range(len(queue) + extend)]
    lib.quiet.update(nodes)
    for i, (sender, receiver, data, pad) in enumerate(queue):
        entry, buf = blk_alloc(0x10), blk_alloc(len(data) + max(len(pad), 0x20))
        m.uc.mem_write(buf, data + pad)
        m.uc.mem_write(entry, pack('<4I', sender, receiver, buf, len(data)))
        m.uc.mem_write(nodes[i], pack('<3I', nodes[i + 1] if i + 1 < len(nodes) else 0,
                                      nodes[i - 1] if i else 0, entry))
        lib.blocks[entry], lib.blocks[buf] = f'entry{i}', f'data{i}'
    for i in range(len(queue), len(nodes)):
        m.uc.mem_write(nodes[i], pack('<3I', nodes[i + 1] if i + 1 < len(nodes) else 0,
                                      nodes[i - 1], entry))
    base = LIST[which]
    if nodes:
        m.set_this(base + HEAD, pack('<3I', nodes[0], nodes[-1], len(nodes)))

    def store(addr, value):
        m.uc.mem_write(addr, pack('<I', value))
        m._rec_write(addr, 4, value)

    def unlink(lst, node):
        nxt, prev, data = struct.unpack('<3I', m.uc.mem_read(node, 12))
        store(prev if prev else lst + HEAD, nxt)
        store(nxt + 4 if nxt else lst + TAIL, prev)
        store(lst + COUNT, lib.u32(lst + COUNT) - 1)
        return data

    for name, nargs, action in (
            ('rmhead', 0, lambda _m, a: (unlink(a[0], lib.u32(a[0] + HEAD)), None)),
            ('rmat', 1, lambda _m, a: (unlink(a[0], a[1]), None))):
        if name + '_' + side in addrs:
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{name}_{side}'],
                        'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action})

    # The exe calls the import cell; ours goes through its platform wrapper.
    for name in ('enter', 'leave'):
        ours = side == 'ours'
        m.add_stub({'name': name, 'kind': 'code' if ours else 'iat', 'addr': addrs[f'{name}_{side}'],
                    'conv': 'cdecl' if ours else 'stdcall', 'nargs': 1, 'pop': 0 if ours else 4,
                    'action': lambda _m, a: (0, [hex(a[0] - chitin)])})
    m.add_stub({'name': 'Format', 'kind': 'code', 'addr': addrs['format_' + side],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'action': _format(lib)})

    # UtilAssert does not return.  The report text is compared; the line
    # number and the file name are the source's own.
    def report(mach, a):
        mach.calls.append(['report', [lib.chars(a[3])], None, False])
        mach.terminated = ('UtilAssert', [lib.chars(a[3]).decode()])
        mach.uc.emu_stop()
        return 0, [lib.chars(a[2])]
    m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'action': report})
    return lib


def remover(side, inp, pe, addrs, case, leading):
    """The machine for RemoveFromIncomingQueue[Specific]: `leading` byte
    arguments, then the four results by reference, compared as blocks."""
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(SIZE)
    args = [(n, blk_alloc(4), 4, 'val') for n in leading]
    outs = [(n, blk_alloc(4), 4, 'ref') for n in ('from', 'to', 'size', 'compressed')]
    m = Machine(side, pe, addrs[side], case['convention'], this, SIZE, args + outs)
    for name in leading:
        m.set_arg(name, 0, bytes([inp.get(name, 0)]) + b'\xCC\xCC\xCC')
    for name, *_ in outs:                # unset results must stay unset
        m.set_arg(name, 0, b'\xEE\xEE\xEE\xEE')
    plant(m, side, addrs, this, inp['queue'])
    return m
