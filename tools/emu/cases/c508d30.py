"""0x508D30 CMessageStartTextScreen::Run -> void.

Straight-line body (exe listing in docs/evidence/508D30.md; ours
src/CMessage.cpp:23735 -- carries a '// NOTE: Unused.' comment on
sScreen, but the shape matches the exe statement for statement):

    CString sScreen                              exe: INLINED tombstone --
                                                `mov eax,[0x8c1758]` shared
                                                empty-CString global stored
                                                to the stack slot (stack ->
                                                dropped); ours REAL
                                                ??0CString@@QAE@XZ --
                                                ours-only inline_ok
                                                (c4268f0 ctordef rule)
    m_screen.CopyToString(sScreen)               both sides REAL-callable
                                                0x78a9f0 /
                                                ?CopyToString@CResRef@@QBEX
                                                AAVCString@@@Z: receiver =
                                                this+0xC (m_screen, 8-byte
                                                CResRef seed -- COMPARED,
                                                pins the copy source),
                                                arg0 = &sScreen (stack ->
                                                masked)
    g_pBaldurChitin->GetActiveEngine()           exe: INLINED load
                                                *(chitin+0x3C4); ours REAL
                                                trivial leaf
                                                (CBaldurChitin.cpp returning
                                                pActiveEngine) reading the
                                                same planted slot -- both
                                                unstubbed, no stream entry
    ->SelectEngine(m_pEngineChapter)             vcall [vt+0x2C] on the
                                                ENGINE object both sides --
                                                planted fake vtable, shared
                                                STUB_PAGE vstub (c4268f0
                                                idiom; slot parity enforced
                                                by firing).  receiver =
                                                engine, arg0 = chapter,
                                                both COMPARED (blk_addrs
                                                deterministic per side)
    ~CString()                                   exe 0x7fcc1a / ours
                                                ??1CString@@QAE@XZ
                                                (inline_ok: ours may inline
                                                the empty-String dtor)

Comparison surface = stub stream: ctor(ours-only)/CopyToString/
SelectEngine/dtor pairing with the CopyToString RECEIVER compare
(this+0xC = &m_screen, not a temp).  The body is straight-line -- no
branch, so no control-flow-driving stub ret to flip across sets
(c4268f0 precedent); the per-set lane is the m_screen RESREF seed
bytes, which land on the COMPARED this block.

Plants: g_pBaldurChitin -> chitin blk; chitin+0x3C4 (exe literal /
ours via PDB-resolved CChitin::pActiveEngine, static_assert'd
CChitin.h:292) -> engine blk with fake vtbl (slot 0x2C);
chitin+0x1CA0 (exe literal / ours via PDB-resolved
CBaldurChitin::m_pEngineChapter) -> chapter blk; [exe 0x8c1758] = 0
(tombstone read).

Expected verdicts: all sets EQUAL -- same stub stream per side.
"""

import struct
from pathlib import Path

# exe side: frozen.  ours side: vtable slot 0x2C parity enforced by firing.
EXE_VTBL_SLOT = 0x2C         # CBaldurEngine::SelectEngine vtable slot
EXE_G_CHITIN = 0x8CF6DC      # g_pBaldurChitin
EXE_ACTIVE_ENGINE = 0x3C4    # CChitin::pActiveEngine (asserted ours)
EXE_ENGINE_CHAPTER = 0x1CA0  # CBaldurChitin::m_pEngineChapter (asserted ours)
EXE_TOMBSTONE = 0x8C1758     # shared empty-CString global (inlined ctor)
EXE_CTS = 0x78A9F0           # CResRef::CopyToString(CString&)
EXE_DTOR = 0x7FCC1A          # ~CString
SEL_VSTUB = 0x30

CASE = {
    'name': 'CMessageStartTextScreen::Run',
    'short': 'CMessageStartTextScreen-Run',
    'exe': 0x508D30,
    'ours': ('map', '?Run@CMessageStartTextScreen@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageStartTextScreen',
    'this_size': 0x14,   # CMessage 0xC + CResRef m_screen (8) at 0xC
    'members': ('m_screen',),
    'field_mapped': False,
    'extra': {
        'tombstone': EXE_TOMBSTONE,
        'cts': EXE_CTS,
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'dtor': EXE_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'chitin': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    engine = blk_alloc(0x40)
    vt = blk_alloc(0x30)
    chapter = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])
    off = ctx['off'][side]

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(vt + EXE_VTBL_SLOT, struct.pack('<I', STUB_PAGE + SEL_VSTUB))
    m.uc.mem_write(engine, struct.pack('<I', vt))
    m.uc.mem_write(a('chitin'), struct.pack('<I', chitin))
    if side == 'orig':
        assert off['m_screen'] == 0xC  # CResRef m_screen after CMessage base
        m.uc.mem_write(chitin + EXE_ACTIVE_ENGINE, struct.pack('<I', engine))
        m.uc.mem_write(chitin + EXE_ENGINE_CHAPTER,
                       struct.pack('<I', chapter))
        # the inlined default ctor's source: shared empty-CString dword
        m.uc.mem_write(a('tombstone'), struct.pack('<I', 0))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ae = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        chap = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pEngineChapter'][0]
        m.uc.mem_write(chitin + ae, struct.pack('<I', engine))
        m.uc.mem_write(chitin + chap, struct.pack('<I', chapter))
    resref = inp['resref'].encode('latin-1')[:8].ljust(8, b'\0')
    m.set_this(off['m_screen'], resref)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CBaldurEngine::SelectEngine (vcall)',
                'kind': 'code', 'addr': STUB_PAGE + SEL_VSTUB,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the default ctor; ours calls it (inline_ok)
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': a('ctordef'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
    m.add_stub({'name': 'CResRef::CopyToString(CString&)', 'kind': 'code',
                'addr': a('cts'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                # receiver = this+0xC compared; &sScreen is stack -> masked
                'arg_masks': [None, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    return m


W = dict(resref='CHAP01')

SETS = {
    # full stream: ctor(ours) + CopyToString(this+0xC, &sScreen)
    # + SelectEngine(engine, chapter) + ~CString
    'set1-baseline': dict(W),
    # different m_screen seed bytes: copy-source lane flips, stream same
    'set2-alt-resref': dict(W, resref='AR0012'),
    # full-width 8-byte RESREF (no terminator): seed lane only
    'set3-full-width-resref': dict(W, resref='CHAPTER9'),
}
