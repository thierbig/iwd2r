"""0x4F61B0 CMessageSetTrigger::CMessageSetTrigger(const CAITrigger&, caller, target).

Exe (full disasm): SEH; caller -> +0x8, target -> +0x4; member ctor
CAITrigger::CAITrigger(0,0) 0x420DC0 on this+0xC (arg1 = word [0x847d98]
= 0x0000 = NO_TRIGGER); derived vptr 0x847bb8; then the trigger copy
inlined field-for-field: word +0 <- src+0, dword +2 <- src+2,
CAIObjectType::Set 0x40B6E0 on m_trigger+6 <- src+6, dwords
+0x42/+0x46/+0x4A, CString op= 0x7FCD07 at +0x4E and +0x52; ret 0xC.

Ours (src/CMessage.cpp:19292): base ctor, m_trigger(NO_TRIGGER, 0)
(that is ??0CAITrigger@@QAE@FH@Z, NO_TRIGGER=0 = the exe's global word),
then m_trigger = trigger -- ??4CAITrigger@@QAEAAV0@ABV0@@Z, whose body
copies the SAME fields in the SAME order (m_triggerID, m_specificID,
m_triggerCause.Set, m_flags, m_specific2, m_specific3, m_string1,
m_string2).  So the copy runs REAL on both sides and converges.

Stubbed callees, shared-name NOT inline_ok (calls lane pins the shape):
- CAITrigger::ctor2 0x420DC0 / ??0CAITrigger@@QAE@FH@Z 1/1 -- stubbed
  symmetric: the exe ctor's own default writes (cause ctor 0x40AE80 with
  zero args, inline empty-pch from 0x8c1758) and ours' defaults are
  0x420DC0's row's obligation, not this call site's.
- CAIObjectType::Set 0x40B6E0 / ?Set@CAIObjectType@@QAEXABV1@@Z 1/1 --
  m_triggerCause bytes (+6..+0x41) not compared, seeded symmetric.
- CString::op= 0x7FCD07 / ??4CString@@QAEAAV0@ABV0@@Z 2/2 -- the CString
  pch slots stay at their symmetric seeds; no heap traffic.

Sets: plain / zero / extreme over the compared trigger fields (word id,
dword specific, flags, specific2/3) and caller/target.  Values stay
below 0x400000 or above our image end so vptr_norm never zaps one side.
"""

import struct

CASE = {
    'name': 'CMessageSetTrigger::CMessageSetTrigger',
    'short': 'SetTrigger ctor: member ctor + field-for-field trigger copy',
    'exe': 0x4F61B0,
    'ours': ('map', '??0CMessageSetTrigger@@QAE@ABVCAITrigger@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageSetTrigger',
    'this_size': 0x62,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'tctor_orig': 0x420DC0, 'tctor_ours': ('map', '??0CAITrigger@@QAE@FH@Z'),
        'set_orig': 0x40B6E0, 'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'opcs_orig': 0x7FCD07, 'opcs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    src = blk_alloc(0x56)
    cblk = blk_alloc(4)
    tblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('trigger', src, 4, 'ref'), ('caller', cblk, 4, 'val'),
                 ('target', tblk, 4, 'val')])
    m.uc.mem_write(cblk, struct.pack('<I', inp['caller'] & 0xFFFFFFFF))
    m.uc.mem_write(tblk, struct.pack('<I', inp['target'] & 0xFFFFFFFF))
    # src trigger: the fields the copy reads
    m.uc.mem_write(src + 0x00, struct.pack('<HI', inp['t_id'] & 0xFFFF, inp['t_spec'] & 0xFFFFFFFF))
    m.uc.mem_write(src + 0x42, struct.pack('<III', inp['t_flags'] & 0xFFFFFFFF,
                                           inp['t_s2'] & 0xFFFFFFFF, inp['t_s3'] & 0xFFFFFFFF))
    # stubbed-callee territory, seeded symmetric on both sides: the
    # m_triggerCause region (Set) and the CString pch slots (op=) must
    # stay untouched through the whole ctor.
    m.uc.mem_write(src + 0x06, struct.pack('<I', 0x1234))
    m.uc.mem_write(src + 0x4E, struct.pack('<II', 0x123456, 0x123456))
    m.uc.mem_write(this + 0x12, struct.pack('<I', 0x5678))
    m.uc.mem_write(this + 0x5A, struct.pack('<II', 0x123456, 0x123456))
    m.add_stub({'name': 'CAITrigger::ctor2',
                'addr': addrs['tctor_orig'] if side == 'orig' else addrs['tctor_ours'],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set',
                'addr': addrs['set_orig'] if side == 'orig' else addrs['set_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::op=cs',
                'addr': addrs['opcs_orig'] if side == 'orig' else addrs['opcs_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m


SETS = {
    'set1-plain':   dict(caller=0x13579BDF, target=0x2468ACE0,
                         t_id=0x1234, t_spec=0x00123456, t_flags=0x11111111,
                         t_s2=0x2468ACE0, t_s3=0x13579BDF),
    'set2-zero':    dict(caller=0, target=0,
                         t_id=0, t_spec=0, t_flags=0, t_s2=0, t_s3=0),
    'set3-extreme': dict(caller=0xFFFFFFFF, target=0x80000000,
                         t_id=0xFFFF, t_spec=0xFFFFFFFF, t_flags=0xFFFFFFFF,
                         t_s2=0x80000000, t_s3=0xFFFFFFFF),
}
