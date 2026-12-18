"""Emu case 0x5842C0 CLUAConsole::AddTextArg.

96-byte helper: CStringArray::SetAtGrow(field_24.GetSize(), sArg) then field_C++.
The exe calls the SetAtGrow thunk at 0x7FBB6A (inline_ok: ours inlines the whole
grow/assign path natively, so the call itself is not comparable). Compared
observables: the param-teardown dtor call, the field_C bump, and the final
state of the compared this-window.

REPR NOTE (updated for the CArray compat fix, compat/mfc_array.h): both
sides' CStringArray are now the exe's MFC layout {vptr @0x24, m_pData
@0x28, m_nSize @0x2C count, m_nMaxSize @0x30} -- the old ours-side
std::vector shape this case planted is gone.  The exe's SetAtGrow is the
stubbed inline_ok helper (writes nothing); ours runs the grow/assign
inline, so ours mutates m_nSize and the element while the exe does not.
Those tail bytes stay out of the compared window (this-window 0x2C) and
the element store lands in the exempt 'other' lane (c43a5c0/c42dcf0
"state compare skips it" precedent), while field_C (+0xC) and the arg
blob stay compared.  The this block is still allocated at its full 0x40
extent.
"""
import struct

CASE = {
    'name': 'c5842c0',
    'short': 'AddTextArg',
    'exe': 0x5842C0,
    'ours': 'CLUAConsole::AddTextArg',
    'convention': 'thiscall',
    'this_class': 'CLUAConsole',
    'this_size': 0x40,
    'members': ('field_C',),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'sag_exe': 0x7FBB6A,   # CStringArray::SetAtGrow (exe thunk)
        'dtor_exe': 0x7FCC1A,  # CString::~CString (exe thunk)
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        # ours' string layer allocates ONLY through the in-image NewBuffer
        # helper (compat mfc_string.obj) -- stubbing it keeps the ucrt
        # import thunks untouched (patching those desynced: prior-run
        # malloc-IAT attempt faulted inside an unwind funclet).
        'newbuf_ours': ('map', '?NewBuffer@@YAPADHH@Z'),
        # Assign's copy goes through the VCRUNTIME _memcpy import THUNK;
        # its IAT slot is unbound in the emu image, so the stub must sit
        # on the thunk entry itself (the prior run's fault: jmp [slot]
        # into an unrelated state_dump funclet).
        'memcpy_ours': ('map', '_memcpy'),
    },
}

SETS = {
    'set1-orc': dict(word=b'orc'),
    'set2-empty': dict(word=b''),
    'set3-long': dict(word=b'spider isle'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    scratch = blk_alloc(8)
    blob = blk_alloc(12 + 0x40 + 8)
    # ours' Assign always mallocs a new CStringData for non-empty sets; the
    # stub hands back a BLK block so those writes land in the state-invisible
    # 'other' lane (the exe's MFC operator= shares the nRefs==1 buffer -- no
    # alloc at all; allocation identity is not a compared observable).
    buf = blk_alloc(0x40)

    data = inp['word']
    # this-window 0x2C: the compared extent (see header -- the +0x2C array
    # repr tail is state-invisible: stub asymmetry); block itself is the
    # full 0x40.
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2C,
                [('sArg', blob + 12, 4, 'ref')])

    # CStringData blob: [ptr-12] = nRefs/len/alloc, chars, NUL, zero slack.
    m.uc.mem_write(blob, struct.pack('<iii', 1, len(data), 0x40)
                   + data + b'\0' * 0x48)
    # field_24 = CStringArray, now the exe's MFC shape on BOTH sides since
    # ours' CArray was laid out to match (compat/mfc_array.h): vptr @0x24,
    # m_pData @0x28, m_nSize @0x2C (a COUNT), m_nMaxSize @0x30.  Size 0,
    # capacity 1 -> ours' inlined SetAtGrow takes the no-realloc append
    # arm (m_nSize 0 < m_nMaxSize 1).
    m.uc.mem_write(this + 0x28, struct.pack('<III', scratch, 0, 1))

    if side == 'orig':
        m.add_stub({'name': 'sag', 'kind': 'code', 'addr': addrs['sag_exe'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                    'arg_masks': [None, None, 0],
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'dtor', 'kind': 'code', 'addr': addrs['dtor_exe'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'dtor', 'kind': 'code', 'addr': addrs['dtor_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'default': {'ret': 0}})
        # ours' non-empty Assign path: NewBuffer (in-image, cdecl
        # (int,int)->char*) hands back the preallocated blk buffer so the
        # copy lands in the state-invisible 'other' lane.  inline_ok keeps
        # ours' compared call stream at [dtor].
        m.add_stub({'name': 'newbuf', 'kind': 'code',
                    'addr': addrs['newbuf_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 8, 'arg_masks': [None, None],
                    'default': {'ret': buf}, 'inline_ok': True})
        m.add_stub({'name': 'xmemcpy', 'kind': 'code',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12,
                    'arg_masks': [None, None, None], 'action': 'copy',
                    'inline_ok': True})
    return m
