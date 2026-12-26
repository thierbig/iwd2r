"""0x425800 CBaldurChitin::SetCDSwitchStatus -- pure 7-arg forwarder to the
embedded CD-switch status dialog (docs/survey row: evidence kind new).

Exe listing (0x425800..0x42582E, 17 instrs): reads its 7 stack args
(BOOLEAN, BOOLEAN, BYTE, const CString&, BOOLEAN, BOOLEAN, BOOLEAN; the
caller's frame is popped by `ret 0x1C`), re-pushes them IN ORDER
(a7..a1 so the callee sees a1..a7 left-to-right), sets ecx = this+0x3970
(m_cSwitchingCDStatus, CBaldurChitin.h:191 exe-offset comment, confirmed
by the disasm) and tail-calls CSwitchCDStatus::Update 0x54D5A0 (thiscall,
callee pops 0x1C -- VC6 thiscall cleanup).  Ours (src/CBaldurChitin.cpp:1962)
is the same one-line forward.

Fixture: ONE stub on both sides at the real callee addresses
(`kind: code`, EIP hook at entry).  The whole observable behavior of the
forwarder is the callee call record: all 7 args compared at full dword
width (no declared-width masking: the machine pushes clean dwords, and
exe/ours forward the stack dwords verbatim, so a byte-truncating ours
would surface).  The RECEIVER LANE IS MASKED -- pre-existing upstream
drift, same doctrine as c4257b0 (m_cBaldurMessage 0x48AC vs exe 0x4888):
exe computes this+0x3970 while ours' PDB puts m_cSwitchingCDStatus at
this+0x3998 (exe-offset comment `/* 3970 */` is the exe layout, ours'
own compiled `add ecx` uses its own).  The a4 CString arrives by
reference: one 16-byte arg block planted per set.  The engine region
(this_size 0x3A00, symmetric markers planted at absolute offsets) is
compared whole -- the callee is stubbed, so any stray write lands as
DIFF.  vptr_norm zaps the engine vptr lane.
"""

import struct

EXE_MEMBER_OFF = 0x3970     # CBaldurChitin::m_cSwitchingCDStatus (exe layout)
EXE_UPDATE = 0x54D5A0       # CSwitchCDStatus::Update

CASE = {
    'name': 'CBaldurChitin::SetCDSwitchStatus',
    'short': 'BaldurChitin::SetCDSwitchStatus',
    'exe': 0x425800,
    'ours': ('map', '?SetCDSwitchStatus@CBaldurChitin@@UAEXEEEABVCString@@EEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x3A00,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'upd_orig': EXE_UPDATE,
        'upd_ours': ('map', '?Update@CSwitchCDStatus@@QAEXEEEABVCString@@EEE@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x3A00)
    cs = blk_alloc(16)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x3A00,
                [('a1', blk_alloc(4), 4, 'val'),
                 ('a2', blk_alloc(4), 4, 'val'),
                 ('a3', blk_alloc(4), 4, 'val'),
                 ('a4', cs, 16, 'ref'),
                 ('a5', blk_alloc(4), 4, 'val'),
                 ('a6', blk_alloc(4), 4, 'val'),
                 ('a7', blk_alloc(4), 4, 'val')])
    for nm, key in (('a1', 'a1'), ('a2', 'a2'), ('a3', 'a3'),
                    ('a5', 'a5'), ('a6', 'a6'), ('a7', 'a7')):
        m.set_arg(nm, 0, struct.pack('<I', inp[key] & 0xFFFFFFFF))
    m.set_arg('a4', 0, inp['cd'].ljust(16, b'\0')[:16])

    # symmetric absolute markers prove the region is untouched by the
    # forward path (the member slot itself stays zero: callee is stubbed)
    m.uc.mem_write(this + 0x100, struct.pack('<III', 0xA58001, 0xA58002, 0xA58003))  # lint: ok marker values, not addresses

    m.add_stub({'name': 'CSwitchCDStatus::Update', 'kind': 'code',
                'addr': addrs['upd_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1C,
                'arg_masks': [0] + [None] * 7,
                'default': {'ret': 0}})
    return m


SETS = {
    's01-typical': dict(a1=1, a2=0, a3=2, cd=b'D:\\CD2', a5=1, a6=0, a7=1),
    's02-all-zero': dict(a1=0, a2=0, a3=0, cd=b'', a5=0, a6=0, a7=0),
    's03-all-ones': dict(a1=1, a2=1, a3=0xFF, cd=b'D:\\', a5=1, a6=1, a7=1),
    's04-wide-flag': dict(a1=1, a2=1, a3=0x80, cd=b'X', a5=0, a6=1, a7=0),
}
