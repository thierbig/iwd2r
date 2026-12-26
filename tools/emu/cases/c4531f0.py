"""0x4531F0 CMessageEndGame::CMessageEndGame(int, int, LONG, LONG).

exe 0x4531F0: SEH prologue; base vptr 0x847B40 early; [edi+8]=caller
(arg3), [edi+4]=target (arg4); INLINED CAIAction() default-init --
word [esi]=word ds:0x847784 (NO_ACTION, m_actionID @EndGame+0x14), three
CAIObjectType 11-arg default-ctor calls 0x40AE80 at receivers
+0x16/+0x52/+0x8E (pushes eight 0s, -1, 0, 0; ret 0x2C), zero stores at
+0xCA/+0xCE/+0xD2 (specificIDs), inline CString default-ctor pch stores
[+0xD6]/[+0xDA] from ds:0x8C1758 (pchEmpty), two CString::operator=
(LPCTSTR) calls 0x7FCD57 pushing 0x8C5CF8 ("" literal), [+0xE6]=0
(m_internalFlags); derived stores arg1->+0xC, arg2->+0x10; derived vptr
0x848870; ret 0x10.  exe does NOT write m_dest (+0xDE..+0xE5).

ours ??0CMessageEndGame@@QAE@HHHH@Z (CMessage.cpp:28942) runs REAL and
calls its real base ??0CMessage@@QAE@HH@Z (vptr + caller/target stores)
and real ??0CAIAction@@QAE@XZ (0x46a980, which itself makes the three
aio calls, the two operator= calls, and the actionID/specificID/flags
stores) -- both unstubbed so real code runs and no call records are
produced for them (exe inlines both).  ours' real default CString ctor
stores the compat Empty() singleton VA, vptr_norm-normalized like exe's
inline pchEmpty store.

Stubbed per side (deliberately, both sides symmetrical):
- CAIObjectType 11-arg default-args ctor: action-less -- receivers stay
  0xAA on both sides; what is compared is the calls lane: receiver plus
  the 11 pushed default args (BYTE args compared at the byte: both
  compilers push clean dwords here, but a byte param slot's upper bytes
  are unspecified under the ABI).
- CString::operator=(LPCTSTR): assign_ecx/deref=False -- real bodies are
  refcount dances over each side's own-image shared-empty data (exe
  literal 0x8C5CF8 / ours g_empty singleton), which vptr_norm normalizes
  per side.

Zero-prefill over m_dest (+0xDE..+0xE5): the exe leaves it untouched
(VC6 CPoint() default ctor is a no-op) while ours' compat CPoint()
writes x=0,y=0 -- with the region already 0 the final states agree.
"""

CASE = {
    'name': 'CMessageEndGame::CMessageEndGame',
    'short': 'CMessageEndGame ctor',
    'exe': 0x4531F0,
    'ours': ('map', '??0CMessageEndGame@@QAE@HHHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageEndGame',
    'this_size': 0xEA,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'aio_orig': 0x40AE80,
        'aio_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'oplit_orig': 0x7FCD57,
        'oplit_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    blocks = [(n, blk_alloc(4), 4, 'val')
              for n in ('a1', 'a2', 'caller', 'target')]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                blocks)
    # 0xAA prefill, m_dest zeroed (see module docstring).
    m.set_this(0, b'\xAA' * 0xDE + b'\x00' * 8 + b'\xAA' * 4)
    for n, _a, _s, _m in blocks:
        m.set_arg(n, 0, struct.pack('<I', inp[n] & 0xFFFFFFFF))

    m.add_stub({'name': 'CAIObjectType::ctor(defaults)', 'kind': 'code',
                'addr': addrs['aio_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 0x2C,
                'arg_masks': [None] + [0xFF] * 8 + [None, 0xFF, None]})
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': addrs['oplit_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'action': 'assign_ecx', 'deref': False})
    return m


SETS = {
    'default': dict(a1=1, a2=2, caller=3, target=4),
    'wide': dict(a1=-1, a2=0x12345678, caller=0x55AA, target=-2),
    'zero': dict(a1=0, a2=0, caller=0, target=0),
}
