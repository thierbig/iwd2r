"""0x51AE40 CGameObject84D624::CGameObject84D624(this, WORD, WORD, WORD)

Evidence docs/evidence/51AE40.md; survey row 12.  Exe body
0x51AE40..0x51C2D3 (switch table at 0x51C2D4).  Ctor: base
CGameObject::CGameObject STUBBED on both sides (void thiscall no-op;
the exe body 0x4C7B30 constructs a member at this+0x20 whose CRT
CString-init chain runs call dword ptr [0x84713C] = unbound KERNEL32
lstrlenA import -> jumps to on-disk .rdata bytes at 0x8607E0 and
faults; ours' parallel subtree hits the same wall via its own UCRT
imports), so the base ctor's contribution stays planted-zero
identically per side and is waived (documented in the evidence doc);
next, CPtrList subobject init
(exe calls its CPtrList ctor at 0x51D480 with blocksize 10 and then
RE-STORES the subobject vptr at this+0x72; ours fully inlines the same
7 dwords with a single vptr store), m_pVidMode =
g_pChitin->pActiveEngine ? ->pVidMode : NULL, m_rBounding = 0,0,0,0
(exe via SetRect IAT stub; ours inlined stores), m_wType/m_nPuffs from
args, m_nPuff=0, m_nGravity=50, then switch(nColorType) picks a
sparkle-colour row (1->5, 2->0, 3->6, 4->1, 5->8, 6->2, 7->7, 8->9,
9->3, 10->4, 11->10, 12->11 -- mapping proven both by reading the 12
jump-table dwords at 0x51c2d4 (all 12 targets match) and at runtime:
one set per row, all 12 arms driven) and a 5-column loop sscanf's
"RGB(%u,%u,%u)" cells out of
g_pBaldurChitin->GetObjectGame()->GetRuleTables().m_tSparkleColors
(CInfGame+0x844 on the exe; live CInfGame::m_ruleTables +
CRuleTables::m_tSparkleColors on ours), packing (b<<16|g<<8|r) into
m_rgbColors[col].  Per-column bounds (col < width && row < height) run
inlined on the exe and via C2DArray::GetAt (real) on ours; out-of-range
columns fall back to the table's default CString cell.

Fixture/stubs: the rule table is planted per side inside one shared
game block (exe table base game+0x844 literal; ours live offsets);
cells are width*height CString slots (char* dwords) into one string
blob, texts RGB(r,g,b) distinct per (row,col) so a wrong row/column
read DIFFs loudly; the default cell is parseable.  Exe sscanf runs real
(static CRT at 0x7E7B99); ours' sscanf is a scripted cdecl stub at
_sscanf (the real body hits the unmapped UCRT import
__stdio_common_vsscanf; pop=0 because cdecl callers pop the args --
pop=20 double-pops and desyncs esp to a garbage final ret): rets_writes
deposit the exact %u triples the
planted cells carry through the three int* stack args, so both sides
end with identical locals and the packing/selection logic stays real.
Ours-only security_check_cookie inline stub; exe-only SetRect iat
write_args stub.  vptr_norm zeroes the per-image vtable fill (subject
vptr at +0 and the +0x72 subobject lane, where the exe's real CPtrList
ctor plus its derived-vptr restore writes the same slots ours' inlined
init fills once).  Expected EQUAL(state) from the two known store-seq
waivers: ours zero-inits m_ptSource (exe leaves it untouched) and the
exe's CPtrList-ctor-plus-vptr-restore writes extra stores vs ours'
inlined init; both leave identical final state.

MEASURED (oracle emu, 2026-12-20): see docs/evidence/51AE40.md.
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CGameObject84D624::CGameObject84D624',
    'short': 'CGameObject84D624 ctor',
    'exe': 0x51AE40,
    'ours': ('map', '??0CGameObject84D624@@QAE@GGG@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject84D624',
    'this_size': 0xD0,
    'members': ('m_objectType', 'm_pos', 'm_posZ', 'm_pArea',
                'm_posVertList', 'm_listType', 'm_id', 'm_pVidMode',
                'm_particleList', 'm_rgbColors', 'm_nFadeHeights',
                'm_rBounding', 'm_wType', 'm_nPuff', 'm_nPuffs',
                'm_ptSource', 'm_nGravity'),
    'field_mapped': True,
    # both ctors store their own image's vtable (subject vptr at +0, and the
    # exe's real CPtrList ctor plus vptr-restore dance at the +0x72
    # subobject) -- normalize the per-image vtable fill
    'vptr_norm': True,
    'extra': {
        'setrect_orig': 0x8474CC,
        'sscanf_ours': ('map', '_sscanf'),
        'basector_orig': 0x4C7B30,
        'basector_ours': ('map', '??0CGameObject@@QAE@XZ'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map',
                         '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'sec_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
}

DEFAULT_TEXT = 'RGB(200,150,100)'
DEFAULT_TRIPLE = (200, 150, 100)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pdb = Path(ctx['pdb'])
    off = ctx['off'][side]

    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x400)
    game = blk_alloc(0x3800)
    engine = blk_alloc(0x10)
    vmode = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nColorType', blk_alloc(4), 4, 'val'),
                 ('wType', blk_alloc(4), 4, 'val'),
                 ('nPuffs', blk_alloc(4), 4, 'val')])
    m.set_arg('nColorType', 0, pack('<I', inp['ct']))
    m.set_arg('wType', 0, pack('<I', inp['wt']))
    m.set_arg('nPuffs', 0, pack('<I', inp['np']))

    m.uc.mem_write(addrs['gbaldur_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))

    if side == 'orig':
        # exe literals: CInfGame::m_pObjectGame / CChitin::pActiveEngine /
        # CWarp::pVidMode / CInfGame::m_ruleTables::m_tSparkleColors /
        # C2DArray::m_pArray/m_default/m_nSizeX/m_nSizeY
        mpog, pae, pvm = 0x1C54, 0x3C4, 4
        tbl = game + 0x844
        c2d = {'m_pArray': (0x18,), 'm_default': (0x1C,),
               'm_nSizeX': (0x20,), 'm_nSizeY': (0x22,)}
    else:
        cb = layout.our_offsets(pdb, 'CBaldurChitin')
        ch = layout.our_offsets(pdb, 'CChitin')
        rt = layout.nested_offset(pdb, 'CInfGame', ('m_ruleTables',))
        ts = layout.our_offsets(pdb, 'CRuleTables')['m_tSparkleColors'][0]
        c2d = layout.our_offsets(pdb, 'C2DArray')
        mpog = cb['m_pObjectGame'][0]
        pae = ch['pActiveEngine'][0]
        pvm = layout.nested_offset(pdb, 'CWarp', ('pVidMode',))
        tbl = game + rt + ts

    m.uc.mem_write(chitin + mpog, pack('<I', game))
    if inp['engine_null']:
        m.uc.mem_write(chitin + pae, pack('<I', 0))
    else:
        m.uc.mem_write(chitin + pae, pack('<I', engine))
        m.uc.mem_write(engine + pvm, pack('<I', vmode))

    # the rule table: cells array of CString slots (char* dwords) into one
    # string blob, plus the default CString cell and the SHORT extents
    row, width, height = inp['row'], inp['w'], inp['h']
    texts = ['RGB({},{},{})'.format(r * 16 + 1, c * 8 + 2, r * 4 + c + 3)
             for r in range(height) for c in range(width)]
    texts.append(DEFAULT_TEXT)
    blob = b''
    strva = []
    for t in texts:
        strva.append(len(blob))
        blob += t.encode() + b'\0'
    strblk = blk_alloc(len(blob))
    m.uc.mem_write(strblk, blob)
    cells = blk_alloc(4 * width * height)
    for i in range(width * height):
        m.uc.mem_write(cells + 4 * i, pack('<I', strblk + strva[i]))
    m.uc.mem_write(tbl + c2d['m_pArray'][0], pack('<I', cells))
    m.uc.mem_write(tbl + c2d['m_default'][0], pack('<I',
                                                   strblk + strva[-1]))
    m.uc.mem_write(tbl + c2d['m_nSizeX'][0], pack('<H', width))
    m.uc.mem_write(tbl + c2d['m_nSizeY'][0], pack('<H', height))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # base CGameObject ctor: void thiscall no-op on BOTH sides (see
    # docstring -- its member-CString CRT chain faults on unbound imports)
    stub('CGameObjectCtor', addrs['basector_' + side], 'thiscall', 0, 0,
         inline_ok=True, default={'ret': 0})

    if side == 'orig':
        stub('SetRect', addrs['setrect_orig'], 'cdecl', 5, 20,
             kind='iat', action='write_args', inline_ok=True)
    else:
        stub('@__security_check_cookie@4', addrs['sec_ours'], 'cdecl',
             0, 0, inline_ok=True, keep_eax=True, default={'ret': 0})
        # scripted sscanf: column order c=0..4; out-of-range columns read
        # the default cell, whose %u triple DEFAULT_TRIPLE mirrors
        triples = [(row * 16 + 1, c * 8 + 2, row * 4 + c + 3)
                   if c < width else DEFAULT_TRIPLE for c in range(5)]
        rw = [[(2, [(r, 4)]), (3, [(g, 4)]), (4, [(b, 4)])]
              for (r, g, b) in triples]
        stub('sscanf', addrs['sscanf_ours'], 'cdecl', 5, 0,
             inline_ok=True, rets_writes=rw, default={'ret': 3})
    return m


def _s(name, ct, wt, np, row, w=8, h=12, engine_null=False):
    return dict(name=name, ct=ct, wt=wt, np=np, row=row, w=w, h=h,
                engine_null=engine_null)


SETS = {
    # nColorType 1 -> row 5, plain full table read
    's01-row5': _s('row5', 1, 1, 25, 5),
    # nColorType 2 -> row 0 (the "< 1" bounds branch)
    's02-row0': _s('row0', 2, 2, 1, 0),
    # nColorType 9 -> row 3
    's03-row3': _s('row3', 9, 4, 10, 3),
    # nColorType 12 -> row 11, needs height >= 12
    's04-row11': _s('row11', 12, 3, 8, 11),
    # no active engine: pActiveEngine NULL -> m_pVidMode NULL path
    's05-engine-null': _s('engnull', 4, 5, 7, 1, engine_null=True),
    # width 2: columns 2..4 fail the per-column width bound -> default cell
    's06-narrow-fallback': _s('narrow', 1, 5, 8, 5, w=2),
    # nColorType 7 -> row 7 (the lea-coded width*7*4 branch)
    's07-row7': _s('row7', 7, 0, 99, 7),
    # the six arms the original 7 sets never drove; each ct's exe row
    # taken from the jump table bytes at 0x51c2d4 (idx 3->0x51b874 row6,
    # 5->0x51bbc4 row8, 6->0x51b224 row2, 8->0x51bd5c row9, 10->0x51b545
    # row4, 11->0x51bef5 row10)
    's08-row6': _s('row6', 3, 6, 1, 6),
    's09-row8': _s('row8', 5, 0, 2, 8),
    's10-row2': _s('row2', 6, 7, 3, 2),
    's11-row9': _s('row9', 8, 1, 4, 9),
    's12-row4': _s('row4', 10, 2, 5, 4),
    's13-row10': _s('row10', 11, 3, 6, 10),
}
