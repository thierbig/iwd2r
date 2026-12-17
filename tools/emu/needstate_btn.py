"""Shared fixture for the #203 E1 G2 button/sprite group cases.

Mirrors the measured c587F80 / c588CB0 / c5959A0 fixtures: one planted
chitin -> game -> group/object array chain, a CGameSprite blob on the
scratch heap, and stubs for the array/group seams.  The exe inlines the
chitin/game member walks; ours calls the real accessors, so those are
stubbed inline_ok on our side only (c534c10 rule).
"""

import struct
from pathlib import Path

RECORD = 0x3C
EXE_GCHITIN = 0x8CF6DC
EXE_G_GAME_MEMBER = 0x1C54
EXE_GROUP = 0x3884
EXE_GROUP_COUNT = 0x12          # group + 0x12 (the dword the inline gate reads)
EXE_ARRAY = 0x372C


def rec(marker=0):
    b = bytearray(RECORD)
    b[0:8] = b'REF_ICON\0'
    b[8:12] = struct.pack('<I', 0x11223344)
    b[12:20] = b'LAU_ICON\0'
    b[20:24] = struct.pack('<I', 0x55667788)
    b[24:26] = struct.pack('<H', 0x0102)
    b[26:26 + 0x1E] = bytes((0x40 + i) & 0xFF for i in range(0x1E))
    b[0x3A] = 0
    b[0x3B] = marker
    return bytes(b)


def common_extra():
    return {
        'gsl_orig': 0x4060E0, 'gsl_ours': ('map', '?GetGroupList@CAIGroup@@QAEPAHXZ'),
        'gl_orig': 0x4060C0, 'gl_ours': ('map', '?GetGroupLeader@CAIGroup@@QAEHXZ'),
        'del_orig': 0x7FC984, 'del_ours': ('map', '??_V@YAXPAX@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rel_orig': 0x599E70,
        'rel_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ua_orig': 0x780C00, 'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gchitin_orig': EXE_GCHITIN,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gg_ours': ('map', '?GetGroup@CInfGame@@QAEPAVCAIGroup@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    }


def setup(side, pe, addrs, inp, *, conv='cdecl', args=(), this_size=0x10,
          data_arg=True, alloc_bdata=True, other=False):
    """Allocate the common fixture and return (m, env).

    args: [(name, size, mode)] after any caller-created blocks.  The
    caller then sets arg values.  data_arg=True allocates the CButtonData
    record first at BLK_LO (used as a pointer/ref arg by the caller).
    """
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    bdata = blk_alloc(RECORD) if alloc_bdata else None
    this = blk_alloc(this_size) if this_size else blk_alloc(0x10)
    extra = {}
    blocks = []
    for name, size, mode in args:
        if size is None:
            extra[name] = bdata
            blocks.append((name, bdata, RECORD, mode))
        else:
            extra[name] = blk_alloc(size)
            blocks.append((name, extra[name], size, mode))
    m = Machine(side, pe, addrs[side], conv, this, this_size or 0x10, blocks)
    if other:
        chitin, game, sprite, glist = (0x1C000000, 0x1A000000,
                                       0x1B000000, 0x1D000000)
        for base, size in ((chitin, 0x3000), (game, 0x8000),
                           (sprite, 0x8000), (glist, 0x1000)):
            m.uc.mem_map(base, size)
    else:
        chitin = m.preseed_heap(0x2000, b'\0' * 0x1FFF, 0)
        game = m.preseed_heap(0x8000, b'\0' * 0x7FFF, 0)
        sprite = m.preseed_heap(0x7500, b'\0' * 0x74FF, 0)
        glist = m.preseed_heap(0x10, b'\0' * 0xF, 0)
    if bdata is not None:
        m.uc.mem_write(bdata, rec(inp.get('marker', 0)))

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        import layout
        off_game = EXE_G_GAME_MEMBER
        off_group = EXE_GROUP
        off_count = EXE_GROUP + EXE_GROUP_COUNT
        off_array = EXE_ARRAY
    else:
        import layout
        off_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        off_group = layout.our_offsets(pdb, 'CInfGame')['m_group'][0]
        off_count = layout.nested_offset(
            pdb, 'CInfGame', ('m_group', 'm_memberList', 'm_nCount'))
        off_array = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]

    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_game, struct.pack('<I', game))
    m.uc.mem_write(game + off_count, struct.pack('<i', inp.get('count', 1)))
    m.uc.mem_write(glist, struct.pack('<i', inp.get('id', 0x2A)))

    if side == 'ours':
        for nm, sym, val in (
                ('CBaldurChitin::GetObjectGame', 'gog_ours', game),
                ('CInfGame::GetGroup', 'gg_ours', game + off_group),
                ('CInfGame::GetObjectArray', 'goa_ours', game + off_array)):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[sym],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [0], 'default': {'ret': val},
                        'inline_ok': True})

    env = dict(bdata=bdata, this=this, args=extra, chitin=chitin, game=game,
               sprite=sprite, glist=glist, off_group=off_group,
               off_array=off_array, pdb=pdb)
    return m, env


def stub_group_list(m, side, addrs, env, *, leader_id=None):
    m.add_stub({'name': 'CAIGroup::GetGroupList', 'kind': 'code',
                'addr': addrs['gsl_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': env['glist']}})
    if leader_id is not None:
        m.add_stub({'name': 'CAIGroup::GetGroupLeader', 'kind': 'code',
                    'addr': addrs['gl_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': leader_id}})
    m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})


def stub_array(m, side, addrs, env, inp, *, deny=False):
    rc = inp.get('rc', 0)
    rcs = inp.get('rcs') or [rc]
    name = 'GetDeny' if deny else 'GetShare'
    key = 'gd' if deny else 'gs'
    spec = {'name': 'CGameObjectArray::' + name, 'kind': 'code',
            'addr': addrs[key + '_' + side], 'conv': 'thiscall',
            'nargs': 4, 'pop': 16,
            'arg_masks': [0, None, 0xFF, 0, None],
            'rets': rcs,
            'rets_writes': [[(2, [env['sprite']])] for _ in rcs]}
    m.add_stub(spec)
    rname = 'ReleaseDeny' if deny else 'ReleaseShare'
    rkey = 'rd' if deny else 'rel'
    m.add_stub({'name': 'CGameObjectArray::' + rname, 'kind': 'code',
                'addr': addrs[rkey + '_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})


def stub_assert(m, side, addrs):
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, None],
                'noreturn': True})
