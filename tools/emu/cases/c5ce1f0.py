"""0x5CE1F0 CInfinity::FXLock(CRect&, DWORD) -- global-chain forwarder.

exe decode 0x5CE1F0..0x5CE229 (`ret 8`, BOOL in eax; `this` never read):
  pEng = [0x8CF6D8]->pActiveEngine [+0x3C4]        ; 0x5CE1F0..0x5CE1F5
  if pEng != 0:  vid = pEng->[+4]                  ; 0x5CE203
  else:          vid = 0                           ; xor path 0x5CE216..0x5CE21F
  push dwFlags, push rBack; ecx = vid; call CVidInf::FXLock 0x79D050
                                                   ; 0x5CE1FF..0x5CE20E

ours (src/CInfinity.cpp FXLock) is the same forward through accessors:
  mov ecx,[g_pChitin]; call CChitin::GetCurrentVideoMode (thunk ->
  0x49D940: mov eax,[ecx+0x3c4]; test/je -> xor; mov eax,[eax+4]; ret --
  byte-for-byte the exe's inlined chain, same offsets); then
  pop ebp; jmp CVidInf::FXLock (tail call, so the stub lane sees the
  same stack layout: ret addr, then rBack, dwFlags -- pop 8 both sides).

Fixture.  The chain is seeded per side: g_pChitin (exe literal
0x8CF6D8 / ours map symbol) points at a chitin blob whose pActiveEngine
(exe frozen +0x3C4 / ours live from the PDB) points at a warp blob whose
pVidMode (+4 both images) points at the vidmode blob.  CVidInf::FXLock
itself (exe 0x79D050 / ours map) is stubbed BOTH sides with receiver and
both arguments compared -- the forward (or its NULL) is this function's
whole job; the stub returns 1 so the BOOL return compares.  Ours'
GetCurrentVideoMode runs natively (inlined in the exe, out-of-line in
ours -- no stub lane, machine only records STUB_PAGE hits).  Sets flip
pActiveEngine between a seeded warp and NULL (exe xor arm / ours' je --
NULL forward reaches the stub with receiver 0 on both sides) and vary
dwFlags.
"""

from pathlib import Path

CASE = {
    'name': 'CInfinity::FXLock',
    'short': 'cinfinity-fxlock',
    'exe': 0x5CE1F0,
    'ours': '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,           # receiver token only, never dereferenced
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOL: eax from the stubbed callee, both sides
    'extra': {
        # g_pChitin: exe .data literal / ours map symbol
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        # callee CVidInf::FXLock, stubbed both sides
        'vidinf_fxlock_orig': 0x79D050,
        'vidinf_fxlock_ours': ('map', '?FXLock@CVidInf@@QAEHAAVCRect@@I@Z'),
    },
}

# exe-frozen offsets (iwd2.exe 0x5CE1F0 decode); ours live from the PDB
EXE_G_PCHITIN = 0x8CF6D8      # mov eax,[0x8cf6d8]      0x5CE1F0
EXE_CHITIN_ENG = 0x3C4        # mov eax,[eax+0x3c4]     0x5CE1F5
EXE_WARP_VID = 4              # mov eax,[eax+4]         0x5CE203
EXE_VIDINF_FXLOCK = 0x79D050  # call 0x79d050           0x5CE20E


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    chitin = blk_alloc(0x400)    # g_pChitin target; pActiveEngine read
    warp = blk_alloc(0x40)       # pActiveEngine target; pVidMode read
    vm = blk_alloc(0x40)         # CVidInf::FXLock receiver token
    rect = blk_alloc(0x10)       # CRect& rBack
    a_flags = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('rBack', rect, 0x10, 'ref'),
        ('dwFlags', a_flags, 4, 'val'),
    ])

    # Per-image layout seams (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).  c4f9590 precedent.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        eng_off = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        vid_off = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
        gchitin = addrs['gchitin_ours']
        vidinf_fxlock = addrs['vidinf_fxlock_ours']
    else:
        eng_off, vid_off = EXE_CHITIN_ENG, EXE_WARP_VID
        gchitin = EXE_G_PCHITIN
        vidinf_fxlock = EXE_VIDINF_FXLOCK

    m.set_arg('dwFlags', 0, (inp.get('flags', 0x10) & 0xFFFFFFFF)
              .to_bytes(4, 'little'))
    m.uc.mem_write(rect, (10).to_bytes(4, 'little'))
    m.uc.mem_write(rect + 4, (20).to_bytes(4, 'little'))
    m.uc.mem_write(rect + 8, (30).to_bytes(4, 'little'))
    m.uc.mem_write(rect + 0xC, (40).to_bytes(4, 'little'))

    # g_pChitin -> chitin blob (image .data write; build runs per set so
    # the seed is re-applied each time)
    m.uc.mem_write(gchitin, chitin.to_bytes(4, 'little'))
    if inp.get('engine', True):
        m.uc.mem_write(chitin + eng_off, warp.to_bytes(4, 'little'))
        m.uc.mem_write(warp + vid_off, vm.to_bytes(4, 'little'))
    else:
        m.uc.mem_write(chitin + eng_off, b'\x00' * 4)

    # CVidInf::FXLock stubbed both sides: receiver (vm, or NULL on the
    # null-engine set), rBack ref token, dwFlags -- all compared.
    m.add_stub({'name': 'CVidInfFXLock',
                'kind': 'code',
                'addr': vidinf_fxlock,
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 1}})
    return m


def _s(**kw):
    d = {'flags': 0x10, 'engine': True}
    d.update(kw)
    return d


SETS = {
    's-normal': _s(),
    's-null-engine': _s(engine=False),
    's-flags0': _s(flags=0),
    's-flagswide': _s(flags=0xFFFFFFFF),
}
