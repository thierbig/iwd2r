"""0x7805A0 CResMosaic::Release(): gives the demand back and, at the last one,
forgets the parse; the result is the store's."""
import gfx_model as gm

# Ours takes the resource lock around the parse and the clearing (a deliberate
# DEVIATION); the lock's own calls are stepped over and not recorded.
STUBS = dict(gm.LOCK_STUBS, Release=(0x787BA0, '?Release@CDimm@@QAEHPAVCRes@@@Z', 'thiscall', 1))
CASE = gm.case(0x7805A0, '?Release@CResMosaic@@QAEHXZ', 'CResMosaic::Release', 'u32', STUBS)
SETS = {f'left{d}': dict(d=d) for d in (-1, 0, 1, 2)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS)
    res = g.res('CResMosaic', demands=9, **dict.fromkeys(('m_bParsed', 'm_pHeader', 'm_pPalettes', 'm_pOffsets', 'm_pTileData'), 0x1234))

    def release(this, r):
        g.write(r + g.off('CRes', 'field_40'), 'i', inp['d'])
        return 77, [this == gm.CHITIN + g.off('CChitin', 'cDimm'), r == res]
    g.on('Release', release)
    return g.start([], this=res)
