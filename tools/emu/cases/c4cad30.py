"""0x4CAD30 CGameStatic::Marshal(CAreaFileStaticObject** pStaticObject).

exe 0x4CAD30 (thiscall, void, ret 4):
  if (pp == NULL) UtilAssert(0x17D, file, "pStaticObject != NULL", 0);
  rec = operator new(0x4C);                     (0x7FC95B)
  if (rec != NULL) rep stosd 0x13 dwords = 0;   (inline zero-init)
  *pp = rec;
  if (rec == NULL) UtilAssert(0x180, file, "pStaticObject != NULL", 0);
  rep movsd 0x13 dwords: rec[0..0x4C) = this->m_header (+0x6E)
  ax = *(WORD*)(rec + 0x38)         (m_height)
  *(WORD*)(rec + 0x22) -= ax        (m_posY -= m_height, 16-bit wrap)
  ret 4

Ours (Marshal@CGameStatic, 0x613600):
  if (pp == NULL) UtilAssert(0xD7, ...);
  rec = operator new(0x4C) (??2@YAPAXI@Z);
  memset(rec, 0, 0x4C) (_memset map thunk 0xBC95E9, stubbed 'fill',
                         inline_ok -- exe zeroes inline)
  *pp = rec;
  if (rec == NULL) UtilAssert(0xDD, ...);
  movups/movq/mov copy of 0x4C bytes from this+0x6E to rec (the source
  compiled the 0x4C-byte copy as SSE moves, so the write granularity is
  16/8/4 bytes vs the exe's 19 dword writes -- final bytes identical,
  write-seq differs -> EQUAL(state));
  ax = *(WORD*)(rec + 0x38); *(WORD*)(rec + 0x22) -= ax
  ret 4

m_header is CAreaFileStaticObject (0x4C bytes, pack(2); m_posY at +0x22,
m_height at +0x38), offset resolved live via this_class CGameStatic.
Sets sweep the normal/wrap/zero results of the 16-bit subtraction, the
NULL pp assert and the NULL-new assert (both new stubs switch to plain
ret 0).

Returns 'void' -- pp is written through the arg block.
"""

import struct

CASE = {
    'name': 'CGameStatic::Marshal',
    'short': 'CGameStatic::Marshal',
    'exe': 0x4CAD30,
    'ours': ('map', '?Marshal@CGameStatic@@QAEXPAPAVCAreaFileStaticObject@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameStatic',
    'this_size': 0x194,
    'members': ('m_header',),
    'field_mapped': False,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'memset_ours': ('map', '_memset'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pp = blk_alloc(4)
    null_pp = bool(inp.get('nullPP'))
    pp_arg = blk_alloc(4) if null_pp else pp
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pp', pp_arg, 4, 'val' if null_pp else 'ref')])
    if not null_pp:
        m.uc.mem_write(pp, struct.pack('<I', 0xEEEEEEEE))
    off = ctx['off'][side]
    hdr = bytearray((i * 5 + inp['seed']) & 0xFF for i in range(0x4C))
    struct.pack_into('<H', hdr, 0x22, inp['posY'] & 0xFFFF)
    struct.pack_into('<h', hdr, 0x38, inp['height'])
    m.set_this(off['m_header'], bytes(hdr))

    new_action = 'plain' if inp.get('new_null') else 'bump_new'
    new_common = {'name': 'operator new', 'kind': 'code', 'conv': 'cdecl',
                  'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                  'action': new_action}
    m.add_stub(dict(new_common, addr=addrs['new_' + side]))
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'code',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m


SETS = {
    'set1-full': dict(seed=3, posY=0x0300, height=0x10),
    'set2-zero': dict(seed=0, posY=0, height=0),
    'set3-underflow': dict(seed=9, posY=5, height=10),
    'set4-edge': dict(seed=0x80, posY=0x8000, height=-0x8000),
    'set5-pp-null': dict(seed=1, posY=1, height=1, nullPP=True),
    'set6-new-null': dict(seed=2, posY=2, height=2, new_null=True),
}
