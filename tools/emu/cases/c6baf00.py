"""0x6BAF00 CGameAnimationTypeMonsterQuadrant::~CGameAnimationTypeMonsterQuadrant

Complete destructor.  Exe 0x6BAF00-0x6BAFE6: SEH frame; stamp derived vtable
0x85B494; delete[] m_g1VidCellBase (+0x40A) via array_destruct 0x7E78DE
(ptr, 0xDA, cookie, CVidCell::~CVidCell 0x7AD0F0) + operator delete
0x7FC984(cookie_ptr); then if m_bExtendDir (+0x458) != 0 AND MIRROR_BAM
([0x8F8E14]) == 0 AND m_g1VidCellExtend (+0x41A) != NULL, delete[] the
extend array the same way; then CVidPalette::~CVidPalette 0x7BEEE0 on
this+0x426; CString::~CString 0x7FCC1A on this+0x3FE; stamp base vtable
0x84EF8C; inlined base tail array_destruct(this+0x42, 0xBA, 5,
CVidBitmap::~CVidBitmap 0x7B2DB0); ret.

Ours ??1CGameAnimationTypeMonsterQuadrant@@UAE@XZ (0x51e730 in the
measured build): same branches (members shifted +2/+4: base +0x40C,
extend +0x41C, bExtendDir +0x45C; MIRROR_BAM at the map symbol).  delete[]
compiles to MSVCRT __ehvec_dtor + sized operator delete[]; member dtors are
ILT calls to the map symbols; base dtor is the real out-of-line
??1CGameAnimationType@@UAE@XZ (5-element CVidBitmap array teardown).

Stubs exactly as c6b5a80: CVidCell::~CVidCell unmasked (array element
addresses stride 0xDA in reverse order prove the delete[] contents);
CVidBitmap/CVidPalette/CString arg_masks [0] for embedded member drift;
operator delete[] 'free' both sides (exe 0x7FC984; ours sized and unsized
??_V forms); MIRROR_BAM planted in each image's .data (host write, outside
the diff) per set.  vptr_norm zaps the vtable stamps.  Sets cover every
branch combination of base/extend/extendDir/MIRROR_BAM.  Returns 'void'.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterQuadrant::~CGameAnimationTypeMonsterQuadrant',
    'short': 'Quadrant::dtor',
    'exe': 0x6BAF00,
    'ours': '??1CGameAnimationTypeMonsterQuadrant@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterQuadrant',
    'this_size': 0x480,
    'members': ('m_g1VidCellBase', 'm_g1VidCellExtend', 'm_bExtendDir'),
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
        'mirror_orig': 0x8F8E14,
        'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
    },
    'returns': 'void',
}

CVCELL = 0xDA


def _array(m, off_field, n):
    from machine import blk_alloc
    blk = blk_alloc(4 + n * CVCELL)
    if n:
        m.uc.mem_write(blk, struct.pack('<I', n))
    m.set_this(off_field, struct.pack('<I', blk + 4))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    m.uc.mem_write(addrs['mirror_' + side],
                   struct.pack('<I', inp.get('mirror', 0)))
    if inp.get('base_n') is not None:
        _array(m, off['m_g1VidCellBase'], inp['base_n'])
    if inp.get('ext_n') is not None:
        _array(m, off['m_g1VidCellExtend'], inp['ext_n'])
    m.set_this(off['m_bExtendDir'],
               struct.pack('<I', inp.get('extend_dir', 0)))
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
    'both-null':          dict(base_n=None, ext_n=None, extend_dir=0, mirror=0),
    'base-only':          dict(base_n=1, ext_n=None, extend_dir=0, mirror=0),
    'extend-no-flag':     dict(base_n=1, ext_n=1, extend_dir=0, mirror=0),
    'extend-flag-mirror': dict(base_n=1, ext_n=1, extend_dir=1, mirror=1),
    'extend-flag-null':   dict(base_n=1, ext_n=None, extend_dir=1, mirror=0),
    'extend-only':        dict(base_n=None, ext_n=2, extend_dir=1, mirror=0),
    'both-2-3':           dict(base_n=2, ext_n=3, extend_dir=1, mirror=0),
    'base-0-elems':       dict(base_n=0, ext_n=None, extend_dir=0, mirror=0),
}
