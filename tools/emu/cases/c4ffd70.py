"""0x4FFD70 CMessageExitStoreMode::Run -- differential emu case.

exe (Ghidra, docs/evidence/4FFD70.md): engine = [baldur+0x3C4] (inline
GetActiveEngine); call [engine vtable+0x2C] (SelectEngine, slot 11 --
ours CBaldurEngine.h '/* 002C */ SelectEngine override' matches) with
arg = world = [baldur+0x1C88] (m_pEngineWorld); then direct call
CScreenWorld::StopStore (0x691B50) with receiver = [baldur+0x1C88].
Ours (src/CMessage.cpp:15139): same two calls, GetActiveEngine is a
real out-of-line accessor on ours (exe inlines the deref) -> ours-side
inline_ok stub; StopStore is non-virtual on both sides, ours' body is
too big to inline so the entry patch intercepts (c427990 precedent for
the GetActiveEngine shape).

Fixture:
- fake engine object: blob with vptr -> fake vtable, ALL 32 slots
  written to one stub lane, so the virtual SelectEngine lands there on
  both sides regardless of exact slot arithmetic.
- SelectEngine stub (thiscall, 1 arg, pop 4) compares the pWarp arg;
  StopStore stub (thiscall, 0 args) compares the receiver.  Both must
  equal the m_pEngineWorld pointer -- allocation order is identical per
  side so the blob addresses compare literally.
- set 2 points [baldur+0x1C88] at a second world blob: proves the args
  are re-read from the field (not stale fixtures); there is no branch
  in either body to flip, so pointer-shape variation is the staleness
  proof.
"""
import struct

EXE_RUN = 0x4FFD70
EXE_G_BALDUR = 0x8CF6DC
EXE_AE = 0x3C4                # CBaldurChitin::m_pActiveEngine (both sides)
EXE_EW = 0x1C88               # CBaldurChitin::m_pEngineWorld (both sides)
EXE_STOPSTORE = 0x691B50      # exe CScreenWorld::StopStore

CASE = {
    'name': 'CMessageExitStoreMode::Run',
    'short': 'msg exitstore run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessageExitStoreMode@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageExitStoreMode',
    'this_size': 0xC,         # 0xC CMessage head, no members
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getae_ours': ('map', '?GetActiveEngine@CBaldurChitin@@QAEPAVCBaldurEngine@@XZ'),
        'stopstore_orig': EXE_STOPSTORE,
        'stopstore_ours': ('map', '?StopStore@CScreenWorld@@QAEXXZ'),
    },
}

SETS = {
    'ok':   dict(which=0),
    'ok-2': dict(which=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0xC)       # CMessageExitStoreMode
    baldur = blk_alloc(0x1C90)
    engine = blk_alloc(0x40)    # fake CBaldurEngine object
    vt = blk_alloc(0x80)        # fake vtable: 32 slots
    vt_se = blk_alloc(0x10)     # stub lane for SelectEngine
    world = [blk_alloc(0x40), blk_alloc(0x40)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])             # Run() takes no stack args

    w = world[inp['which']]
    # globals + field chain: baldur -> engine / world
    m.uc.mem_write(addrs['baldur_' + ('orig' if o else 'ours')],
                   struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_AE, struct.pack('<I', engine))
    m.uc.mem_write(baldur + EXE_EW, struct.pack('<I', w))
    # engine object: vptr -> fake vtable, every slot -> SelectEngine lane
    m.uc.mem_write(engine, struct.pack('<I', vt))
    for slot in range(0, 0x80, 4):
        m.uc.mem_write(vt + slot, struct.pack('<I', vt_se))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # the semantic observable: SelectEngine(pWarp == m_pEngineWorld)
    # then StopStore() on receiver == m_pEngineWorld
    stub('CBaldurEngine::SelectEngine', vt_se, 'thiscall', 1, 4,
         arg_masks=[None, None], default={'ret': 0})
    stub('CScreenWorld::StopStore',
         addrs['stopstore_' + ('orig' if o else 'ours')],
         'thiscall', 0, 0, arg_masks=[None])

    if not o:
        # exe inlines [baldur+0x3C4]; ours uses the real accessor --
        # script it so the SelectEngine receiver compares
        stub('CBaldurChitin::GetActiveEngine', addrs['getae_ours'],
             'thiscall', 0, 0, arg_masks=[None], inline_ok=True,
             default={'ret': engine})
    return m
