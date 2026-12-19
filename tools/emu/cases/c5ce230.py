"""0x5CE230 CInfinity::FXTextOut -- differential emu case.

exe (listing /tmp/task113/5CE230.asm, end 0x5CE273): thin thiscall
forwarder, ret 0x1C, 7 stack args (CVidFont* pFont, const CString&
sString, INT x, INT y, const CRect& rClip, DWORD dwFlags, BOOL
bDemanded).  0x5CE230 mov eax,[0x8CF6D8] g_pChitin; 0x5CE235 mov
eax,[eax+0x3C4] pActiveEngine; test/je 0x5CE244 -> xor eax,eax (NULL
engine forwards this=NULL -- no guard); else 0x5CE23F mov eax,[eax+4]
pVidMode.  0x5CE246-0x5CE268 seven reverse pushes of the untouched
args, 0x5CE269 mov ecx,eax, 0x5CE26B call 0x79D970 CVidInf::FXTextOut,
0x5CE270 ret 0x1C.  No fade gate, no assert (unlike FXBltFrom
0x5CE0A0): every stack arg and the VM pointer forward unchanged.

Ours (src/CInfinity.cpp:1881-1883): same forwarding;
g_pChitin->GetCurrentVideoMode() called OUT-OF-LINE (row 17/18
pattern, inline_ok stub ret VM) while the exe inlines the
CHITIN/ENGINE/VM chain over the plants.

Stub lane: CVidInf::FXTextOut hooked on BOTH sides under one name --
the call stream compares the VM `this` (incl. both NULL arms: engine
NULL xor arm 0x5CE244, [ENGINE+4]=0), all 7 forwarded args and the
return.  pFont, sString and rClip are planted blocks seeded
identically on both sides (the callee is stubbed, nothing derefs
them).

Sets: A-normal (full chain live); B-null-vm ([ENGINE+4]=0 -> this=0
forwarded); C-null-engine ([CHITIN+0x3C4]=0 -> exe je 0x5CE244 xor
arm, this=0 forwarded).
"""

CHITIN = 0x1C000000
ENGINE = CHITIN + 0x100
VM = CHITIN + 0x200
FONT = CHITIN + 0x400

CASE = {
    'name': 'CInfinity::FXTextOut',
    'short': 'FXTextOut: pure CVidInf forward over the g_pChitin chain',
    'exe': 0x5CE230,
    'ours': 'CInfinity::FXTextOut',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2B0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': 0x8CF6D8,          # exe g_pChitin
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'fxt_orig': 0x79D970,              # exe CVidInf::FXTextOut
        'fxt_ours': 'CVidInf::FXTextOut',
        'gvm_ours': 'CChitin::GetCurrentVideoMode',
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pb = blk_alloc(4)              # CVidFont* pFont
    sb = blk_alloc(16)             # const CString& sString
    xb = blk_alloc(4)              # INT x
    yb = blk_alloc(4)              # INT y
    rc = blk_alloc(16)             # const CRect& rClip
    fb = blk_alloc(4)              # DWORD dwFlags
    db = blk_alloc(4)              # BOOL bDemanded

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pFont', pb, 4, 'val'),
                 ('sString', sb, 16, 'ref'),
                 ('x', xb, 4, 'val'),
                 ('y', yb, 4, 'val'),
                 ('rClip', rc, 16, 'ref'),
                 ('dwFlags', fb, 4, 'val'),
                 ('bDemanded', db, 4, 'val')])
    m.set_arg('pFont', 0, p('<I', FONT))
    m.set_arg('sString', 0, p('<8s8s', b'HiThere!', bytes(8)))
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('rClip', 0, p('<4i', 5, 6, 205, 150))
    m.set_arg('dwFlags', 0, p('<I', inp['flags']))
    m.set_arg('bDemanded', 0, p('<I', inp['dem']))

    # CHITIN plant: g_pChitin -> CHITIN; [CHITIN+0x3C4] -> ENGINE (or 0);
    # [ENGINE+4] -> VM (or 0).  VM/FONT are only forwarded as values --
    # the FXTextOut stub never derefs them.
    m.uc.mem_map(CHITIN, 0x1000)
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', CHITIN))
    m.uc.mem_write(CHITIN + 0x3C4, p('<I', ENGINE if inp['engine'] else 0))
    m.uc.mem_write(ENGINE + 4, p('<I', VM if inp['vm'] else 0))

    m.add_stub({'name': 'CVidInf::FXTextOut', 'kind': 'code',
                'addr': addrs['fxt_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1C, 'arg_masks': [None] * 8,
                'default': {'ret': inp['fxt']}})
    if side == 'ours':
        # exe inlines the chain (0x5CE230-0x5CE23F); ours calls out-of-line.
        # The stub models the exe chain's semantics for THIS set's plant --
        # engine NULL or [ENGINE+4]=0 must yield 0, not VM, or the B/C
        # sets would mask the exe's null arms (je 0x5CE244 xor arm).
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': VM if (inp['engine'] and inp['vm'])
                                else 0}})
    return m


SETS = {
    'A-normal': dict(engine=True, vm=True, x=100, y=50, flags=0x84,
                     dem=1, fxt=1),
    'B-null-vm': dict(engine=True, vm=False, x=-40, y=75, flags=0x1A,
                      dem=0, fxt=0),
    'C-null-engine': dict(engine=False, vm=True, x=5, y=6, flags=0x9,
                          dem=1, fxt=1),
}
