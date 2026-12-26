"""0x77E940 CResWave::ParseCompressedWave(void* pData).

exe body (0x77e940..0x77ea4f, disassembled for this case):
    eax = pData+4; ecx = [pData] cmp 0x43564157 ('WAVC') jne FALSE 0x77e955
    edx = [pData+4] cmp 0x302e3156 ('V1.0') jne FALSE 0x77e966
    -- both memcmps are inlined dword immediates, no call
    ebp = [pData+8]  nNormalSize (0x77e97c)
    ecx = [pData+0xC]   nCompressedSize (0x77e977, spilled [esp+0x1c])
    edx = [pData+0x10]  nOffset (0x77e98b, spilled [esp+0x18])
    di  = WORD[pData+0x14]  nChannels (0x77e98d)
    bx  = WORD[pData+0x16]  nBitsPerSample (0x77e99b)
    ax  = WORD[pData+0x18]  nSamplesPerSec (0x77e99e, WORD load, spilled)
    push 0x12; call 0x7fc95b (operator new, cdecl -- `add esp,4`
    0x77e9ac); [esi+0x64] = result (0x77e9af); NULL would hit
    UtilAssert(0x43d, 0x8b9800, 0x8b9850) at call site 0x77e9c6,
    guarded by `test eax,eax; jne` 0x77e9b2..b4 -- never taken here.
    fills (ecx = [esi+0x64] throughout):
      WORD[+0x00] = 1            WAVE_FORMAT_PCM (0x77e9d1)
      WORD[+0x02] = nChannels    (0x77e9dd)
      DWORD[+0x04] = nSamplesPerSec & 0xffff (0x77e9e4/9f0)
      WORD[+0x0C] = (nBitsPerSample & 0xffff) * (nChannels & 0xffff)
                    >> 3 -- signed-div-8 shape (cdq/and edx,7 0x77e9fd,
                    both words zero-extended so the correction is 0)
      DWORD[+0x08] = DWORD[+0x0C] & 0xffff * nSamplesPerSec (0x77ea13)
      WORD[+0x0E] = nBitsPerSample (0x77ea24)
      WORD[+0x10] = 0            cbSize (0x77ea2f)
    then [esi+0x58] = nNormalSize (0x77ea3b),
         [esi+0x60] = pData + nOffset (0x77ea39/3f),
         [esi+0x5C] = nCompressedSize (0x77ea42), eax = 1 (0x77ea46).
  m_bParsed is NOT written here (the caller Parse/Demand owns it).

ours (src/CResWave.cpp:166, ?ParseCompressedWave@CResWave@@QAEHPAX@Z):
same checks as memcmp!=0 against the same 4-byte literals, same field
reads (WORDS at +20/+22/+24), `new WAVEFORMATEX()`, the same seven
stores, the same three member stores, TRUE.  The UTIL_ASSERT carries
__LINE__ 1085 -- the exe's 0x43d assert first arg -- but is dead here.

Stub plan -- ONE watched callee: operator new (exe 0x7fc95b / ours
??2@YAPAXI@Z), action bump_new so both sides get an identical zeroed
block at an identical address and the WAVEFORMATEX field stores compare
by value.  Ours' value-init zeroing and any security cookie would show
up as writes/inline-ok notes, not calls.

Fixture: the 26-byte WAVC header is planted as a 'ref' arg block
(b'WAVC' + b'V1.0' + III normal/compressed/offset + HHH channels/bits/
samples) plus a data tail; nOffset points inside the buffer in s01 and
is 0 in s02.  No member pre-seeds -- the exe reads no `this` state, it
only stores.

Sets drive: 16-bit stereo happy path (offset 18), 8-bit mono happy path
(offset 0, blockAlign 1), bad WAVC magic (FALSE, no reads past +4), WAVC
with bad version (FALSE), and channels 0xffff / bits 8 / samples 0xffff
(avgBytesPerSec 65535*65535 wraps the dword -- pins the WORD-load
zero-extension on both sides).

Undriven arms, by design: the operator-new-returns-NULL assert arm --
the stub never yields NULL, and the assert's arguments (line 1085 +
per-image string literals 0x8b9800/0x8b9850) cannot match across the
two images.
"""

import struct

EXE = {
    'new': 0x7FC95B,    # exe operator new (call site 0x77e9a7)
}

OURS = {
    'new': ('map', '??2@YAPAXI@Z'),
}

CASE = {
    'name': 'CResWave::ParseCompressedWave',
    'short': 'CResWave::ParseCompressedWave',
    'exe': 0x77E940,
    'ours': ('map', '?ParseCompressedWave@CResWave@@QAEHPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CResWave',
    'this_size': 0x68,
    'members': ('m_nWaveNormalSize', 'm_nWaveCompressedSize',
                'm_pWaveData', 'm_pWaveFormatEx'),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',
}


def _wavc(normal, compressed, offset, ch, bits, samples, payload=b''):
    return (b'WAVC' + b'V1.0'
            + struct.pack('<III', normal, compressed, offset)
            + struct.pack('<HHH', ch, bits, samples) + payload)


SETS = {
    # 16-bit stereo: blockAlign 4, avg 88200, m_pWaveData = buf+18
    's01-16bit-stereo': dict(hdr=_wavc(0x1000, 0x800, 18, 2, 16, 22050,
                                       payload=b'\xaa' * 40)),
    # 8-bit mono at offset 0: blockAlign 1, avg 44100, m_pWaveData = buf
    's02-8bit-mono': dict(hdr=_wavc(0x400, 0x200, 0, 1, 8, 44100,
                                    payload=b'\x77' * 16)),
    # bad WAVC magic: FALSE at the first dword, nothing read past +4
    's03-bad-magic': dict(hdr=b'XAVC' + _wavc(1, 2, 0, 1, 8, 8000)[4:]),
    # WAVC but bad version: FALSE at the second dword
    's04-bad-version': dict(hdr=_wavc(1, 2, 0, 1, 8, 8000)[:4] + b'V2.0'
                            + _wavc(1, 2, 0, 1, 8, 8000)[8:]),
    # channels 0xffff, samples 0xffff: avgBytesPerSec 65535*65535 wraps
    # the dword store -- pins the zero-extended WORD loads both sides
    's05-word-edges': dict(hdr=_wavc(0x1234, 0x5678, 4, 0xFFFF, 8, 0xFFFF,
                                     payload=b'\0' * 8)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    suffix = '_orig' if side == 'orig' else '_ours'
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    buf = blk_alloc(len(inp['hdr']))
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('buf', buf, len(inp['hdr']), 'ref')])
    m.set_arg('buf', 0, inp['hdr'])

    # watched, scripted callee: operator new -- identical zeroed bump
    # block on both sides so the WAVEFORMATEX stores compare by value
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new' + suffix], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    return m
