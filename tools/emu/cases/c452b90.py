"""0x452B90 CAIAction::GetString2() const -> CString.

Byte-for-byte the GetString1 shape at this+0xC6 (m_string2): exe
esi = sret (entry+4), add ecx,0xC6; push ecx; mov ecx,esi; call the
CString copy ctor 0x7FC98F; mov eax,esi; ret 4.  Ours (0x46B550)
lea eax,[ecx+0xC6]; mov ecx,[ebp+8]; push eax; call the copy ctor;
mov eax,[ebp+8]; ret 4.

Copy ctor stub pair (same call count both sides -> compared):
assign_ecx reads the planted m_string2 pch dword and stores it through
ECX into the parked sret slot -- stack lane, dropped on both sides.
Return STACK* on both sides.

Fixture: this blk 0xD6 with m_string2 (this+0xC6) planted per set;
sret parked at SRET=0x10030000.

Expected verdict: EQUAL(state) per set -- no comparable writes, return
STACK*.  Driven: planted marker dword, 0, ~0.  Not driven: GetString1
(separate case c41e1b0), exe SEH unwind.
"""

import struct

EXE_COPY = 0x7FC98F             # CString::CString(const CString&)

CASE = {
    'name': 'CAIAction::GetString2',
    'short': 'GetString2: copy-ctor m_string2 into the sret',
    'exe': 0x452B90,
    'ours': ('map', '?GetString2@CAIAction@@QBE?AVCString@@XZ'),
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
    m.uc.mem_write(this + 0xC6, struct.pack('<I', inp['str']))

    m.add_stub({'name': 'CString::copy-ctor',
                'addr': addrs['copy_' + ('orig' if side == 'orig'
                                         else 'ours')],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action': 'assign_ecx',
                'ret': 'ecx'})
    return m
