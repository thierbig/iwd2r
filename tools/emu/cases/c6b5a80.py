"""0x6B5A80 CGameAnimationTypeMonsterMulti::~CGameAnimationTypeMonsterMulti

Complete destructor (not the deleting thunk).  Exe 0x6B5A80-0x6B5B79:
SEH frame; stamp derived vtable 0x85B3BC; if m_g1VidCellBase (this+0x40a)
non-null: read the VC6 array cookie [ptr-4], call array_destruct 0x7E78DE
(ptr, 0xDA, count, CVidCell::~CVidCell 0x7AD0F0), then operator delete
0x7FC984(cookie_ptr = ptr-4); then the compiler member teardown in reverse
declaration order: CVidBitmap::~CVidBitmap 0x7B2DB0 on this+0x736, +0x67C,
+0x5C2, +0x508, +0x44E; CVidPalette::~CVidPalette 0x7BEEE0 on this+0x41E;
CString::~CString 0x7FCC1A on this+0x3FE; stamp base vtable 0x84EF8C; and
the inlined base tail array_destruct(this+0x42, 0xBA, 5,
CVidBitmap::~CVidBitmap); ret.

Ours ??1CGameAnimationTypeMonsterMulti@@UAE@XZ (0x518600 in the measured
build): same order (derived +2 member shift: base array at +0x40C, member
bitmaps +0x738/+0x67E/+0x5C4/+0x50A/+0x450, palette +0x420, CString
+0x400); delete[] compiles to MSVCRT __ehvec_dtor + sized operator delete[]
(??_V@YAXPAXI@Z); the base dtor is an out-of-line call
??1CGameAnimationType@@UAE@XZ whose body is the same 5-element
CVidBitmap array_destruct + base vptr stamp.

Fixture: this size max(0x820, PDB end); the array block is a 4-byte cookie
(count) followed by count CVidCell slots of 0xDA bytes; the pointer planted
is block+4.  Array machinery runs REAL on both sides (exe 0x7E78DE, ours
__ehvec_dtor); the element destructor is a map-resolved stub, unmasked so
the reverse element addresses and stride 0xDA are compared (c634390
precedent).  Member destructor stubs use arg_masks [0] for the drifted
embedded offsets (c5356c0/c52b030 rule).  operator delete[] is 'free' and
NOT inline_ok on either side (exe 0x7FC984, ours sized/unsized ??_V forms).
vptr_norm zaps the two vtable stamps.  Returns 'void'.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterMulti::~CGameAnimationTypeMonsterMulti',
    'short': 'Multi::dtor',
    'exe': 0x6B5A80,
    'ours': '??1CGameAnimationTypeMonsterMulti@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterMulti',
    'this_size': 0x820,
    'members': ('m_g1VidCellBase',),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'vid_orig': 0x7AD0F0,
        'vid_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'bmp_orig': 0x7B2DB0,
        'bmp_ours': ('map', '??1CVidBitmap@@QAE@XZ'),
        'pal_orig': 0x7BEEE0,
        'pal_ours': ('map', '??1CVidPalette@@QAE@XZ'),
        'str_orig': 0x7FCC1A,
        'str_ours': ('map', '??1CString@@QAE@XZ'),
        'del_orig': 0x7FC984,
        'del_sized_ours': ('map', '??_V@YAXPAXI@Z'),
        'del_ours': ('map', '??_V@YAXPAX@Z'),
    },
    'returns': 'void',
}

CVCELL = 0xDA


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    n = inp.get('cells', 0)
    if inp.get('ptr', True):
        blk = blk_alloc(4 + n * CVCELL)
        if n:
            m.uc.mem_write(blk, struct.pack('<I', n))
        m.set_this(off['m_g1VidCellBase'], struct.pack('<I', blk + 4))
    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                'addr': addrs['vid_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CVidBitmap::~CVidBitmap', 'kind': 'code',
                'addr': addrs['bmp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CVidPalette::~CVidPalette', 'kind': 'code',
                'addr': addrs['pal_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['str_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    dels = [addrs['del_' + side]] if side == 'orig' else \
        [addrs['del_sized_ours'], addrs['del_ours']]
    for a in dels:
        m.add_stub({'name': 'operator delete[]', 'kind': 'code', 'addr': a,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'free'})
    return m


SETS = {
    'null-base':     dict(ptr=False, cells=0),
    'base-0-elems':  dict(ptr=True, cells=0),
    'base-1-elem':   dict(ptr=True, cells=1),
    'base-2-elems':  dict(ptr=True, cells=2),
    'base-3-elems':  dict(ptr=True, cells=3),
}
