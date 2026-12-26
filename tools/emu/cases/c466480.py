"""0x466480 CAITrigger::operator=(const CAITrigger&) -> CAITrigger&
(ours ?Assign@... i.e. ??4CAITrigger@@QAEAAV0@ABV0@@Z; thiscall ret 4).

exe (annotate.py /tmp/task203w86/466480.txt): copies the id word
(+0) and specific id (+2) inline @0x466486-0x466494, `CAIObjectType::
Set(this+6, other+6)` @0x46649b (exe 0x40B6E0 direct), three flag
dwords +0x42/+0x46/+0x4a @0x4664a0-0x4664b6, then the two CString
operator= for m_string1/m_string2 (exe 0x7FCD07 direct @0x4664b9 /
@0x4664c5, receivers this+0x4e/+0x52) and returns this.  Ours
src/CAITrigger.cpp:147 is the same member order; all offsets are
static_assert-pinned equal in both images.

Fixture: two 0x56 blocks with a full planted image (c403fb0/c4041d0
_trig layout: id word, specific id, 0xAA filler across the 0x3C
cause, three flag dwords, sentinel string slots).  Set and the two
CString operator= are stubbed COMPARED on both sides (inert), so the
compared lanes are the 3-vs-3 call stream (receiver/arg tokens
this+6/+0x4e/+0x52 vs other+...), the 24 bytes of scalar copies in
the write lane, the untouched string slots in the final state, and
the returned this pointer.

Sets: copy between two distinct triggers, and self-assignment (the
arg block IS this -- receiver/arg tokens collapse identically on both
sides).
"""
import struct

CASE = {
    'name': 'CAITrigger::operator=',
    'short': 'CAITrigger::operator= scalars + Set + 2 CString op=',
    'exe': 0x466480,
    'ours': ('map', '??4CAITrigger@@QAEAAV0@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x56,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',
    'extra': {
        'set_orig': 0x40B6E0,        # exe CAIObjectType::Set(const&)
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'opeq_orig': 0x7FCD07,       # exe CString::operator=(const CString&)
        'opeq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    },
}


def _trig(t):
    return (struct.pack('<H', t['id'])
            + struct.pack('<i', t['spec'])
            + bytes([0xAA]) * 0x3C
            + struct.pack('<III', t['f1'], t['f2'], t['f3'])
            + struct.pack('<II', 0x11111111, 0x22222222))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    other = this if inp['self'] else blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('other', other, CASE['this_size'], 'ref')])
    m.uc.mem_write(this, _trig(inp['t']))
    if not inp['self']:
        m.uc.mem_write(other, _trig(inp['o']))
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['opeq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m


SETS = {
    'copy': dict(self=0,
                 t=dict(id=0x4000, spec=7, f1=1, f2=2, f3=3),
                 o=dict(id=0x40A8, spec=-2, f1=0x80000000, f2=0xFF,
                        f3=0x10000)),
    'self': dict(self=1,
                 t=dict(id=0x1234, spec=0x555, f1=0xF0F0F0F0, f2=9, f3=10),
                 o=dict(id=0, spec=0, f1=0, f2=0, f3=0)),
}
