r"""emu case 0x7122E0 CGameObject85BFE8::Render (assert-only body).

Survey-101b row 232 TRIVIAL row: the exe (listing, end 0x712304) is
`mov eax,[esp+8] / test eax,eax / jne 0x712301 (ret 0xc)` -- a NULL
pVidMode falls into the assert: push 0 / push 0x8a8938
"pVidMode != NULL" / push 0x8b7674 "C:\Projects\Icewind2\src\Baldur\
ObjCreature.cpp" / push 0x3945 (14661) / call CUtil::UtilAssert
0x780C00 / add esp,0x10 (dead; the real one never returns) / ret 0xc.
This is the cloud-spell-explosion game object (class CGameObject85BFE8,
vtable 0x85BFE8): pArea and nSurface are never read.

Ours (src/CGameChunk.cpp:833, marker `// 0x7122E0`,
?Render@CGameObject85BFE8@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z): same
shape -- (void)pArea; (void)nSurface; UTIL_ASSERT(pVidMode != NULL).
The UTIL_ASSERT macro (src/CUtil.h:27) expands to
CUtil::UtilAssert(__LINE__, __FILE__, #cond, NULL) -- ours'
CUtil::UtilAssert ends in abort(), so that arm is noreturn on both
sides (precedent c4ea3f0 set5: the exe's 0x780C00 suspends threads,
ShutDowns via the vtable and jumps to abort; MSVC/VC6 both keep a dead
fallthrough).

Stub (both sides): CUtil::UtilAssert, cdecl, noreturn.  The four
pushed words are NOT compared raw -- the line number and file string
are compiled-in __LINE__/__FILE__ constants that live in each build's
own layout (exe 14661 + ObjCreature.cpp; ours our source line + our
compiled path; the exe's originals are pinned in the source comments),
so arg_masks [0, 0] zeroes those two slots; the expression string is
the comparison that matters -- both sides stringize the SAME condition
(#cond) -- so arg_cstr derefs slot 2 and compares the 'cstr:pVidMode
!= NULL' token (a wrong arm on one side is a real DIFF); pText is NULL
on both (full width, short mask list).  Termination compare: both
sides stopping at 'CUtil::UtilAssert' with equal recorded args is
EQUAL.

The good path returns void on both sides (the exe leaves eax=arg2, but
ours' signature is void -- a void function's EAX is caller-unspecified
ABI residue, so 'returns' 'void' ignores it honestly).  Sets vary
pVidMode only; pArea/nSurface are dead on both sides.
"""

CASE = {
    'name': 'CGameObject85BFE8::Render',
    'short': 'render-assert',
    'exe': 0x7122E0,
    'ours': ('map', '?Render@CGameObject85BFE8@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'assert': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    anchor = blk_alloc(8)
    area = blk_alloc(4)
    pvid = blk_alloc(4)
    nsurf = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], anchor, 8,
                [('pArea', area, 4, 'val'),
                 ('pVidMode', pvid, 4, 'val'),
                 ('nSurface', nsurf, 4, 'val')])
    m.set_arg('pArea', 0, struct.pack('<I', inp['pArea']))
    m.set_arg('pVidMode', 0, struct.pack('<I', inp['pvid']))
    m.set_arg('nSurface', 0, struct.pack('<I', inp['nsurf']))

    # CUtil::UtilAssert: noreturn on both sides (ours abort()s; the exe
    # suspends + ShutDown + abort).  arg_masks zeroes the compiled-in
    # line/file slots; arg_cstr derefs the expression string (slot 2) so
    # the compared token is the pointed-to literal, not the image-bound
    # pointer; pText (slot 3) stays full width -- NULL on both sides.
    ua = addrs['assert'] if side == 'orig' else addrs['assert_ours']
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': ua, 'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'noreturn': True, 'arg_masks': [0, 0],
                'arg_cstr': [0, 0, 1, 0]})
    return m


import struct

SETS = {
    'null-vidmode':    dict(pArea=0x10000000, pvid=0x00000000, nsurf=2),
    'good-vidmode':    dict(pArea=0x10000000, pvid=0x1A2B3C40, nsurf=2),
    'good-vidmode-two': dict(pArea=0x5A5A5A50, pvid=0x2B3C4D50, nsurf=7),
}
