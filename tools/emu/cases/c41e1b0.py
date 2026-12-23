"""0x41E1B0 CAIAction::GetString1() const -> CString.

Two-liner const getter: esi = sret (entry+4), receiver for the copy is
this+0xC2 (m_string1), forwards &m_string1 with ECX = sret into the
CString copy ctor 0x7FC98F, then mov eax,esi; ret 4.  The exe also
zeroes a stack slot in the call-setup area (41E1BF) -- stack lane,
dropped.  Ours (0x46B520) is the same forwarding: lea eax,[ecx+0xC2];
mov ecx,[ebp+8]; push eax; call the copy ctor; mov eax,[ebp+8]; ret 4
(no sret pre-null -- also stack lane).

The copy ctor runs as a stub pair on both sides (same call count, so
it is compared, not inline_ok): action assign_ecx reads [arg0] (the
planted m_string1 pch dword) and stores it through ECX into the parked
sret slot -- SRET is a stack-region address, so the write drops from
the compared stream on both sides.  Return value: EAX = sret literal
on both sides -> STACK*.

Fixture: this blk 0xD6 with m_string1 (this+0xC2) planted per set;
sret slot parked at SRET=0x10030000.  Nothing else is dereferenced.

Expected verdict: EQUAL(state) per set -- no comparable writes (the
assign_ecx store lands in the dropped stack lane on both sides),
return STACK* on both sides.  Driven: planted marker dword, 0, ~0.
Not driven: exe SEH unwind (no fault injected), GetString2 (separate
case c452b90 -- same shape at this+0xC6).
"""

import struct

EXE_COPY = 0x7FC98F             # CString::CString(const CString&)

CASE = {
    'name': 'CAIAction::GetString1',
    'short': 'GetString1: copy-ctor m_string1 into the sret',
    'exe': 0x41E1B0,
    'ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',            # forwarded sret on both sides -> STACK*
    'extra': {
        'copy_orig': EXE_COPY,
        'copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
    },
}

SRET = 0x10030000               # parked returned-CString slot (stack region)

SETS = {
    'marker': dict(str=0x10020100),
    'zero': dict(str=0),
    'extreme': dict(str=0xFFFFFFFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xD6)
    sblk = blk_alloc(4)          # sret slot value = parked SRET address
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD6,
                [('sret', sblk, 4, 'val')])
    m.set_arg('sret', 0, struct.pack('<I', SRET))
    m.uc.mem_write(this + 0xC2, struct.pack('<I', inp['str']))

    m.add_stub({'name': 'CString::copy-ctor',
                'addr': addrs['copy_' + ('orig' if side == 'orig'
                                         else 'ours')],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action': 'assign_ecx',
                'ret': 'ecx'})
    return m
