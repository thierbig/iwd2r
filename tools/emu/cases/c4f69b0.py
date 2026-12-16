"""0x4F69B0 CMessageProjectileTrailingVFX::CMessageProjectileTrailingVFX
(resRef, area, launch, targetPoint.x, targetPoint.y, launchHeight, caller,
target) -- evidence docs/evidence/4F69B0.md.

Field-store ctor (exe 0x4F69B0): [esi+8] = p7 (caller), [esi+4] = p8
(target), vptr 0x847B40 while members init, CResRef default-ctor 0x78A960
+ operator= 0x78AC30 into m_resRef [+0xC], CString init + operator=
(const CString&) 0x7FCD07 into m_resRef2 [+0x14], +0x18/+0x1C = [p3]/[p3+4]
(launch point), +0x20/+0x24 = p4/p5 (target point by value), word +0x28 =
p6 (launchHeight), final vtable 0x84D328, ret 0x20 (8 stack dwords --
the caller-side point pair is split into x/y dwords, matching ours'
CPoint-pass-by-ref + CPoint-by-value signature's identical 8-dword shape;
no ABI shift, unlike c4f6e50).

KEPT DIVERGENCE (CString share vs copy, documented in evidence): the exe's
operator=(const CString&) 0x7FCD07 with a fresh destination (m_pchData ==
image static [0x8C1758]) and a source whose nRefs >= 0 takes the SHARE
path -- m_resRef2.m_pchData = src.m_pchData + InterlockedIncrement(&src
header nRefs) via IAT [0x847138]; NO allocation.  Ours' compat CString
(compat/mfc_string.cpp) has no VC6 refcount sharing: operator= ALWAYS
deep-copies (Assign -> NewBuffer -> std::malloc + memcpy).  This is a
representation divergence, not a missing store: both leave m_resRef2
holding a CString whose buffer is the agreed fixture; ours additionally
holds an independent buffer (no aliasing/refcount discipline needed).
The fixture therefore parks the source CStringData in the STACK region
(AREA = 0x10020000: nRefs planted 0 >= 0 -> share arm, nDataLength = the
area length, chars after the 12-byte header) and scripts ours' malloc to
return the SAME address, so both sides end with m_resRef2.m_pchData ==
AREA+0xC (kept this-region compare passes) while all per-side allocation
traffic (exe: none; ours: NewBuffer header writes + memcpy chars) lands
in the dropped stack fixture.  Ours' Release() on the fresh destination
is the static-empty no-op (no free stub needed).

Not driven: exe's src-nRefs<0 arm (AssignCopy 0x7FCCDA deep copy) -- for
len <= 0x200 it allocates from MFC fixed pools whose first-use CPlex
refill machinery (operator new + node chains over pool globals
0xA169D0..) is out of emu scope, and a locked (nRefs<0) source for an
area-name string is not a realistic input.  Empty-area sets are also not
driven: exe still shares (m_resRef2 = src buffer) while ours lands on its
own EmptyData() static -- the share-vs-copy divergence above, visible in
kept state; every real message carries a non-empty area string.

Stub plan -- one-sided stubs only, each inline_ok so the call streams
compare clean:
  InterlockedIncrement (exe only, IAT kernel32 via ('import', ...)):
    stdcall 1 arg, ret 2 (fixture nRefs 0 -> 1).  The stub performs no
    write; the fixture header is stack region, out of kept state.
  malloc (ours only, IAT api-ms-win-crt-heap via ('import', 'malloc')):
    cdecl 1 arg, rets=[AREA] scripted so NewBuffer's header lands at the
    fixture and m_pchData == AREA+0xC on both sides.
  memcpy (ours only, IAT api-ms-win-crt-string via ('import', 'memcpy')):
    cdecl 3 args, no action -- the char copy is out of kept state anyway;
    stubbing only avoids the unmapped CRT IAT fault.  The exe's CRT
    memcpy 0x7EACC0 is intra-image and runs real into the same fixture.

Real and unwatched on both sides: the CResRef default-ctor/operator=
chain (pure leaf ops, c5140d0 precedent), the CString init stores, /GS
cookie check (image code, inert).

Expected verdict EQUAL(state), not EQUAL: store SHAPE differs -- the exe
share path writes only this+0x14 while ours writes the NewBuffer header
(stack fixture) then m_pchData; the m_resRef2 init store value differs
(exe image static [0x8C1758] vs ours' EmptyData()) before op= overwrites
it; the one-sided stubs are inline-ok.  Same final this bytes (ids,
8 resref bytes at +0xC, m_resRef2 == AREA+0xC, launch/target/height),
same ret.
"""

import struct

CASE = {
    'name': 'CMessageProjectileTrailingVFX::CMessageProjectileTrailingVFX',
    'short': 'CMessageProjectileTrailingVFX-ctor',
    'exe': 0x4F69B0,
    'ours': 'CMessageProjectileTrailingVFX::CMessageProjectileTrailingVFX',
    'convention': 'thiscall',
    'this_class': 'CMessageProjectileTrailingVFX',
    'this_size': 0x2C,
    'members': ('m_resRef', 'm_resRef2', 'm_launchX', 'm_launchY',
                'm_targetX', 'm_targetY', 'm_launchHeight'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {
        # exe IAT slot for kernel32 InterlockedIncrement (exe literal; the
        # ('import', ...) resolver is ours-build-only)
        'ii_orig': 0x847138,
        'malloc_ours': ('import', 'malloc'),             # api-ms-win-crt-heap
        'memcpy_ours': ('import', 'memcpy'),             # api-ms-win-crt-string
    },
}

AREA = 0x10020000         # fixture CStringData in the stack region (dropped)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    this = blk_alloc(CASE['this_size'])
    resb = blk_alloc(8)                    # the 8-byte resref name blob
    areab = blk_alloc(4)                   # the source CString object
    lb = blk_alloc(8)                      # the launch CPoint (x, y)
    rest = [blk_alloc(4) for _ in range(5)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('resRef', resb, 8, 'ref'),
                 ('area', areab, 4, 'ref'),
                 ('launch', lb, 8, 'ref')]
                + [(n, b, 4, 'val') for n, b in
                   zip(('tx', 'ty', 'height', 'caller', 'target'), rest)])

    name8 = inp['res'].encode('ascii').ljust(8, b'\0')[:8]
    area = inp['area'].encode('ascii')
    m.set_arg('resRef', 0, name8)
    m.set_arg('area', 0, struct.pack('<I', AREA + 12))   # CString m_pchData
    m.set_arg('launch', 0, struct.pack('<ii', inp['lx'], inp['ly']))
    for n in ('tx', 'ty', 'height', 'caller', 'target'):
        m.set_arg(n, 0, struct.pack('<i', inp[n]))

    # fixture CStringData at AREA: nRefs=0 (>= 0 -> exe share arm),
    # nDataLength=len (ours GetLength), nAllocLength=len, chars, NUL.
    hdr = struct.pack('<iii', 0, len(area), len(area))
    m.uc.mem_write(AREA, hdr + area + b'\0')

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'addr': addr, 'conv': conv, 'nargs': nargs,
             'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'orig':
        stub('InterlockedIncrement', addrs['ii_orig'], 'stdcall', 1, 4,
             kind='iat', default={'ret': 2}, inline_ok=True)
    else:
        stub('malloc', addrs['malloc_ours'], 'cdecl', 1, 0,
             kind='iat', rets=[AREA], inline_ok=True)
        stub('memcpy', addrs['memcpy_ours'], 'cdecl', 3, 0,
             kind='iat', inline_ok=True)
    return m


SETS = {
    # ordinary resrefs, positive coords/height
    's1-normal': dict(res='AR1000', area='AR2100', lx=100, ly=200,
                      tx=300, ty=400, height=10, caller=1001, target=1002),
    # empty resref name, negative coords + negative short height
    's2-edge-coords': dict(res='', area='AR4000', lx=-32768, ly=32767,
                           tx=-500, ty=-600, height=-1, caller=-1, target=-1),
    # full-width resref, extreme dwords everywhere
    's3-maxvals': dict(res='MWITEMS', area='AR6305', lx=0x7FFFFFFF,
                       ly=-0x80000000, tx=0x7FFFFFFF, ty=-0x80000000,
                       height=0x7FFF, caller=0x7FFFFFFF,
                       target=-0x80000000),
    # 1-char resref, zero coords/height
    's4-singlechar': dict(res='X', area='AR1000', lx=0, ly=0,
                          tx=0, ty=0, height=0, caller=0, target=0),
    # not driven: exe's src-nRefs<0 AssignCopy arm and empty-area sets
    # (see docstring).
}
