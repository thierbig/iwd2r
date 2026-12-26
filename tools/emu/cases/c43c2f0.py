"""CBaldurMessage::SetVersionControlShutdownServerString (exe 0x43C2F0) -
void thiscall(CString sValue), the CString by value, ret 4.

CString::operator= (0x7FCD07) of the argument into +0xEA, then the callee
destroys its by-value argument (0x7FCC1A).  CString runs on lib_model's working
strings, which records the store by member offset and content; both sides must
also destroy the argument itself, once.
"""
import struct

import lib_model

CASE = {
    'name': 'CBaldurMessage::SetVersionControlShutdownServerString',
    'short': 'CBaldurMessage SetVersionControlShutdownServerString',
    'exe': 0x43C2F0,
    'ours': ('map', '?SetVersionControlShutdownServerString@CBaldurMessage@@QAEXVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': ('m_sVersionControlShutdownClientString',
                'm_sVersionControlShutdownServerString'),
    'field_mapped': False,
    'extra': lib_model.extra('cstring'),
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import ESP0, Machine, blk_alloc
    this, arg = blk_alloc(0xF8), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF8, [('sValue', arg, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    for name in CASE['members']:
        m.set_this(ctx['off'][side][name], struct.pack('<I', lib.new_chars(b'old')))
    m.set_arg('sValue', 0, struct.pack('<I', lib.new_chars(inp['text'])))
    m.add_stub({'name': '~CString', 'kind': 'code', 'addr': addrs['s_dtor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': lambda _m, r: (0, ['the argument' if r[0] == ESP0 - 4 else hex(r[0])])})
    return m


SETS = {
    'version': dict(text=b'v2.1.0615'),
    'empty': dict(text=b''),
    'number': dict(text=b'30'),
}
