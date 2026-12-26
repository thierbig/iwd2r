"""CASE 0x4F5830 CMessageInsertAction::CMessageInsertAction

CMessage* CMessageInsertAction::CMessageInsertAction(const CAIAction& action,
                                                     LONG caller, LONG target)

exe (0x4F5830) fully inlines the CAIAction work: member default-ctor
(3x CAIObjectType::CAIObjectType 0x40AE80 at 4f5880/4f5899/4f58b2 with the
11-arg all-defaults constant pushes, direct [0x8C1758] empty-CString stores,
zero stores for the POD fields) then `CString::operator=(const char*)`
0x7FCD57 x2 for the source-level `m_string1/2 = ""` (4f58f8/4f5904), the
final vtable, and the inlined copy: word + dword moves plus
CAIObjectType::Set 0x40B6E0 x3 (4f5937/4f5943/4f594f) and
CString::operator=(const CString&) 0x7FCD07 x2 (4f5991/4f59a3).

ours keeps `m_action = action;` under the deliberate `// NOTE: Uninline.`
(src/CMessage.cpp:15142), so ours calls the real out-of-line
CAIAction::CAIAction (src/CAIAction.cpp:133) and CAIAction::operator=
(src/CAIAction.cpp:318, 0x405090). Those are defined in CAIAction.cpp, so
no cross-TU inlining reaches the call site and their internals hit exactly
the exe's stub contracts: CAIObjectType default ctor + Set, CString
op=(const char*) for the `= ""` init and op=(const CString&) for the copy.
The call records therefore pair 1:1 (3 ctor + 2 op=CStr + 3 Set + 2
op=CString); the extra ours-only frames only move stores the exe inlines.

Not compared (documented residual asymmetry, both sides measured):
- vtable stores and the exe's [0x8C1758] empty-CString singleton stores
  have no ours twin / are image constants -> normalized by vptr_norm.
- ours' real CAIAction ctor writes NO_ACTION then operator= overwrites the
  word from the param, so the pre-copy value never reaches final state.
- CAIObjectType member bytes and the two CString pointers stay 0 on both
  sides: the Set / op= stubs write nothing, so those moves are not compared.

Fixture: param_1 is a const CAIAction& to a 0xD6 block (ours' CAIAction is
pack(2), sizeof pinned == 0xD6 by static_assert in src/CAIAction.h; the
offsets below are the exe's own read offsets from the evidence: word +0,
CAIObjectType blobs +2/+0x3E/+0x7A, m_specificID/2/3 +0xB6/+0xBA/+0xBE,
m_string1/2 +0xC2/+0xC6, m_dest +0xCA/+0xCE, m_internalFlags +0xD2).
this_size 0xE4 = CMessage base 0xC + 0xD6 rounded to the class's align 4.
"""
import struct

CASE = {
    'name': 'CMessageInsertAction::CMessageInsertAction',
    'short': 'ctor: exe inlines the CAIAction default-ctor + copy; ours runs the '
             'real out-of-line CAIAction ctor and operator= (NOTE: Uninline) whose '
             'internals stub identically',
    'exe': 0x4F5830,
    'ours': 'CMessageInsertAction::CMessageInsertAction',
    'convention': 'thiscall',
    'this_class': 'CMessageInsertAction',
    'this_size': 0xE4,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {
        'objctor_orig': 0x40AE80,   # exe CAIObjectType::CAIObjectType (11-arg)
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'set_orig': 0x40B6E0,       # exe CAIObjectType::Set
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'opcstr_orig': 0x7FCD57,    # exe CString::operator=(const char*)
        'opcstr_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'opcs_orig': 0x7FCD07,      # exe CString::operator=(const CString&)
        'opcs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    },
}

THIS_SIZE = 0xE4
ACTION_SIZE = 0xD6    # ours CAIAction, pack(2), pinned by static_assert

def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    act = blk_alloc(ACTION_SIZE)          # const CAIAction& param_1
    lits = {k: blk_alloc(4) for k in ('caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('action', act, ACTION_SIZE, 'ref'),
                 ('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    # Source CAIAction bytes. Only the scalar fields are copied for real (the
    # CAIObjectType and CString moves run inside stubs), so the blob / pointer
    # cells are inert and never dereferenced.
    body = bytearray(ACTION_SIZE)
    struct.pack_into('<H', body, 0x00, inp.get('actionID', 0) & 0xFFFF)
    for off in (0x02, 0x3E, 0x7A):
        body[off:off + 0x3C] = b'\xA5' * 0x3C
    struct.pack_into('<I', body, 0xB6, inp.get('specificID', 0) & 0xFFFFFFFF)
    struct.pack_into('<I', body, 0xBA, inp.get('specificID2', 0) & 0xFFFFFFFF)
    struct.pack_into('<I', body, 0xBE, inp.get('specificID3', 0) & 0xFFFFFFFF)
    struct.pack_into('<I', body, 0xC2, 0xC0FFEE01)
    struct.pack_into('<I', body, 0xC6, 0xC0FFEE02)
    struct.pack_into('<i', body, 0xCA, inp.get('destX', 0))
    struct.pack_into('<i', body, 0xCE, inp.get('destY', 0))
    struct.pack_into('<I', body, 0xD2, inp.get('internalFlags', 0) & 0xFFFFFFFF)
    m.uc.mem_write(act, bytes(body))
    for k in ('caller', 'target'):
        m.set_arg(k, 0, struct.pack('<I', inp.get(k, 0) & 0xFFFFFFFF))
    which = 'orig' if side == 'orig' else 'ours'
    def stub(name, addr, nargs, pop, inline=False, arg_cstr=None):
        spec = {'name': name, 'addr': addr, 'conv': 'thiscall',
                'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
                'inline_ok': inline}
        if arg_cstr is not None:
            spec['arg_cstr'] = arg_cstr
        m.add_stub(spec)
    stub('CAIObjectType::ctor', addrs['objctor_' + which], 11, 44, inline=True)
    stub('CAIObjectType::Set', addrs['set_' + which], 1, 4)
    # The `= ""` init pushes each image's own "" literal (exe 0x8c5cf8, ours
    # its own .rdata twin); record the pointed-to bytes so both sides yield
    # the same cstr token.
    stub('CString::op=CStr', addrs['opcstr_' + which], 1, 4,
         arg_cstr=[None, True])
    stub('CString::op=CString', addrs['opcs_' + which], 1, 4)
    return m

SETS = {
    'set1-basic': dict(actionID=0x2A, caller=7, target=42,
                       specificID=0x11111111, specificID2=0x22222222,
                       specificID3=0x33333333, destX=-64, destY=512,
                       internalFlags=0xCAFEBABE),
    'set2-zeros': dict(),
    'set3-extremes': dict(actionID=0xFFFF, caller=0xFFFFFFFF, target=0x80000000,
                          specificID=0xFFFFFFFF, specificID2=0x80000000,
                          specificID3=0x7FFFFFFF, destX=-2147483648, destY=-1,
                          internalFlags=0xFFFFFFFF),
    'set4-sentinel': dict(actionID=0x0B, caller=0x11223344, target=0x55667788,
                          specificID=0xA5A5A5A5, specificID2=0x5A5A5A5A,
                          specificID3=0xF0F0F0F0, destX=0x7FFFFFFF, destY=0x00000100,
                          internalFlags=0x13572468),
}
