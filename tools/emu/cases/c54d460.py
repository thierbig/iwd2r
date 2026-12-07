"""0x54D460 CSwitchCDStatus::Init -- the CD-swap message layout adjuster.

Pure .data arithmetic: reads g_pBaldurChitin [0x8CF6DC] once
(0x54D460 mov eax, [0x8cf6dc]) and the flag dword [eax+0x4A28]
(0x54D465), then

  flag == 0 (je 0x54d52c):  x = (SCREENWIDTH - BASE_W) / 2
                            y = (SCREENHEIGHT - BASE_H) / 2
      0x54D52E mov ax, word [0x85de3c]   (BASE_W: CBaldurChitin::
        DEFAULT_SCREEN_WIDTH, USHORT); same shape for BASE_H at
        0x85de3e; SCREENWIDTH/HEIGHT are the words 0x8ba31c/0x8ba31e
        (CVideo::SCREENWIDTH/HEIGHT); cdq/sub/sar = signed division by
        2, truncating toward zero.
  flag != 0:                double ELEVEN layout globals in place, then
                            x = (SCREENWIDTH >> 1) - BASE_W
                            y = (SCREENHEIGHT >> 1) - BASE_H
      shl dwords: 0x8AE4A0 panel X, 0x8AE4A4 panel Y, 0x8AE4A8 title Y,
        0x8AE4AC line1 Y, 0x8AE4B8 line4 Y, 0x8AE4B4 line3 Y,
        0x8AE4B0 line2 Y, 0x8E0330 textSize[0], 0x8E0324 textY,
        0x8E0320 textX, and 0x54D50B shl dword [0x8e0334] textSize[1].
      The shifts-by-1 use 0x54D4F0/0x54D4FF/0x54D511 shr for the x/y
      halves, i.e. the same words as the flag==0 half.
  tail 0x54D55F..0x54D599: += x -> panel X and textX; += y -> panel Y,
    title Y, line1..line3 Y, textY.  line4 Y is NOT in the tail (it is
    doubled with the rest, then left alone) -- ours' 8 adds match.

EVIDENCE-DOC CORRECTION (recorded here per the c5cbc80 precedent):
docs/evidence/54D460.md's Ghidra decompile shows literals
`(DAT_008ba31c - 800) / 2`.  The exe actually READS word [0x85de3c/e]
(105 reads of 0x85DE3C/E across .text, zero writes; Ghidra folded the
never-written .data-initialized globals into their file values 800/600
at the screenshot it published).  Our port believed the doc and
subtracted literals 800/600; fixed to read
CBaldurChitin::DEFAULT_SCREEN_WIDTH/HEIGHT in 7ccfb17fb -- shape-wise
the exe reads globals exactly like the CBaldurChitin.cpp border-panel
readers do.

No stubs: the exe body and ours have no calls at all (the flag!=0 half
is inlined shifts, the flag==0 half inlined div-by-2; nothing touches
the IAT).

Seeding -- both sides get IDENTICAL explicit values for all watched
globals, because a raw image load is not the real process state here:
the exe's 0x8AE4A0..0x8AE4BB carry .data file values (280/228/276/291/
306/321/10) but 0x8E0320/24/30/34 sit in .bss -- their dynamic
initializers at 0x54D240 (textX/textY) and 0x54D260 (textSize) never
run under emulation, so they load as zeros while ours' statics (all
constant-initialized, therefore in .data) load at their real values.
Seeding models the dynamic initializer's RESULT, which the shipped exe
always has; the `delta` set input shifts every seed to prove += reads
the seeded values rather than the constants.  The words
SCREENWIDTH/HEIGHT and BASE_W/BASE_H are seeded per set as 16-bit
values (mov ax, word [...] reads; both sides' slots are .data/.rdata,
and the emu maps every section writable).  The fake chitin object is a
zeroed BLK block with the flag dword written at the exe offset 0x4A28 /
ours' PDB-resolved field_4A28 -- everything else zero, which Init never
reads.  g_pBaldurChitin's slot is primed pre-start (write hook
registers at start(), so priming is unrecorded).

Watch lane -- CASE['image'] covers exactly the globals Init writes
(panel run 0x8AE4A0..+28 = the seven s_n* ints; textX/textY
0x8E0320..+8; textSize 0x8E0330..+8), ours resolved through the build
PDB's S_LDATA32 records ('sym', ...).  Ours' s_n* statics are TU-local
file-scope, so the PDB lookup is their only address source.  Their VAs
(0xEA55A8..0xEA55D3) were verified contiguous per span, so each watch
compares the same semantic bytes.  Image-region writes stay in the
write-seq with side-specific raw addresses, so the verdict ceiling for
this case is EQUAL(state), which counts as EQUAL; the image lane is the
semantic check and prints one `image <name>: <hex> == <hex>` line per
watched span per set.

No Catch2 test: the s_n* statics are file-scope in CSwitchCDStatus.cpp
-- no engine-level test can observe them, so THIS differential case is
the verification (s06 is the one that fails against the literals the
evidence doc recorded).

Sets are seed-driven; defaults w/h=800/600, base words 800/600,
flag=0, delta=0:
  s01 defaults              identity: x=y=0, nothing moves
  s02 1024x768 flag0        x=112 y=84 added to the 8 tail targets
  s03 flag1                 all 11 doubled, then x=-400 y=-300
  s04 1366x768 flag1        doubled + x=-117 y=-216
  s05 flag2                 nonzero flag -> the same doubled arm
                            (the exe gates on test ecx,ecx)
  s06 base words 640x480    THE literal-vs-global discriminator:
                            x=(800-640)/2=80 y=60 -- the literals
                            800/600 the evidence doc recorded give 0
  s07 829x611 flag0         x=14 y=5 (odd numerator truncates)
  s08 640x480 flag0         x=-80 y=-60 (exact negative results)
  s09 639x479 flag0         -161/2 -> -80, -121/2 -> -60: division
                            truncates TOWARD ZERO (cdq/sub/sar), a
                            floor implementation would give -81/-61
  s10 flag1 delta=0x5555    every seed odd/shifted: doubling proves +=
                            reads the seeds (281<<1=562 ...), then
                            x=112 y=84
"""

from pathlib import Path

import layout

# The exe's .data/.bss addresses (vanilla iwd2.exe, listing-verified).
EXE_PANEL = 0x8AE4A0          # s_nPanelX .. s_nLine4Y (7 dwords, 28 bytes)
EXE_TEXT_XY = 0x8E0320        # s_nTextX, s_nTextY
EXE_TEXT_SIZE = 0x8E0330      # s_nTextSize[2]
EXE_FLAG_OFF = 0x4A28         # [g_pBaldurChitin + 0x4A28]

# The seeds, i.e. the dynamic initializers' results (see docstring):
# panel ints, textX, textY, textSize[0], textSize[1].
SEEDS = (280, 228, 276, 291, 306, 321, 10, 0x23, 0x221, 0x2FD, 0x30)

PANEL_NAMES = ('s_nPanelX', 's_nPanelY', 's_nTitleY', 's_nLine1Y',
               's_nLine2Y', 's_nLine3Y', 's_nLine4Y')

CASE = {
    'name': 'CSwitchCDStatus::Init',
    'short': '0x54D460 Init',
    'exe': 0x54D460,
    'ours': ('map', '?Init@CSwitchCDStatus@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,          # Init ignores `this`; no class layout needed
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'w_orig': 0x8BA31C,
        'w_ours': ('map', '?SCREENWIDTH@CVideo@@2GA'),
        'h_orig': 0x8BA31E,
        'h_ours': ('map', '?SCREENHEIGHT@CVideo@@2GA'),
        'bw_orig': 0x85DE3C,
        'bw_ours': ('map', '?DEFAULT_SCREEN_WIDTH@CBaldurChitin@@2GB'),
        'bh_orig': 0x85DE3E,
        'bh_ours': ('map', '?DEFAULT_SCREEN_HEIGHT@CBaldurChitin@@2GB'),
    },
    'image': [
        {'name': 'panel-run', 'orig': EXE_PANEL,
         'ours': ('sym', 's_nPanelX', 'CSwitchCDStatus'), 'size': 28},
        {'name': 'text-xy', 'orig': EXE_TEXT_XY,
         'ours': ('sym', 's_nTextX', 'CSwitchCDStatus'), 'size': 8},
        {'name': 'text-size', 'orig': EXE_TEXT_SIZE,
         'ours': ('sym', 's_nTextSize', 'CSwitchCDStatus'), 'size': 8},
    ],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    # `this` is a dead 16-byte dummy (thiscall needs the register; Init
    # reads g_pBaldurChitin, not this).  The fake chitin object is a
    # zeroed BLK block just big enough for its flag dword; the freshly
    # mapped BLK region is already zero.
    this = blk_alloc(0x10)
    flag_off = (EXE_FLAG_OFF if side == 'orig' else
                layout.our_offsets(pdb, 'CBaldurChitin')['field_4A28'][0])
    chitin = blk_alloc(flag_off + 4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])

    d = inp.get('delta', 0)
    vals = [v + d for v in SEEDS]

    if side == 'orig':
        sym = {n: EXE_PANEL + 4 * i for i, n in enumerate(PANEL_NAMES)}
        sym['s_nTextX'] = EXE_TEXT_XY
        sym['s_nTextY'] = EXE_TEXT_XY + 4
        sym['s_nTextSize'] = EXE_TEXT_SIZE
    else:
        # TU-local file-scope statics: only the build PDB knows them
        # (same resolver the image lane uses, same cache).
        sym = layout.our_data_symbols(pdb, pe, PANEL_NAMES
                                      + ('s_nTextX', 's_nTextY', 's_nTextSize'),
                                      'CSwitchCDStatus')

    # Everything below is pre-start priming: the write hook registers at
    # start(), so none of it enters the compared write sequences.
    for i, n in enumerate(PANEL_NAMES):
        m.uc.mem_write(sym[n], (vals[i]).to_bytes(4, 'little'))
    m.uc.mem_write(sym['s_nTextX'], vals[7].to_bytes(4, 'little'))
    m.uc.mem_write(sym['s_nTextY'], vals[8].to_bytes(4, 'little'))
    m.uc.mem_write(sym['s_nTextSize'], vals[9].to_bytes(4, 'little')
                   + vals[10].to_bytes(4, 'little'))

    m.uc.mem_write(addrs['w_' + side], (inp.get('w', 800)).to_bytes(2, 'little'))
    m.uc.mem_write(addrs['h_' + side], (inp.get('h', 600)).to_bytes(2, 'little'))
    m.uc.mem_write(addrs['bw_' + side], (inp.get('bw', 800)).to_bytes(2, 'little'))
    m.uc.mem_write(addrs['bh_' + side], (inp.get('bh', 600)).to_bytes(2, 'little'))
    m.uc.mem_write(chitin + flag_off, (inp.get('flag', 0)).to_bytes(4, 'little'))
    m.uc.mem_write(addrs['chitin_' + side], chitin.to_bytes(4, 'little'))
    return m


SETS = {
    's01-defaults': {},
    's02-flag0-1024x768': dict(w=1024, h=768),
    's03-flag1-defaults': dict(flag=1),
    's04-flag1-1366x768': dict(flag=1, w=1366, h=768),
    's05-flag2-nonzero': dict(flag=2),
    's06-base-640x480': dict(bw=640, bh=480),
    's07-flag0-829x611': dict(w=829, h=611),
    's08-flag0-640x480': dict(w=640, h=480),
    's09-flag0-odd-negative': dict(w=639, h=479),
    's10-flag1-seed-delta': dict(flag=1, w=1024, h=768, delta=0x5555),
}
