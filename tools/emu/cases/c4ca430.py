"""0x4CA430 CGameSpawning::Marshal(CAreaFileRandomMonsterSpawningPoint** pp).

exe 0x4CA430 (thiscall, void, ret 4):
  if (pp == NULL) UtilAssert(0x17B, file, "pSpawningObject != NULL", 0);
  rec = operator new(0xC8);                     (0x7FC95B)
  if (rec != NULL) rep stosd 0x32 dwords = 0;   (inline zero-init)
  *pp = rec;
  if (rec == NULL) UtilAssert(0x17E, file, "pSpawningObject != NULL", 0);
  rep movsd 0x32 dwords: rec[0..0xC8) = this->m_spawningObject (+0x6E)
  ret 4

Ours (Marshal@CGameSpawning, 0x59FE00):
  if (pp == NULL) UtilAssert(0x123, ...);       (same name, noreturn)
  rec = operator new(0xC8)  (??2@YAPAXI@Z);
  memset(rec, 0, 0xC8)      (vcruntime _memset map thunk 0xBC95E9; stubbed
                             action 'fill', inline_ok -- exe zeros inline)
  *pp = rec;
  if (rec == NULL) UtilAssert(0x129, ...);
  rep movsl 0x32 dwords from this+0x6E to rec
  ret 4

The 0xC8-byte record is CAreaFileRandomMonsterSpawningPoint (both sides
copy the raw bytes; this layout is pack(2) with the member at +0x6E,
resolved live from the header/PDB via this_class CGameSpawning).

Stubs:
  * operator new (bump_new) on both sides: deterministic identical heap
    block 0x11001000, zero-filled and recorded; setting inp['new_null']
    switches both to plain ret 0 to drive the post-new UtilAssert arm.
  * ours _memset: action fill (synthetic zero writes mirror the exe's
    rep stosd).
  * CUtil::UtilAssert: noreturn, 4 cdecl args masked to 0 (the per-image
    source strings/line numbers differ; termination at the same call is
    the observable).

Returns 'void' -- pp is written through the arg block (final state carries
the same heap block address both sides).

Sets: full pattern, all-zero, 0xFF edge pattern, pp NULL, operator new
returns NULL.
"""

import struct

CASE = {
    'name': 'CGameSpawning::Marshal',
    'short': 'CGameSpawning::Marshal',
    'exe': 0x4CA430,
    'ours': ('map', '?Marshal@CGameSpawning@@QAEXPAPAVCAreaFileRandomMonsterSpawningPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameSpawning',
    'this_size': 0x158,
    'members': ('m_spawningObject',),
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
    rec = bytes(inp['record'])
    assert len(rec) == 0xC8
    m.set_this(off['m_spawningObject'], rec)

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


def _pat(mul, add):
    return bytes((i * mul + add) & 0xFF for i in range(0xC8))


SETS = {
    'set1-full': dict(record=_pat(7, 3)),
    'set2-zero': dict(record=b'\0' * 0xC8),
    'set3-edge': dict(record=b'\xff' * 0xC8),
    'set4-pp-null': dict(record=_pat(1, 0), nullPP=True),
    'set5-new-null': dict(record=_pat(13, 5), new_null=True),
}
