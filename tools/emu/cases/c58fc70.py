"""0x58FC70 CVidCell::SetResRef(CResRef const&, BOOL, BOOL, BOOL) -- request
both animation slots and cache the header-empty flag.

exe (listing /tmp/t209/58fc70.txt, ret 0x10): FULLY INLINES both
CResHelper::SetResRef bodies.  Part 1 = CResHelper<CResCell,1000>
(bLoading@0xA4, pRes@0xA8, cResRef@0xAC, nType 0x3E8, bWarning =
stack arg): inline fast compare cNew vs cResRef -> equal jumps to
part 2 (0x58FD54); else cancel chain pRes!=NULL (0x58FC9D) &&
operator!=(&cResRef, &EMPTY 0x8C5CF8) 0x78AB40 && bLoading ->
CRes::CancelRequest 0x77E370; then operator==(&cNew, &EMPTY)
0x78ABB0 (0x58FCCF): empty -> pRes=NULL + cResRef operator=
0x78AD40 (&EMPTY, scratch edx=[esp+0x14]), else CDimm::GetResObject
([g_pChitin 0x8CF6D8]+0x542) 0x786DF0 (0x58FD08): NULL -> pRes=NULL
+ operator= EMPTY arm, else pRes=block, if bSetAutoRequest
([esp+0x24]) bLoading=TRUE + CRes::Request 0x77E610, cResRef=cNew
(operator= 0x78AC30 raw copy, scratch lea eax=[esp+0x14]).  Part 2
= CResHelper<CResCellHeader,1100> at 0xB4/0xB8/0xBC, nType 0x44C,
bWarning = ebp = constant FALSE -- same shape.  Tail (0x58FE25):
if pRes(0xA8) != NULL: operator==(&headerRef, &EMPTY) ->
header block [pRes+0x7E] = result (CRes::m_bCacheHeader);
m_bDoubleSize [this+0xD6] = bDoubleSize always; ret 0x10.
ours (src/CVidCell.cpp SetResRef) is the same shape but calls the
out-of-line CResHelper<T,N>::SetResRef twice -- non-stubbed real
calls are invisible to the compared call list, so the inline-vs-
out-of-line shape difference needs no inline_ok bridging; only the
three shared callees are stubbed (same names both sides) and they
fire at the same callee addresses from whichever body issued them.

CResRef operator==/!=/operator= run REAL on both sides (exe
0x78AB40/0x78ABB0/0x78AC30/0x78AD40 vs ours' out-of-line ops), so
refs are planted UPPERCASE <= 7 chars NUL-padded (exe's 0x78AD40
toupper arm is identity on them) and the exe EMPTY global 0x8C5CF8
stays as the loader's zero page -- the machine maps the whole PE
span so the virtual-only .bss reads as zeros; ours' "" arm reads
its own zeroed literal.  g_pChitin is left zero on both sides: the
GetResObject receiver is pure pointer arithmetic (base+0x542) and
masked (arg_masks last slot 0).

GetResObject: thiscall, 3 stack args (&cNewResRef masked -- it is
the caller's stack slot, nType 0x3E8/0x44C compared, bWarning
compared -- part 2 must pass the constant FALSE), rets scripted
per set in call order (NULL arms the EMPTY-assign path, a block
arms the Request path).  Request/CancelRequest: thiscall 0 stack
args, receiver compared (the planted pool block address is
identical on both sides), int rets scripted.  pRes blocks carry a
0x77 sentinel at +0x7E so the tail's m_bCacheHeader store is a
visible 0-over-sentinel, not an invisible 0-over-0.
Ours-side offsets asserted via layout against the exe literals
(0xA4/0xA8/0xAC helper base, 0xB4/0xB8/0xBC m_header, 0xD6
m_bDoubleSize, CResCell::m_bCacheHeader 0x7E).
Sets: sr-same, sr-empty-new, sr-fresh, sr-noauto, sr-missing,
sr-cancel, sr-part2skip; 2026-12-29 second read (whole listing
against src/CRes.h:93 and src/CVidCell.cpp:4499: same shape): the
seven sets never stored m_bCacheHeader = TRUE, never skipped part 1
alone, and never turned a single guard of the cancel chain off --
sr-cachetrue (header slot missing, cell block kept: m_bCacheHeader 1),
sr-part1skip, sr-cnlnoload / sr-cnlnoref / sr-cnlnopRes (no
CancelRequest call), sr-cancel-empty, sr-stayloading (bLoading stays
1 without a Request, m_bDoubleSize = 2), sr-lower (raw copy, no
toupper), sr-tailgarbage (8-byte fast compare vs NUL-stopped
operator!=), sr-bool2 (nonzero BOOLs).  sr-missing is the stub-ret
flip: the first GetResObject returns NULL (EMPTY arm) and the second
a block (assign arm), so each call drives a different branch.
"""

import struct
from pathlib import Path

EXE_RUN = 0x58FC70
EXE_GETRES = 0x786DF0        # CDimm::GetResObject
EXE_REQUEST = 0x77E610       # CRes::Request
EXE_CANCEL = 0x77E370        # CRes::CancelRequest

CASE = {
    'name': 'CVidCell::SetResRef',
    'short': 'VidCell::SetResRef',
    'exe': EXE_RUN,
    'ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0xE0,        # covers m_bDoubleSize 0xD6
    'members': ('m_header', 'm_bDoubleSize'),
    'field_mapped': False,
    'extra': {
        'getres_ours': ('map',
            '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cnl_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
    },
    'returns': 'void',
}


def _refbytes(s):
    b = s.encode() if s else b''
    assert len(b) <= 8, s
    return b.ljust(8, b'\x00')


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CVidCell')
        for nm, x in (('bLoading', 0xA4), ('pRes', 0xA8),
                      ('cResRef', 0xAC), ('m_header', 0xB4),
                      ('m_bDoubleSize', 0xD6)):
            assert co[nm][0] == x, (nm, hex(co[nm][0]))
        assert layout.nested_offset(
            pdb, 'CVidCell', ('m_header', 'bLoading')) == 0xB4
        assert layout.nested_offset(
            pdb, 'CVidCell', ('m_header', 'pRes')) == 0xB8
        assert layout.nested_offset(
            pdb, 'CVidCell', ('m_header', 'cResRef')) == 0xBC
        assert layout.our_offsets(
            pdb, 'CResCell')['m_bCacheHeader'][0] == 0x7E

    this = blk_alloc(CASE['this_size'])
    ha = blk_alloc(0x90)      # CResCell slot block (helper 1 pRes)
    hb = blk_alloc(0x90)      # CResCellHeader slot block (header pRes)
    refblk = blk_alloc(8)
    vals = blk_alloc(12)      # the three BOOL stack args ('val' mode reads
                              # the dword AT the address, so each needs a
                              # planted block, not the raw int)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('cNewResRef', refblk, 8, 'ref'),
                 ('bDoubleSize', vals, 4, 'val'),
                 ('bSetAutoRequest', vals + 4, 4, 'val'),
                 ('bWarningIfMissing', vals + 8, 4, 'val')])

    # ---- this-resident helper state (identical writes both sides) ----
    m.set_this(0xA4, p('<I', inp['b1load']))
    m.set_this(0xA8, p('<I', ha if inp['b1res'] else 0))
    m.set_this(0xAC, _refbytes(inp['r1']))
    m.set_this(0xB4, p('<I', inp['b2load']))
    m.set_this(0xB8, p('<I', hb if inp['b2res'] else 0))
    m.set_this(0xBC, _refbytes(inp['r2']))
    m.set_this(0xD6, p('<I', 0))

    # ---- pRes blocks: sentinel at m_bCacheHeader so the tail store
    # shows up as 0-over-0x77 in the compared heap ----
    for blk in (ha, hb):
        m.uc.mem_write(blk + 0x7E, p('<I', 0x77))

    m.uc.mem_write(refblk, _refbytes(inp['cnew']))
    m.uc.mem_write(vals, p('<III', inp['ds'], inp['auto'], inp['warn']))

    # scripted GetResObject rets: '0' = NULL (EMPTY arm), 'a'/'b' =
    # the pool blocks (assign arm)
    rets = {'0': 0, 'a': ha, 'b': hb}
    getres = [rets[t] for t in inp['getres']]

    for spec in ({'name': 'CDimm::GetResObject', 'kind': 'code',
                  'addr': EXE_GETRES, 'conv': 'thiscall',
                  'nargs': 3, 'pop': 12,
                  'arg_masks': [0, None, None, 0],
                  'default': {'ret': 0}, 'rets': getres},
                 {'name': 'CRes::Request', 'kind': 'code',
                  'addr': EXE_REQUEST, 'conv': 'thiscall',
                  'nargs': 0, 'pop': 0, 'arg_masks': [None],
                  'default': {'ret': 1}, 'rets': list(inp['req'])},
                 {'name': 'CRes::CancelRequest', 'kind': 'code',
                  'addr': EXE_CANCEL, 'conv': 'thiscall',
                  'nargs': 0, 'pop': 0, 'arg_masks': [None],
                  'default': {'ret': 1}, 'rets': list(inp['cnl'])}):
        m.add_stub(spec)
    if side == 'ours':
        for spec in ({'name': 'CDimm::GetResObject', 'kind': 'code',
                      'addr': addrs['getres_ours'], 'conv': 'thiscall',
                      'nargs': 3, 'pop': 12,
                      'arg_masks': [0, None, None, 0],
                      'default': {'ret': 0}, 'rets': getres},
                     {'name': 'CRes::Request', 'kind': 'code',
                      'addr': addrs['req_ours'], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'arg_masks': [None],
                      'default': {'ret': 1}, 'rets': list(inp['req'])},
                     {'name': 'CRes::CancelRequest', 'kind': 'code',
                      'addr': addrs['cnl_ours'], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'arg_masks': [None],
                      'default': {'ret': 1}, 'rets': list(inp['cnl'])}):
            m.add_stub(spec)
    return m


def _s(**kw):
    base = dict(cnew='DEFRES', ds=0, auto=0, warn=0,
                b1res=False, b1load=0, r1='',
                b2res=False, b2load=0, r2='',
                getres=(), req=(), cnl=())
    base.update(kw)
    return base


SET_LIST = (
    # cNew equals both refs -> both inline fast compares take the
    # skip arm; tail still caches header m_bCacheHeader = 0
    ('sr-same', _s(ds=1, b1res=True, r1='DEFRES',
                   b2res=True, b2load=1, r2='DEFRES')),
    # cNew all-zero -> both reset arms (pRes=NULL, cResRef=EMPTY via
    # the operator= EMPTY path); tail pRes==NULL skips the cache
    ('sr-empty-new', _s(cnew='', ds=1, r1='OLDRES', r2='OLDRES',
                        b2load=1)),
    # fresh helpers, auto-request on -> GetResObject+Request per part
    ('sr-fresh', _s(auto=1, getres=('a', 'b'), req=(1, 1))),
    # auto-request off -> refs still assigned, no Request, no bLoading
    ('sr-noauto', _s(auto=0, ds=1, getres=('a', 'b'))),
    # STUB-RET FLIP: first GetResObject NULL (EMPTY arm), second a
    # block (assign arm); bWarning compared 1 vs part-2 constant 0
    ('sr-missing', _s(auto=1, warn=1, getres=('0', 'b'), req=(1,))),
    # pRes + nonempty ref + bLoading -> CancelRequest per part, then
    # re-request on the same blocks
    ('sr-cancel', _s(cnew='NEWREF', auto=1, b1res=True, b1load=1,
                     r1='OLDRES', b2res=True, b2load=1, r2='OLDRES',
                     getres=('a', 'b'), req=(1, 1), cnl=(1, 1))),
    # header ref == cNew -> part 2 fully skipped (one GetResObject)
    ('sr-part2skip', _s(cnew='BBBB', ds=1, auto=0, getres=('0',),
                        r2='BBBB')),
    # header slot's GetResObject gives nothing while the cell slot gets
    # a block -> the tail stores m_bCacheHeader = TRUE (operator== 1)
    ('sr-cachetrue', _s(auto=1, getres=('a', '0'), req=(1,))),
    # cell ref == cNew -> part 1 fully skipped (no new request, the old
    # block and bLoading 1 stay), part 2 runs alone
    ('sr-part1skip', _s(r1='DEFRES', b1res=True, b1load=1, r2='OLDRES',
                        auto=1, getres=('b',), req=(1,))),
    # the cancel chain with one guard off at a time (both parts): not
    # loading, ref already empty, no block -> no CancelRequest, the
    # refs still move to the new name and the blocks to the new ones
    ('sr-cnlnoload', _s(cnew='NEWREF', b1res=True, b1load=0,
                        r1='OLDRES', b2res=True, b2load=0, r2='OLDRES',
                        auto=1, getres=('a', 'b'), req=(1, 1))),
    ('sr-cnlnoref', _s(cnew='NEWREF', b1res=True, b1load=1, b2res=True,
                       b2load=1, auto=1, getres=('a', 'b'),
                       req=(1, 1))),
    ('sr-cnlnopRes', _s(cnew='NEWREF', b1load=1, r1='OLDRES',
                        b2load=1, r2='OLDRES', auto=1,
                        getres=('a', 'b'), req=(1, 1))),
    # cancel first, then the empty new name -> both slots cleared
    ('sr-cancel-empty', _s(cnew='', b1res=True, b1load=1, r1='OLDRES',
                           b2res=True, b2load=1, r2='OLDRES',
                           cnl=(1, 1))),
    # bLoading left at 1 by an earlier request and no auto-request now:
    # stays 1, no Request; bDoubleSize is stored as it comes (not 0/1)
    ('sr-stayloading', _s(ds=2, b1load=1, b2load=1, auto=0,
                          getres=('a', 'b'))),
    # lower-case new name: the fast compares are raw dwords and 0x78AC30
    # copies raw -> the slots hold the lower-case bytes on both sides
    ('sr-lower', _s(cnew='newref', auto=1, getres=('a', 'b'),
                    req=(1, 1))),
    # old refs carry garbage after their NUL: the inline fast compare is
    # 8 raw bytes (0x58FC8D / 0x58FC94), so the same text is NOT equal
    # -> cancel chain + re-request in both slots; operator!=("") stops
    # at the NUL and says non-empty
    ('sr-tailgarbage', _s(cnew='OLDRE', auto=1, b1res=True, b1load=1,
                          r1='OLDRE\0xy', b2res=True, b2load=1,
                          r2='OLDRE\0z9',      getres=('a', 'b'),
                          req=(1, 1), cnl=(1, 1))),
    # BOOLs that are neither 0 nor 1: nonzero is TRUE on both sides
    # (0x58FCB5, 0x58FD2A), bLoading is stored as 1, bDoubleSize as is
    ('sr-bool2', _s(cnew='NEWREF', auto=2, ds=0x100, b1res=True,
                    b1load=5, r1='OLDRES', b2res=True, b2load=7,
                    r2='OLDRES', getres=('a', 'b'), req=(1, 1),
                    cnl=(1, 1))),
)

SETS = dict(SET_LIST)
