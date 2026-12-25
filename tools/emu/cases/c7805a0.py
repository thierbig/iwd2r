"""0x7805A0 CResMosaic::Release(): gives the demand back and, at the last one,
forgets the parse; the result is the store's."""
import struct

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
    crit = g.blob(b'', 0x20)
    g.poke(res + g.off('CRes', 'field_20'), 'I', crit)
    m = g.start([], this=res)
    # Ours locks the embedded CCriticalSection (deliberate DEVIATION); its
    # inlined CSingleLock::Lock dispatches through the crit's vtable
    # (mov eax,[ebx]; push -1; call dword ptr [eax+4] at ours 0x6fcb06).
    # Plant a fake vtable with slots at BOTH layouts' positions (exe
    # +0x0C/+0x14, ours +0x04/+0x08) so the planted bytes match on both
    # sides; rec=False stubs, the calls leave no recorded trace.
    lock_at = g._model('CCriticalSection::Lock', 'thiscall', 1, lambda *_: 1, rec=False)
    unlock_at = g._model('CCriticalSection::Unlock', 'thiscall', 0, lambda *_: 1, rec=False)
    m.uc.mem_write(crit, struct.pack('<8I', 0, lock_at, unlock_at, 0, lock_at, unlock_at, 0, 0))
    return m

