# Emu case: CVidBitmap::BltBmp8To32 (exe 0x7CD5E0).
#
# Body shape (exe, listing-verified 0x7CD5E0-0x7CD689): frame push ebp /
# mov ebp,esp / sub esp,8; eax = [ebp+0x14] = &bmpSize 0x7CD5E6; dx =
# word [0x85E848] = CVidPalette::TYPE_RESOURCE (0) 0x7CD5E9; save
# ebx/esi/edi 0x7CD5F0-F9; ebx = bmpSize.cx [eax] 0x7CD5F2; esi = this
# (ecx) 0x7CD5F4; ecx = bmpSize.cy [eax+4] 0x7CD5F6 -> stored INTO the
# &bmpSize arg slot [ebp+0x14] 0x7CD5FA (slot reused as the outer-loop
# counter); ecx = pRes = [esi+0xA4] 0x7CD5FD (CVidBitmap layout: CVidImage
# base, helper pRes at +0xA4); push edx (type = 0) 0x7CD603; cx saved to
# [ebp-4] 0x7CD604; edi = this+4 (m_cPalette) 0x7CD607; call
# CResBitmap::GetColorCount 0x77ECC0 0x7CD60A (thiscall, ret 0);
# reload pRes 0x7CD60F; push eax (count) 0x7CD615; call
# CResBitmap::GetColorTable 0x77ECE0 0x7CD616 (thiscall, ret 0); push eax
# (table) 0x7CD61B; ecx = edi; call CVidPalette::SetPalette 0x7BF390
# 0x7CD61E (thiscall, ret 0xC); then Realize: eax = [ebp+0x1C]
# (dwFlags) 0x7CD623; esi += 0x28 (this+0x28 = m_paletteAffects)
# 0x7CD626; push 0xFF 0x7CD629; or eax,0x800000 0x7CD62E; push
# esi (this+0x28) 0x7CD633; push eax (flags|0x800000) 0x7CD634; push 0x20
# 0x7CD635; push 0x9064F8 (rgbTempPal static) 0x7CD637; ecx = edi; call
# CVidPalette::Realize 0x7BF150 0x7CD63E (thiscall, ret 0x14). Blit
# setup: ecx = lPitch [ebp+0xC] 0x7CD643; [ebp-8] = 0x9064F8 0x7CD646;
# row advance edx = ecx + ebx*4 = lPitch + cx*4 BYTES -> [ebp+0x1C]
# 0x7CD64D (reuses the dwFlags slot); dead push esi/edi 0x7CD653-54
# (balanced 0x7CD67C-7F, no stream impact); esi = pData [ebp+0x10]
# 0x7CD655; ebx = rgbTempPal [ebp-8] 0x7CD658; edi = pSurface
# [ebp+8] 0x7CD65B; eax = 0 0x7CD65E. Loops are DO-WHILE: outer top
# 0x7CD660 reloads cx from [ebp-4]; inner body al=[esi] 0x7CD663 / edx =
# [ebx+eax*4] 0x7CD665 / [edi]=edx 0x7CD668 / inc esi 0x7CD66A / add
# edi,4 0x7CD66B / dec ecx 0x7CD66E / jne 0x7CD66F; row tail sub
# edi,[ebp+0x1C] 0x7CD671 (pSurface -= lPitch + cx*4 BYTES) / add
# esi,[ebp+0x18] (nDataJump) 0x7CD674 / dec [ebp+0x14] (cy counter)
# 0x7CD677 / jne 0x7CD660; epilogue mov eax,1 0x7CD680; ret 0x18
# 0x7CD689. Both loops being do-while means cx=0 or cy=0 executes 2^32
# iterations (un-drivable, would fault); ours compiles pre-checked
# while-loops (cmp [ebx+4],0/jle + test edi,edi/jle) -- every set here
# uses cx>=1 AND cy>=1 so both lanes run the same real iterations; the
# 0-size shapes are a dead-behavior seam, not a driven one.
#
# FINDING (pitch-stride seam, s2x2-pitch18): the exe advances pSurface
# by BYTE math -- -(lPitch + cx*4) bytes (lea edx,[ecx+ebx*4] 0x7CD64D
# feeding sub edi,[ebp+0x1C] 0x7CD671). ours transcribed the tail as
# "pSurface += -bmpSize.cx - lPitch / 4;" (src/CVidBitmap.cpp:972):
# DWORD-typed trunc division (cdq/and edx,3/sar eax,2 at ours
# 0x819C4E-0x819C57, tail neg eax / lea ecx,[ecx+eax*4] 0x819C87-89),
# i.e. -4*(cx + trunc(lPitch/4)) bytes. For lPitch%4==0 both compute the
# same address; for lPitch%4!=0 ours lands rows at the wrong DWORD slots
# (pitch 18, cx 2: exe -26 bytes vs ours -24). Set s2x2-pitch18 drives
# that DIFF; fix = byte-pointer math on our side, keeping the NULL-safety
# and typedness of the src. (Ours' sibling BltBmp8To24 uses "pSurface -=
# lPitch;" -- byte math -- so the DWORD/4 form here is a transcription
# slip, not the exe's shape.)
#
# Stub lanes (all action='plain', thiscall, recorded both sides):
# CResBitmap::GetColorCount (exe 0x77ECC0 ret, pop 0) returns a fixed
# count; CResBitmap::GetColorTable (exe 0x77ECE0 ret, pop 0) returns a
# blk-allocated fake table pointer (never dereferenced by the blit --
# only handed to SetPalette); CVidPalette::SetPalette (exe 0x7BF390 ret
# 0xC, pop 12) and CVidPalette::Realize (exe 0x7BF150 ret 0x14, pop 20)
# are the two palette entry points, called DIRECTLY (non-virtual) in
# both images. Realize is stubbed, so rgbTempPal (0x9064F8 exe / ours
# map-resolved static) would otherwise never be touched -- we seed both
# lanes' statics with the same deterministic 256-entry palette and add
# a CASE['image'] byte-watch over the span to prove neither lane writes
# it. The exe pushes rgbTempPal as a literal 0x9064F8 while ours pushes
# its own-image address; the per-machine sents= normalization
# (Machine.__init__ kwarg, new this task) folds each side's own-image
# data address to the shared token 'sent:rgbTempPal' -- module SENT
# cannot do this because run_case builds BOTH machines before either
# starts. TYPE_RESOURCE: exe reads word [0x85E848] (= 0) into dx with
# Unicorn-zeroed upper edx, ours movzx's its own static -- both push 0
# ('0x0' both lanes). pSurface starts mid-buffer (buffer+0x400): rows
# walk BACKWARD on the bottom-up surface (row y start = P0 - y*lPitch),
# max backward reach (cy-1)*lPitch + 4*cx <= 56 bytes, so every write
# stays in-buffer on both lanes. GetColorCount's count is a fixed 4;
# per-set variation of the count would not change any compared stream
# byte (the count is only forwarded to SetPalette), so it stays fixed.

EXE = {
    # exe callees (frozen, listing-verified this session)
    'gcc': 0x77ECC0,      # CResBitmap::GetColorCount (thiscall, ret 0)
    'gct': 0x77ECE0,      # CResBitmap::GetColorTable (thiscall, ret 0)
    'setpal': 0x7BF390,   # CVidPalette::SetPalette (thiscall, ret 0xC)
    'realize': 0x7BF150,  # CVidPalette::Realize (thiscall, ret 0x14)
    'rgbTempPal': 0x9064F8,
}

OURS = {
    'gcc': ('map', '?GetColorCount@CResBitmap@@QAEHXZ'),
    'gct': ('map', '?GetColorTable@CResBitmap@@QAEPAURGBQUAD@@XZ'),
    'setpal': ('map', '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
    'realize': ('map',
                '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'rgbTempPal': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
}

CASE = {
    'name': 'CVidBitmap::BltBmp8To32',
    'short': 'CVidBitmap::BltBmp8To32',
    'exe': 0x7CD5E0,
    'ours': ('map', '?BltBmp8To32@CVidBitmap@@QAEHPAIHPAEABVCSize@@HI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xBA,        # CVidBitmap: CVidImage base + helper pRes
                              # at +0xA4 (pack(2))
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',         # eax = 1 both lanes (exe 0x7CD680)
    'vptr_norm': False,       # no own-image pointer writes: pRes was
                              # seeded pre-run, callees all stubbed
    'image': [
        {'name': 'rgbTempPal',
         'orig': 0x9064F8,
         'ours': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
         'size': 0x400},      # 256 RGBQUADs; Realize stubbed -> read-only
    ],
}

# All sets: cx >= 1 AND cy >= 1 (exe loops are do-while; a 0 size runs
# 2^32 iterations on the exe lane).
SETS = {
    's1x1':         {'cx': 1, 'cy': 1, 'pitch': 4,  'jump': 0, 'flags': 0},
    's3x2':         {'cx': 3, 'cy': 2, 'pitch': 12, 'jump': 0, 'flags': 0},
    's3x2-jump':    {'cx': 3, 'cy': 2, 'pitch': 12, 'jump': 3, 'flags': 0},
    's4x3-flags':   {'cx': 4, 'cy': 3, 'pitch': 16, 'jump': 1, 'flags': 1},
    's2x5-jump':    {'cx': 2, 'cy': 5, 'pitch': 12, 'jump': 7, 'flags': 0x10},
    's2x2-pitch18': {'cx': 2, 'cy': 2, 'pitch': 18, 'jump': 0, 'flags': 0},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    this = blk_alloc(CASE['this_size'])
    pres = blk_alloc(0x40)        # fake CResBitmap (never dereferenced)
    paltbl = blk_alloc(0x40)      # GetColorTable retval (forwarded only)
    sbuf = blk_alloc(0x800)       # surface span
    dbuf = blk_alloc(0x400)       # source bytes
    surf_cell = blk_alloc(4)      # arg: pSurface (pointer cell, 'val')
    pitch_cell = blk_alloc(4)
    data_cell = blk_alloc(4)      # arg: pData (pointer cell, 'val')
    sz = blk_alloc(8)             # const CSize& bmpSize
    jump_cell = blk_alloc(4)
    flags_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('surface', surf_cell, 4, 'val'),
                 ('pitch', pitch_cell, 4, 'val'),
                 ('data', data_cell, 4, 'val'),
                 ('size', sz, 8, 'ref'),
                 ('jump', jump_cell, 4, 'val'),
                 ('flags', flags_cell, 4, 'val')],
                sents={'rgbTempPal': a['rgbTempPal']})

    import struct

    # CVidBitmap helper pRes at this+0xA4 (exe 0x7CD5FD / ours same
    # member via layout; the static_assert-pinned helper offset).
    m.uc.mem_write(this + 0xA4, struct.pack('<I', pres))
    # pSurface starts mid-buffer; rows walk backward (bottom-up
    # surface), max backward reach (cy-1)*pitch + 4*cx <= 56 bytes.
    m.uc.mem_write(surf_cell, struct.pack('<I', sbuf + 0x400))
    m.uc.mem_write(data_cell, struct.pack('<I', dbuf))
    m.uc.mem_write(sz, struct.pack('<ii', inp['cx'], inp['cy']))
    m.uc.mem_write(pitch_cell, struct.pack('<i', inp['pitch']))
    m.uc.mem_write(jump_cell, struct.pack('<i', inp['jump']))
    m.uc.mem_write(flags_cell, struct.pack('<I', inp['flags']))
    # deterministic source bytes -> palette indices
    m.uc.mem_write(dbuf, bytes((i * 37 + 11) & 0xFF for i in range(0x400)))
    # seed BOTH lanes' rgbTempPal static with the same palette; Realize
    # is stubbed so neither lane writes it (guarded by CASE['image']).
    pal = b''.join(struct.pack('<I', 0xFF000000
                               | ((i * 7 + 3) & 0xFF) * 0x010101)
                   for i in range(256))
    m.uc.mem_write(a['rgbTempPal'], pal)
    m.uc.mem_write(sbuf, b'\0' * 0x800)

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    stub('CResBitmap::GetColorCount', 'gcc', 0, 0, action='plain', ret=4)
    stub('CResBitmap::GetColorTable', 'gct', 0, 0, action='plain',
         ret=paltbl)
    stub('CVidPalette::SetPalette', 'setpal', 3, 12, action='plain')
    stub('CVidPalette::Realize', 'realize', 5, 20, action='plain')

    return m
