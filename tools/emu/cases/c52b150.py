"""0x52B150 CProjectileBAM::SetColorRange(USHORT nRange, USHORT nColor)
-- exe 0x52B150-0x52B187, ret 8.

Evidence docs/evidence/52B150.md.  The whole function is two callee
seams on an address computed from the chitin chain:

  exe 0x52B150: push esi
       0x52B151 lea esi,[ecx+0x19a]        ; esi = &m_palette (this+0x19A)
       0x52B157 mov ecx,[ecx+0x192]        ; ecx = m_animation (CVidCell*)
       0x52B15D push esi / 0x52B15E call 0x7ae300   ; CVidCell::SetPalette(&m_palette)
       0x52B163 mov eax,[0x8cf6dc]         ; g_pBaldurChitin
       0x52B168 mov ecx,[eax+0x1c54]       ; -> CInfGame
       0x52B16E..0x52B17F: master = CInfGame+0x3672 (m_rgbMasterBitmap),
            push ecx / push edx(nColor) / push eax(nRange)
       0x52B181 call 0x7bf7d0              ; m_palette.SetRange(nRange, nColor, master)
       0x52B186 pop esi / 0x52B187 ret 8

ours src/CProjectileBAM.cpp:695 is the same shape -- and the built body
(ours 0x6E0B50, checked in the worktree before writing this case) is an
instruction-for-instruction clone: lea esi,[ecx+0x19a] / mov ecx,[ecx+
0x192] / push esi + call SetPalette / mov ecx,[g_pBaldurChitin] / call
GetObjectGame / mov ecx,eax / call GetMasterBitmap / push eax / push
[ebp+0xc] / mov ecx,esi / push [ebp+8] / call SetRange / ret 8.  The
member offsets MATCH the exe literally (+0x192 m_animation, +0x19A
m_palette -- no drift, both sides' set_this plants land on the same
cells), so every stub arg is compared UNMASKED: the SetPalette call
lane proves the +0x192 deref and the +0x19A palette address; the
SetRange lane proves the arg order (nRange, nColor, master) and this.

Seams:
  - CVidCell::SetPalette stubbed BOTH sides under one name (exe 0x7AE300
    vs ours map ?SetPalette@CVidCell@@QAEXABVCVidPalette@@@Z): its body
    stores the palette pointer into the CVidCell fixture, which is
    per-class layout territory, not this row's logic.
  - CVidPalette::SetRange stubbed BOTH sides (exe 0x7BF7D0 vs ours map
    ?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z) for the same reason.
  - ours-only inline_ok: GetObjectGame (?GetObjectGame@CBaldurChitin@@
    QAEPAVCInfGame@@XZ) and GetMasterBitmap (?GetMasterBitmap@CInfGame@@
    QAEPAVCVidBitmap@@XZ) -- ours calls them as real functions while the
    exe INLINED the same chain (0x52B163-0x52B176 direct loads), so the
    stubs just return the planted game / game+0x3672 pointers; exe side
    issues no matching calls, hence inline_ok one-sided.
  - chitin seam (c52c050/c576d40 pattern): chitin blob planted at exe
    literal 0x8CF6DC AND ours' map symbol ?g_pBaldurChitin@@3PAVCBaldur
    Chitin@@A; game blob planted at chitin+0x1C54 both sides (exe reads
    it inline; ours' GetObjectGame stub returns the same blob).  The
    master-bitmap arg is game+0x3672 on both sides by construction --
    ours' m_rgbMasterBitmap is static_assert-pinned at 0x3672
    (src/CInfGame.h:606), so no pad is needed anywhere in the chain.

No branches, no rand: the per-set observable rides the two USHORT args
(zero / real spell palette / both max) plus one set that plants a
different m_animation pointer to prove the +0x192 load feeds SetPalette's
this.  nRange/nColor are USHORT promoted to int pushes on both sides.
"""

import struct

CASE = {
    'name': 'CProjectileBAM::SetColorRange',
    'short': 'ProjectileBAM::SetColorRange',
    'exe': 0x52B150,
    'ours': 'CProjectileBAM::SetColorRange',
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x2C8,          # covers ours' layout; exe sizeof is 0x2A2
    'field_mapped': True,
    'vptr_norm': True,
    'members': ('m_animation', 'm_palette'),
    'extra': {
        'sp_orig': 0x7AE300,
        'sp_ours': ('map', '?SetPalette@CVidCell@@QAEXABVCVidPalette@@@Z'),
        'sr_orig': 0x7BF7D0,
        'sr_ours': ('map', '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
        # ours-only getters (exe inlined the chain at 0x52B163-0x52B176)
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gmb_ours': ('map', '?GetMasterBitmap@CInfGame@@QAEPAVCVidBitmap@@XZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same scratch addresses both sides

    this = blk_alloc(0x2C8)
    anim1 = blk_alloc(0x40)                # default CVidCell fixture
    anim2 = blk_alloc(0x40)                # set04 alternate target
    chitin = blk_alloc(0x2000)             # +0x1C54 must fit
    game = blk_alloc(0x3800)               # +0x3672 must fit
    rng = blk_alloc(4)                     # nRange value cell
    cnd = blk_alloc(4)                     # nColor value cell

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2C8,
                [('nRange', rng, 4, 'val'), ('nColor', cnd, 4, 'val')])
    m.set_arg('nRange', 0, struct.pack('<I', inp['nRange']))
    m.set_arg('nColor', 0, struct.pack('<I', inp['nColor']))

    off = ctx['off'][side]
    m.set_this(off['m_animation'],
               struct.pack('<I', anim2 if inp['anim2'] else anim1))
    # m_palette bytes are never read (SetRange stubbed); leave zeroed.

    uc = m.uc
    uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    uc.mem_write(chitin + 0x1C54, struct.pack('<I', game))

    # CVidCell::SetPalette(&m_palette): this = *(this+0x192) (the planted
    # anim blob), arg = this+0x19A -- both unmasked, offsets match.
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['sp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    # m_palette.SetRange(nRange, nColor, CInfGame+0x3672)
    m.add_stub({'name': 'CVidPalette::SetRange', 'kind': 'code',
                'addr': addrs['sr_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlined the chain (0x52B163-0x52B176 direct loads); ours
        # calls the real getters -- one-sided inline_ok, no call records.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetMasterBitmap', 'kind': 'code',
                    'addr': addrs['gmb_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game + 0x3672}, 'inline_ok': True})
    return m


W = dict(nRange=0x30, nColor=0xF8, anim2=False)

SETS = {
    'set01-zero': dict(nRange=0, nColor=0, anim2=False),
    'set02-typical': W,
    'set03-max': dict(nRange=0xFFFF, nColor=0xFFFF, anim2=False),
    'set04-alt-anim': dict(nRange=0x30, nColor=0xF8, anim2=True),
}
