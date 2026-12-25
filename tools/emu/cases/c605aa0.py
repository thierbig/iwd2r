"""CBaldurMessage::GetVersionControlShutdownServerString (exe 0x605AA0) -
CString thiscall(), the result slot is the one stack argument, ret 4.

Copy-constructs (0x7FC98F) the member at +0xEA into the result slot and
returns the slot.  CString runs on lib_model's working strings; the store into
the result is recorded by content and the two members hold different texts.
"""
import struct

import lib_model

CASE = {
    'name': 'CBaldurMessage::GetVersionControlShutdownServerString',
    'short': 'CBaldurMessage GetVersionControlShutdownServerString',
    'exe': 0x605AA0,
    'ours': ('map', '?GetVersionControlShutdownServerString@CBaldurMessage@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': ('m_sVersionControlShutdownClientString',
                'm_sVersionControlShutdownServerString'),
    'field_mapped': False,
    'extra': lib_model.extra('cstring'),
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    this, ret = blk_alloc(0xF8), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF8, [('result', ret, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    m.set_this(ctx['off'][side][CASE['members'][0]],
               struct.pack('<I', lib.new_chars(inp['client'])))
    m.set_this(ctx['off'][side][CASE['members'][1]],
               struct.pack('<I', lib.new_chars(inp['server'])))
    return m


SETS = {
    'version': dict(server=b'v2.1.0615', client=b'v2.0.1003'),
    'empty-server': dict(server=b'', client=b'30'),
    'empty-client': dict(server=b'24', client=b''),
}
