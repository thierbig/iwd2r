"""Emulation case for IcewindMisc::sub_584880 (combat feedback text).

void sub_584880(CGameSprite*, uint strRef, int nNumber)

  gate1 strRef != -1                                   (exe 0x5848A1,
      ours cmp ebx,-1 @0x871f0d)
  gate2 options effect-text-level & 8                  (exe byte [OG+0x4442]
      via [0x8CF6DC]->+0x1C54 @0x5848AA; ours g_pBaldurChitin->GetObjectGame()
      ->GetOptions() then byte [OPT+0x58] @0x871f2a)
  nNumber == 0 -> path A: DisplayTextRef(name, strRef,
      RANGE_COLORS[color], 0xBED7D7, -1, id, id)       (exe queue-adds into
      C+0x4888 via 0x71F820/0x43E0E0; ours 7-arg call 0x676A80)
  else path B: Fetch(strRef) -> skip if text == ""     (exe 0x7E7A54 cdecl
      over real bytes; ours CStringCompare 0x901070 real)
      -> Format "%s (%d)"                              (exe 0x7FAEE8 cdecl
      over seeded MFC pools; ours FormatPrintf 0x9013E0 + compat FormatArg
      shims, both real)
      -> DisplayText(sText, ...)                       (exe 0x71F760/
      0x43DF60; ours 0x676990)

Display-boundary waiver: the exe renders through sprite-this helpers
(0x71F820/0x71F760) plus queue-adds on chitin+0x4888 (0x43E0E0/0x43DF60)
and reads the sprite name *inside* those helpers; ours hoists the name
(GetNameRef/GetName) and calls CBaldurMessage directly.  The display family
is therefore stubbed quiet (inline_ok) on BOTH sides and its semantic
content -- name from the sprite, strRef text, RANGE_COLORS[color],
0xBED7D7, marker -1 (exe reads global 0x84C960 planted -1; ours inlines
-1), id twice -- is pinned by this walkthrough instead of a call compare.
Everything up to the boundary is compared where the harness can see it:
the Fetch call (this=tlk table, strRef, STR_RES target masked) is the one
COMPARED call, and the "" early-out branch is exercised by set
path-b-empty vs path-b-full.

Fixtures:
- all objects are blk-band blobs (COMPARED band); stack-band temps and
  the exe pool band drop from compare.
- the fetched-text blob plants a fake CString header at TXT+0 (refcount 0)
  so the real dtors on both sides decrement [TXTDATA-8] -> -1 and free
  nothing (ours' shared-empty decs -1 -> -2 likewise); the exe's copy of
  the global empty CString 0x8C1758 (BSS, never ctor-run under the emu)
  is planted the same way, and its copy-ctor/dtor pair 1->0 DOES fire
  free -- covered by the kernel32 IAT kit (c585e00).
- ours' GetBaseStats must be stubbed (real body would deref an unplanted
  sprite member); GetId is left real, reading [S+0x5C].
- ours' CSound temp (ctor 0x7D6960 / dtor 0x7D6B70 via ILT 0x407685/
  0x40E0E3) is a dead local; both stubbed quiet so the dtor never walks
  uninitialized stack.
- exe MFC fixed pools seeded orig-only; ours malloc/free/memcpy/memset
  import kit with bump rets (CSTR1), per c585e00.

No ours-side struct offsets pinned: ours' option byte / CDS color byte
offsets live only in ours' compiled code; the case plants the blobs the
stub rets point at.
"""
import struct
from pathlib import Path

CSTR1 = 0x10050000  # ours deep-copy buffers (bump 0x40 strides)
POOL = 0x100A0000   # seeded exe CString fixed-pool free lists (orig only)

CASE = {
    'name': 'IcewindMisc::sub_584880', 'short': 'sub_584880',
    'exe': 0x584880,
    'ours': ('map', '?sub_584880@IcewindMisc@@SAXPAVCGameSprite@@IH@Z'),
    'convention': 'cdecl', 'returns': 'void',
    'this_class': 'IcewindMisc', 'this_size': 0,
    'members': (), 'field_mapped': False, 'vptr_norm': True,
    'extra': {
        # exe side (iwd2.exe literals are allowed)
        'fetch': 0x7941D0,            # CTlkTable::Fetch(ret 8) @0x584963
        'dth': 0x71F820,              # exe display helper @0x58490C
        'qa1': 0x43E0E0,              # exe queue-add @0x584916
        'dtrh': 0x71F760,             # exe display helper @0x5849B9
        'qa2': 0x43DF60,              # exe queue-add @0x5849BF
        # ours side (map symbols)
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gopt_ours': ('map', '?GetOptions@CInfGame@@QAEPAVCGameOptions@@XZ'),
        'gtlk_ours': ('map', '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
        'gmsg_ours': ('map',
                      '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
        'gbs_ours': ('map',
                     '?GetBaseStats@CGameSprite@@QAEPAVCCreatureFileHeader@@XZ'),
        'namea_ours': ('map', '?GetNameRef@CGameSprite@@QAEIXZ'),
        'nameb_ours': ('map', '?GetName@CGameSprite@@QAEABVCString@@XZ'),
        'dt_ours': ('map',
                    '?DisplayText@CBaldurMessage@@QAEHABVCString@@0IIHHH@Z'),
        'dtr_ours': ('map',
                     '?DisplayTextRef@CBaldurMessage@@QAEHIIIIHHH@Z'),
        'csd_ours': ('map', '??0CSound@@QAE@XZ'),
        'dsd_ours': ('map', '??1CSound@@UAE@XZ'),
        'gpc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
    },
}

W = dict(strRef=0x2F3, nNumber=3, gate=8, text='Goblin Warcamp')
SETS = {
    # gate1: strRef == -1 exits before any access -- no calls
    'strref-m1': dict(W, strRef=-1),
    # gate2: effect-text bit clear exits after the options read -- no calls
    'gate-off': dict(W, gate=0),
    # nNumber == 0 -> path A DisplayTextRef (display family quiet: no calls)
    'path-a': dict(W, nNumber=0),
    # path B: fetched text == "" -> skip Format; only Fetch is compared
    'path-b-empty': dict(W, text=''),
    # path B full: Fetch, real ""-compare (different), real Format
    'path-b-full': dict(W),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    # blk-band blobs; allocation order identical on both sides so the
    # planted pointers are cross-side stable
    C = blk_alloc(0x2000)    # CBaldurChitin (exe reads +0x1C54/+0x1CAC)
    OG = blk_alloc(0x4480)   # CInfGame (exe reads options byte +0x4442)
    OPT = blk_alloc(0x100)   # ours standalone CGameOptions (+0x58 byte)
    S = blk_alloc(0x800)     # CGameSprite fixture (+0x5C id, +0x5CA color)
    CDS = blk_alloc(0x100)   # CCreatureFileHeader (+0x26 color, ours)
    TLKB = blk_alloc(0x40)   # CTlkTable
    MSG = blk_alloc(0x40)    # CBaldurMessage
    NAMEB = blk_alloc(0x40)  # name-getter rets (quiet display arg)
    TXT = blk_alloc(0x40)    # fetched text: 12-byte MFC header, data +12
    EMPTY = blk_alloc(0x20)  # shared-empty CString: nil header +0, data +12
    cell_sr = blk_alloc(4)   # 'val' push: strRef
    cell_nn = blk_alloc(4)   # 'val' push: nNumber
    THISD = blk_alloc(0x10)  # dummy this (cdecl free fn; Machine wants one)
    TXTDATA = TXT + 12
    EMPTYDATA = EMPTY + 12
    m = Machine(side, pe, addrs[side], CASE['convention'], THISD, 0x10,
                [('sprite', S, 0x800, 'ref'),
                 ('strref', cell_sr, 4, 'val'),
                 ('nnumber', cell_nn, 4, 'val')])
    m.uc.mem_write(cell_sr, pack('<I', inp['strRef'] & 0xFFFFFFFF))
    m.uc.mem_write(cell_nn, pack('<I', inp['nNumber'] & 0xFFFFFFFF))

    # fetched text with a zeroed 12-byte CStringData header (nRefs/nLen/
    # nAlloc at +0/+4/+8; dtor 0x7FCC1A decrements [data-0xC] via IAT
    # 0x847140) so the real dtor decs TXT+0 0 -> -1 in-blob and frees
    # nothing on both sides
    txt = inp['text'].encode()
    assert len(txt) < 0x30
    m.uc.mem_write(TXT, pack('<III', 0, len(txt), len(txt)))
    m.uc.mem_write(TXTDATA, txt + b'\0')

    if side == 'orig':
        m.uc.mem_write(0x8CF6DC, pack('<I', C))       # g_pBaldurChitin
        m.uc.mem_write(C + 0x1C54, pack('<I', OG))    # inline GetObjectGame
        m.uc.mem_write(C + 0x1CAC, pack('<I', TLKB))  # inline GetTlkTable
        m.uc.mem_write(OG + 0x4442, pack('<B', inp['gate']))
        m.uc.mem_write(0x84C960, pack('<i', -1))      # display marker
        # global empty CString (BSS, ctors never run): data ptr -> EMPTYDATA;
        # MFC's nil guard [0x8C175C] == data-12 makes dtor 0x7FCC1A take
        # je 0x7fcc42 (skip the dec/free), exactly like the real shared nil
        # -- ours never decs its shared empty either, so neither side writes
        m.uc.mem_write(0x8C1758, pack('<I', EMPTYDATA))
        m.uc.mem_write(0x8C175C, pack('<I', EMPTYDATA - 12))
    else:
        m.uc.mem_write(a('gpc'), pack('<I', C))
        m.uc.mem_write(OPT + 0x58, pack('<B', inp['gate']))
        m.uc.mem_write(CDS + 0x26, pack('<B', 3))
    # side-neutral sprite fixtures
    m.uc.mem_write(S + 0x5C, pack('<I', inp['strRef'] & 0xFFFFFFFF))
    m.uc.mem_write(S + 0x5CA, pack('<B', 3))

    # ours only: scratch buffers for real CString work (FormatPrintf etc.)
    malloc_rets = []
    if side == 'ours':
        bump = [CSTR1]

        def alloc():
            v = bump[0]
            bump[0] = v + 0x40
            return v
        malloc_rets = [alloc() for _ in range(12)]

    # orig only: seed the exe's MFC fixed pools (Format 0x7FAEE8 allocates;
    # AllocBuffer pops [pool+0xC], c585e00/c465d50)
    if side == 'orig':
        pools = ((0xa169d0, 0x40, 8), (0xa169a8, 0x80, 2),
                 (0xa16980, 0x100, 2), (0xa16958, 0x200, 2))
        cur = POOL
        for pa, bsz, cnt in pools:
            nodes = [cur + i * bsz for i in range(cnt)]
            for i, node in enumerate(nodes):
                m.uc.mem_write(node, pack('<I', nodes[i + 1] if i + 1 <
                                          len(nodes) else node))
            m.uc.mem_write(pa + 0xC, pack('<I', nodes[0]))
            cur = nodes[-1] + bsz

    def stub(name, addr, conv, nargs, pop, kind='code', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # COMPARED: the single Fetch -- strRef compared, this and STR_RES target
    # masked (exe this = chitin+0x1CAC vs ours TLKB: layout, not semantics;
    # STR_RES lives on each side's own stack); the stub plants the fetched
    # char* into the STR_RES target ([stack slot 1] = TXTDATA) which both
    # sides read back as the text. ret 1 (Fetch's BYTE success) planted equal.
    stub('fetch', a('fetch'), 'thiscall', 2, 8,
         arg_masks=[0, None, 0], rets=[1],
         writes=[(1, [TXTDATA])])

    if side == 'orig':
        # exe display family: quiet (boundary waiver, see docstring)
        stub('dth', a('dth'), 'thiscall', 6, 24, inline_ok=True,
             default={'ret': 0})
        stub('qa1', a('qa1'), 'thiscall', 1, 4, inline_ok=True,
             default={'ret': 0})
        stub('dtrh', a('dtrh'), 'thiscall', 6, 24, inline_ok=True,
             default={'ret': 0})
        stub('qa2', a('qa2'), 'thiscall', 1, 4, inline_ok=True,
             default={'ret': 0})
        # exe CSound ctor 0x7A8BB0 / dtor 0x7A8E20: the function keeps a dead
        # local CSound (ctor'd 0x584931, dtor'd 0x584A0B); its dtor
        # deregisters via the runtime-initialized sound-engine singleton
        # [0x9060ec] (reads [esi+0x3c] at 0x7A8E53 -- NULL in emu). Mirror
        # ours' csd/dsd quiet stubs; the object is unused in between.
        stub('cb', 0x7A8BB0, 'thiscall', 0, 0, inline_ok=True,
             default={'ret': 0})
        stub('cd', 0x7A8E20, 'thiscall', 0, 0, inline_ok=True,
             default={'ret': 0})
    else:
        # ours-only quiet accessors / display entry (no exe counterpart --
        # the exe inlines these reads or renders inside its this-helpers)
        stub('dt', a('dt'), 'thiscall', 7, 28, inline_ok=True,
             default={'ret': 0})
        stub('dtr', a('dtr'), 'thiscall', 7, 28, inline_ok=True,
             default={'ret': 0})
        stub('gog', a('gog'), 'thiscall', 0, 0, inline_ok=True,
             default={'ret': OG})
        stub('gopt', a('gopt'), 'thiscall', 0, 0, inline_ok=True,
             default={'ret': OPT})
        stub('gtlk', a('gtlk'), 'thiscall', 0, 0, inline_ok=True,
             default={'ret': TLKB})
        stub('gmsg', a('gmsg'), 'thiscall', 0, 0, inline_ok=True,
             default={'ret': MSG})
        stub('gbs', a('gbs'), 'thiscall', 0, 0, inline_ok=True,
             default={'ret': CDS})
        stub('namea', a('namea'), 'thiscall', 0, 0, inline_ok=True,
             default={'ret': NAMEB})
        stub('nameb', a('nameb'), 'thiscall', 0, 0, inline_ok=True,
             default={'ret': NAMEB})
        # dead CSound local: never let the real dtor walk uninit stack
        stub('csd', a('csd'), 'thiscall', 0, 0, inline_ok=True,
             default={'ret': 0})
        stub('dsd', a('dsd'), 'thiscall', 0, 0, inline_ok=True,
             default={'ret': 0})

    if side == 'orig':
        # kernel32 IAT kit -- the interlocked pair MUST really bump
        # refcounts or the pool LIFO corrupts a live buffer (c585e00)
        stub('ii', 0x847138, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             action='interlocked_inc')
        stub('id', 0x847140, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             action='interlocked_dec')
        stub('ls', 0x84713C, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             action='strlen')
        stub('ecs', 0x8472CC, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
        stub('lcs', 0x8472C8, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
        stub('dl', 0x7FC984, 'cdecl', 1, 0, inline_ok=True)
    else:
        stub('malloc', a('malloc'), 'cdecl', 1, 0, kind='iat',
             rets=malloc_rets, inline_ok=True)
        stub('free', a('free'), 'cdecl', 1, 0, kind='iat', inline_ok=True,
             default={'ret': 0})
        stub('mcpyiat', a('mcpyiat'), 'cdecl', 3, 0, kind='iat',
             action='copy', inline_ok=True, default={'ret': 0})
        stub('msetiat', a('msetiat'), 'cdecl', 3, 0, kind='iat',
             action='fill', inline_ok=True, default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m
