"""0x4C8A60 CGamePermission::GetSinglePermission(INT nPermission) -> BOOLEAN.
exe 0x4C8A60: thiscall; arg0 = nPermission at [esp+8].  Bounds check
(test neg / cmp esi,8) -> outside [0,8) calls CUtil::UtilAssert(128,
file 0x8AB2E0, expr 0x8AB314, text 0x8AB348) at 0x4C8A85 (noreturn),
else mov al, [esi+edi] reads m_bPermissions[nPermission] at this+0
and rets 4.  ours (src/CGamePermission.cpp:45) is the same shape:
UTIL_ASSERT_MSG (CUtil::UtilAssert __LINE__/__FILE__/#cond/text) then
m_bPermissions[nPermission].  Ours #cond and message text match the
exe strings verbatim, so both cstr args are content-compared.
Sets: idx0 / idx7 / neg / oob8."""
import struct

PERMS = [0x11, 0x00, 0xFF, 0x80, 0x01, 0xAB, 0x5C, 0x03]

SETS = {'idx0': dict(n=0), 'idx7': dict(n=7),
        'neg': dict(n=-1), 'oob8': dict(n=8)}

CASE = {'name': 'CGamePermission::GetSinglePermission',
        'short': 'CGamePermission-GetSinglePermission',
        'exe': 0x4C8A60,
        'ours': ('map', '?GetSinglePermission@CGamePermission@@QAEEH@Z'),
        'convention': 'thiscall', 'this_class': 'CGamePermission',
        'this_size': 0x8, 'members': (), 'field_mapped': False,
        'returns': 'u8', 'vptr_norm': False,
        'extra': {'ua_orig': 0x780C00,
                  'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')}}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argcell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [('nPermission', argcell, 4, 'val')])
    m.set_arg('nPermission', 0, struct.pack('<i', inp['n']))
    m.uc.mem_write(this, bytes(PERMS))

    # UtilAssert(line, file, expr, text): cdecl, callee-cleaned, and the
    # assert lane terminates (noreturn) -- compare the expr and text
    # string contents positionally.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, True],
                'noreturn': True, 'default': {'ret': 0}})
    return m
