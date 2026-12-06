"""0x77E8A0 CResWave::ParseNormalWave(void* pData).

exe body (0x77e8a0..0x77e930, disassembled for this case; both review fixes
recorded in docs/evidence/77E8A0.md are visible in the machine code):
    eax = pData
    edx = [eax]      cmp 0x46464952 ('RIFF') jne FALSE 0x77e922
    esi = [eax+4]    riffSize
    eax = pData+0xC  first chunk header; edi = [eax] = 'WAVE'
                     cmp 0x45564157 jne FALSE
    edi = esi+eax-4  (0x77e8c6) pEnd = pData + 8 + riffSize -- the RIFF
                     size field folded into the header offset, exactly the
                     `pBytes + 8 + riffSize` our tree was corrected to
    cmp eax,edi jae FALSE   (0x77e8cc) loop-entry guard
  loop top 0x77e8ce: esi = chunk type, edx = chunk length,
    eax += 8 -> eax IS the chunk data start from here on
    'fmt ' (0x20746d66) -> 0x77e902:
        if [ecx+0x64] m_pWaveFormatEx set -> advance
        cmp edx,0xe jb FALSE     length floor = 14 = sizeof(WAVEFORMAT),
                                 checked BEFORE the store
        [ecx+0x64] = eax; if [ecx+0x60] m_pWaveData set -> TRUE 0x77e929
    'data' (0x61746164) -> 0x77e8e9:
        if [ecx+0x60] m_pWaveData set -> advance (sizes untouched)
        [ecx+0x60] = eax; [ecx+0x58] = edx; [ecx+0x5c] = edx;
        if old [ecx+0x64] set -> TRUE
    advance 0x77e918: eax += (edx+1) & ~1  -- from the DATA start, i.e.
        chunk-header + 8 + padded length, the second review fix
    cmp eax,edi jb loop top
  FALSE exit 0x77e922 xor eax,eax ret 4; TRUE exit 0x77e929 mov eax,1 ret 4.
  m_bParsed is NOT written here (the caller Parse/Demand owns it on both
  sides).

ours (src/CResWave.cpp:109, ?ParseNormalWave@CResWave@@QAEHPAX@Z,
0x6f1630 in the reference build): same walk -- memcmp("RIFF"/"WAVE")
inlined by MSVC into direct dword compares against the same immediates,
pEnd = pBytes + 8 + [pBytes+4] (`lea/add` at 0x6f164d..53), fmt floor
`cmp esi,0xe jb` before the store, data arm stores pCurr+8 and both
sizes then early-TRUEs on the pre-found format pointer, advance
`pCurr += 8 + ((dwLength + 1) & ~1)` from the chunk header.  Register/
flag plumbing differs (ours spills dwType to [ebp-4] and carries the
early-TRUE condition through the stores; stack traffic, dropped
non-strict) -- observable state is identical.

Stub plan -- NONE.  The exe body has zero call instructions and our
build's compiled body has zero call instructions too (0x6f1630 disasm:
the 4-byte memcmps became immediate compares), so both call streams are
empty; the only memory the function writes is this+0x58..0x67 and its
own stack slot.

Fixture: the RIFF buffer is planted as a 'ref' arg block built in Python
(b'RIFF' + size + b'WAVE' + chunks, odd-length chunks zero-padded to
even -- what the advance expects).  Every set keeps riffSize <= the
real buffer length, so no read runs off the block.  Pointer pre-seeds
(0x11111111 / 0x22222222) are never dereferenced -- the function only
tests them for non-null -- so any constant is safe.

Sets drive: fmt-then-data (early TRUE at data), data-then-fmt with an
ODD data payload (early TRUE at fmt; padded advance over the data
chunk), riff-only and empty-riff (loop-entry jae, fields stay null),
non-RIFF and bad-WAVE magic (FALSE before any chunk read), fmt shorter
than 14 (FALSE, no store), fmt exactly 14 (boundary: stored), duplicate
fmt before data (second fmt must NOT overwrite), and the pre-seeded
both-pointers arms in both chunk orders (no store, pre-seeds survive,
sizes stay null).

Undriven arms, by design: none -- every branch above is hit by at least
one set.
"""

import struct

CASE = {
    'name': 'CResWave::ParseNormalWave',
    'short': 'CResWave::ParseNormalWave',
    'exe': 0x77E8A0,
    'ours': ('map', '?ParseNormalWave@CResWave@@QAEHPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CResWave',
    'this_size': 0x68,
    'members': ('m_nWaveNormalSize', 'm_nWaveCompressedSize',
                'm_pWaveData', 'm_pWaveFormatEx'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def _chunk(ctype, payload):
    ctype = ctype.encode('ascii')
    pad = b'\0' if len(payload) & 1 else b''
    return ctype + struct.pack('<I', len(payload)) + payload + pad


def _riff(chunks, riff_size=None):
    """WAVE file: b'RIFF' + size + b'WAVE' + chunks.  riff_size=0 keeps
    the trailing chunks out of the declared walk (empty-riff set)."""
    body = b'WAVE' + b''.join(chunks)
    size = len(body) if riff_size is None else riff_size
    return b'RIFF' + struct.pack('<I', size) + body


FMT = struct.pack('<HHIIHH', 1, 2, 22050, 44100, 4, 16)      # 16B PCM-ish
FMT14 = struct.pack('<HHIIH', 1, 2, 22050, 44100, 4)         # exactly 14B
DATA = bytes(range(4))
DATA_ODD = bytes(range(5))

SETS = {
    # fmt first: fmt stored, data stored, early TRUE on pre-found fmt ptr
    's01-fmt-then-data': dict(chunks=[('fmt ', FMT), ('data', DATA)]),
    # data first, ODD payload: sizes = 5, padded advance, early TRUE at fmt
    's02-data-then-fmt-odd': dict(chunks=[('data', DATA_ODD), ('fmt ', FMT)]),
    # no chunks at all: pEnd == pCurr at the entry guard, fields stay null
    's03-riff-only': dict(chunks=[]),
    # not RIFF: FALSE at the first dword, nothing read past it
    's04-not-riff': dict(riff=None, junk=b'NOTRIFFxxxx'),
    # RIFF but not WAVE: FALSE at the second dword
    's05-bad-wave': dict(riff=None, wave=b'AVI ', chunks=[('fmt ', FMT)]),
    # fmt length 4 < 14: FALSE BEFORE the m_pWaveFormatEx store
    's06-fmt-too-short': dict(chunks=[('fmt ', b'abcd'), ('data', DATA)]),
    # fmt length exactly 14 = sizeof(WAVEFORMAT): boundary, stored, TRUE
    's07-fmt-exact-14': dict(chunks=[('fmt ', FMT14), ('data', DATA)]),
    # duplicate fmt before data: second fmt hits the advance arm, first
    # pointer survives; odd-length LIST chunk exercises the pad
    's08-duplicate-fmt': dict(chunks=[('fmt ', FMT), ('LIST', b'xyz'),
                                      ('fmt ', FMT), ('data', DATA)]),
    # riffSize 0: pEnd = pData+8, entry jae fires despite a real chunk
    's09-empty-riff': dict(chunks=[('fmt ', FMT)], riff_size=0),
    # both pointers pre-found, fmt chunk first: nothing stored, no early
    # TRUE fires before the walk ends -> FALSE, seeds survive
    's10-preseeded-fmt-first': dict(chunks=[('fmt ', FMT), ('data', DATA)],
                                    seed_data=0x11111111,
                                    seed_fmt=0x22222222),
    # both pointers pre-found, data chunk first: both advance arms ->
    # FALSE, seeds survive, sizes stay null
    's11-preseeded-data-first': dict(chunks=[('data', DATA), ('fmt ', FMT)],
                                     seed_data=0x11111111,
                                     seed_fmt=0x22222222),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx['our_end'])
    this = blk_alloc(size)
    if inp.get('junk') is not None:
        riff = inp['junk']
    else:
        riff = _riff([_chunk(t, p) for t, p in inp.get('chunks', [])],
                     riff_size=inp.get('riff_size'))
        if inp.get('wave') is not None:
            riff = riff.replace(b'WAVE', inp['wave'], 1)
    buf = blk_alloc(len(riff))
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('buf', buf, len(riff), 'ref')])
    m.set_arg('buf', 0, riff)

    for name, val in (('m_pWaveData', inp.get('seed_data')),
                      ('m_pWaveFormatEx', inp.get('seed_fmt'))):
        if val:
            m.set_this(off[name], struct.pack('<I', val))
    return m
