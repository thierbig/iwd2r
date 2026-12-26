"""emu case 0x7B0AA0 CVidMosaic::CVidMosaic (ours ??0CVidMosaic@@QAE@XZ).

Default ctor, thiscall, no stack args, returns `this` in EAX on both
sides (exe 0x7B0B06 mov eax,esi / ours 0x83F371 mov eax,edi in the
shared listing; ILT-free).  CVidImage::CVidImage is stubbed under one
paired name on both sides (exe 0x7ACA60 / ours ??0CVidImage@@QAE@XZ,
ours reached through its ILT 0x83F332 call 0x416B2B whose thunk lands
in the map-named body): the first real run showed why it cannot run
REAL in the emu -- exe SetType 0x7BEF90 calls the real CRT operator
new 0x7FC95B (VC6 heap needs unmapped KERNEL32 imports, fault at
0x4A3A91 through the malloc chain, both sets), and even with operator
new bumped, SetType's 0x7BEFB4 `call [edx+0xdc]` is a virtual call on
the live [g_pChitin+0x3c4]+4 global (slot 87) that the zeroed-static
emu cannot serve -- the whole CVidImage subobject construction
(CVidPalette::CVidPalette 0x7BEEA0 on this+0x4 included) is shared
engine plumbing outside this row's reconstruction; the stub leaves the
palette bytes at this+0x4 zeroed on both sides identically.  The
ctor's own work runs REAL on both sides: the exe's inlined CResHelper
default construction -- CResRef::CResRef (0x78A960)
on this+0xA8 and CResRef::operator= (0x78AD40) against the pooled ""
literal (exe 0x8C5CF8 / ours 0xC434CB, byte 0 NUL on both), then the
clears bLoading this+0xA0 = 0, pRes this+0xA4 = 0, m_bDoubleSize
this+0xB0 = 0.  Ours' compiled ctor (shared-build listing verified)
makes the identical stores in the identical order: [this+0xA4]=0
pre-operator= (0x83F351), then +0xA0 (0x83F367), +0xA4 again
(0x83F373), +0xB0 (0x83F37D), and returns EAX=this; the only extra
ours-side traffic is the /GS security cookie (read [0xEAA600], single
__security_check_cookie call, frame-local stores) -- reads and stack
frame are outside the compared state and the unpaired real call is not
a compared stub, so no stub is needed for it.

SETS seed no member offsets: the only ours-side offsets involved are
WRITTEN by the compiled code itself, so nothing is pinned here (the
live-offsets rule).  set1 runs on a zeroed `this`; set2 pre-fills the
whole 0xB4-byte object with the 0xAB pattern first, so the case also
proves every field the ctor must establish is actually overwritten on
both sides (untouched bytes stay 0xAB identically).

Expected possible verdict shape: EQUAL(state) on the array fill if the
two compilers emit rep stosd vs a plain store loop (store ORDER differs
inside the watched `this` region while the final bytes are identical) --
the standing by-design note of the Task 124 CVidInf batch; cite it in
the evidence Notes if it appears.
"""

CASE = {
    'name': 'CVidMosaic::CVidMosaic',
    'short': 'CVidMosaic::ctor',
    'exe': 0x7B0AA0,
    'ours': ('map', '??0CVidMosaic@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CVidMosaic',
    'this_size': 0xB4,           # real sizeof (m_bDoubleSize ends at 0xB4)
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,          # neither side stores a vtable (checked both listings)
    'extra': {'ctor_orig': 0x7ACA60,          # CVidImage::CVidImage
              'ctor_ours': ('map', '??0CVidImage@@QAE@XZ')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO          # identical fixture addresses on both sides
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if inp.get('dirty'):
        m.uc.mem_write(this, b'\xab' * CASE['this_size'])
    # paired stub: exe CVidImage::CVidImage / ours ??0CVidImage@@QAE@XZ.
    # thiscall; the ctor is called with ecx = this and takes no stack
    # args on either side, so pop 0; void return (EAX left 0 -- the
    # caller never reads it before storing this+0xA0..0xB0).
    m.add_stub({'name': 'CVidImage::CVidImage', 'kind': 'code',
                'addr': addrs['ctor_orig'] if side == 'orig'
                else addrs['ctor_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    return m


SETS = {
    'set1-zeroed-this': dict(),
    'set2-dirty-this': dict(dirty=1),
}
