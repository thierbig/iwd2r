"""0x792D10 CVidFont::~CVidFont -- differential emu case.

thiscall dtor, no stack args, returns void.  Exe body (annotate
0x792d10-0x792d3d): store the CVidFont vtable (0x85dd44) at [this]
(zapped by vptr_norm on both sides), then if HFONT [this+0x4da] != 0
call DeleteObject on it (IAT 0x84705c, stdcall) and zero the member
(0x792d2a, guarded -- only reached when it was non-NULL), then the
base dtor CVidCell::~CVidCell 0x7ad0f0 (its own row, c7ad0f0) with
ECX = this.  Ours src/CVidFont.cpp:34 is the same guarded seam; the
base dtor call is compiler-added.

Stub plan: DeleteObject as a gdi32 seam both sides (exe = IAT slot
literal, kind 'iat', stdcall pop 4; ours = the win32_stubs wrapper at
map ?DeleteObject@@YAHPAX@Z, cdecl pop 0 -- c793390's seam shape),
ret 1; CVidCell::~CVidCell stubbed both sides (thiscall 0/0) with
inline_ok in case a side inlines the base dtor.
"""

import struct

EXE_IAT_DELETEOBJECT = 0x84705C
EXE_CVIDCELL_DTOR = 0x7AD0F0

CASE = {
    'name': 'CVidFont::~CVidFont',
    'short': 'VidFont dtor: guarded DeleteObject + base dtor',
    'exe': 0x792D10,
    'ours': 'CVidFont::~CVidFont',
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x500,     # exe sizeof (c793050); ctx['our_end'] enlarges
    'members': ('m_hFont',),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'delobj_orig': EXE_IAT_DELETEOBJECT,
        'delobj_ours': ('map', '?DeleteObject@@YAHPAX@Z'),
        'dtor_orig': EXE_CVIDCELL_DTOR,
        'dtor_ours': ('map', 'CVidCell::~CVidCell'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    m.set_this(off['m_hFont'], struct.pack('<I', inp['hfont']))
    # neighbouring bytes: prove nothing else of the object is read
    m.uc.mem_write(this + 0x4d0, struct.pack('<4I', 0x11111111,
                                             0x22222222, 0x33333333,
                                             0x44444444))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 1}}
        d.update(kw)
        m.add_stub(d)

    if side == 'orig':
        stub('DeleteObject', addrs['delobj_orig'], 'stdcall', 1, 4,
             kind='iat')
    else:
        stub('DeleteObject', addrs['delobj_ours'], 'cdecl', 1, 0)
    stub('CVidCell::~CVidCell', addrs['dtor_' + side], 'thiscall', 0, 0,
         inline_ok=True)
    return m


SETS = {
    # non-NULL font: DeleteObject(m_hFont), member zeroed, base dtor
    's1-hfont-set':   dict(hfont=0x0DE1),
    # NULL font: no DeleteObject at all, member stays 0, base dtor
    's2-hfont-null':  dict(hfont=0),
}
