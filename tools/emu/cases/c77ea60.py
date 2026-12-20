"""0x77EA60 CResWave::CopyWaveData(void* pWaveData) -- decode or copy the
parsed wave into the caller's buffer.

exe 0x77EA60 (thiscall, one arg, `ret 4`; 203 bytes, complete); ours
src/CResWave.cpp:210 (CopyWaveData).  Walk (listing-verified):
m_pWaveData [edi+0x60] NULL exits eax=0 (0x77ea6b-0x77ea7b);
m_bCompressed [edi+0x50] test 0x77ea7e-0x77ea83 `je 0x77eb0a` picks
the arm.  Compressed arm: FileReaderContext built on the callee stack
-- bytes/current_bytes = m_pWaveData (0x77eaad/0x77eab1 into
[esp+0x2c]/[esp+0x30] at the call's esp) and size = m_nWaveCompressedSize
[edi+0x5C] 0x77ea89->0x77ea94; pushes right-to-left &sampleCount (the
reused arg slot [esp+0x28] lea 0x77ea90), &sampleRate, &channels, &ctx,
then the FileReader function pointer LITERAL 0x77eb30 0x77eaa8, and
calls Create_AudioDecoder 0x7c8350 0x77eab5 (`add esp,0x14` cdecl).
NULL decoder exits 0 WITHOUT Close (0x77eabf-0x77eaca).  Read loop is
once-unrolled in the exe but issues the same call stream as ours'
while: AudioDecoder_Read 0x7c7bc0 (decoder, pWaveData, m_nWaveNormalSize
[edi+0x58] re-read EVERY iteration 0x77eacd/0x77eae3; `add esp,0xc`
cdecl), `je 0x77eaf5` on 0 ends it, each success `add ebx,eax` /
`add ebp,eax` 0x77eadf/0x77eae1 advances the local dst cursor and the
accumulator; AudioDecoder_Close 0x7c82e0 0x77eaf6 (`add esp,4`);
returns ebp.  Uncompressed arm 0x77eb0a: ecx=m_nWaveNormalSize, edi=
pWaveData, esi still m_pWaveData, rep movsd (shr ecx,2) + rep movsb
(and ecx,3), eax=ebp=0 -- the exe returns 0 here, exactly like ours'
memcpy-then-return-nBytesRead.

Stub plan (the compared stream): the three decoder entry points are
stubbed watched cdecl both sides -- Create_AudioDecoder returns a
fixed non-image sentinel handle (never dereferenced; Read/Close are
stubbed too, so the handle is only re-recorded as an argument),
AudioDecoder_Read drives the loop with a scripted `rets` sequence
(N reads then a 0 terminator), Close returns 0.  The pushed FileReader
literal is per-image (exe 0x77eb30 vs ours' map-resolved
?FileReader@@YAHPAX0H@Z), so each Machine carries
sents={'fr': <own FileReader>} and both sides normalize to the same
sentinel token; the four stack-address args (&ctx/&channels/&sampleRate/
&sampleCount) collapse to the stack token by _norm.  Ours-only
substrate, inline_ok so it is harmless if the copy inlines instead:
the uncompressed arm's memcpy as an ('import','memcpy') iat stub with
action='copy' (the exe body has no call there -- rep movs at
0x77eb18/0x77eb1f); ours-only __security_check_cookie.  Copy write
granularity differs by construction there (dword chunks vs one range
store), so that set is expected EQUAL(state).

Sets: 'null-wave' (m_pWaveData NULL: eax=0, no traffic), 'comp-loop'
(two Read successes then 0), 'comp-single' (one Read then 0),
'decoder-null' (Create returns NULL: exit 0, no Read, no Close),
'uncompressed' (odd size 0x123: rep movsd + movsb tail / memcpy).

Precedents: c77e940 (same CResWave fixture and live offsets), c405f60
(scripted `rets` loop driving), c42ffd0 (ours-only iat memcpy
action='copy' inline_ok).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'dec': 0x7C8350,   # Create_AudioDecoder(reader, ctx, ch, rate, count)
    'rd': 0x7C7BC0,    # AudioDecoder_Read(dec, buf, size)
    'cl': 0x7C82E0,    # AudioDecoder_Close(dec)
    'fr': 0x77EB30,    # FileReader(data, buf, size) -- pushed by value
}

OURS = {
    'dec': ('map', '?Create_AudioDecoder@@YAPAU_AudioDecoder@@P6AHPAX0H@Z0PAH22@Z'),
    'rd': ('map', '?AudioDecoder_Read@@YAIPAU_AudioDecoder@@PAXI@Z'),
    'cl': ('map', '?AudioDecoder_Close@@YAXPAU_AudioDecoder@@@Z'),
    'fr': ('map', '?FileReader@@YAHPAX0H@Z'),
    'sec': ('map', '@__security_check_cookie@4'),
    'mcpy': ('import', 'memcpy'),
}

# Fake decoder handle handed out by the Create stub: not an image,
# stack, or blk address on either side, so _norm records it raw -- and
# identical -- for both lanes.  Never dereferenced (Read/Close stubbed).
DECODER = 0x31313000

CASE = {
    'name': 'CResWave::CopyWaveData',
    'short': 'CResWave::CopyWaveData',
    'exe': 0x77EA60,
    'ours': 'CResWave::CopyWaveData',
    'convention': 'thiscall',
    'this_class': 'CResWave',
    'this_size': 0x68,
    'members': ('m_bCompressed', 'm_nWaveNormalSize',
                'm_nWaveCompressedSize', 'm_pWaveData'),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    # Exe member offsets (listing literals) live-checked against ours'
    # PDB before use: m_bCompressed 0x50 (0x77ea7e), m_nWaveNormalSize
    # 0x58 (0x77eacd), m_nWaveCompressedSize 0x5C (0x77ea89),
    # m_pWaveData 0x60 (0x77ea6b).
    off = {'m_bCompressed': 0x50, 'm_nWaveNormalSize': 0x58,
           'm_nWaveCompressedSize': 0x5C, 'm_pWaveData': 0x60}
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ow = layout.our_offsets(pdb, 'CResWave')
        for name, exe_off in off.items():
            assert ow[name][0] == exe_off, (name, ow[name])

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    # Caller's destination buffer (the one stack argument, `ret 4`).
    normal = inp['normal']
    dst = blk_alloc(max(normal, 4))
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('pWaveData', dst, max(normal, 4), 'ref')],
                sents={'fr': a['fr']})
    m.set_arg('pWaveData', 0, struct.pack('<I', dst))

    # Source wave block, seeded when present (NULL for the null-wave
    # set; skipped -- and the pointer left 0 -- for that arm).
    wave = 0
    if not inp['null_wave']:
        wave = blk_alloc(0x40)
        m.uc.mem_write(wave, bytes(range(0x40)))
    m.set_this(off['m_bCompressed'],
               struct.pack('<I', 1 if inp['compressed'] else 0))
    m.set_this(off['m_nWaveNormalSize'], struct.pack('<I', normal))
    m.set_this(off['m_nWaveCompressedSize'],
               struct.pack('<I', inp['comp_size']))
    m.set_this(off['m_pWaveData'], struct.pack('<I', wave))

    # --- watched callees (the compared stream) --------------------------
    if not inp['null_wave'] and inp['compressed']:
        dec_ret = 0 if inp['dec_null'] else DECODER
        m.add_stub({'name': 'Create_AudioDecoder', 'kind': 'code',
                    'addr': a['dec'], 'conv': 'cdecl', 'nargs': 5,
                    'pop': 0, 'default': {'ret': dec_ret}})
        if not inp['dec_null']:
            m.add_stub({'name': 'AudioDecoder_Read', 'kind': 'code',
                        'addr': a['rd'], 'conv': 'cdecl', 'nargs': 3,
                        'pop': 0, 'rets': list(inp['reads'])})
            m.add_stub({'name': 'AudioDecoder_Close', 'kind': 'code',
                        'addr': a['cl'], 'conv': 'cdecl', 'nargs': 1,
                        'pop': 0, 'default': {'ret': 0}})

    # --- invisible substrate -------------------------------------------
    if side == 'ours':
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': a['sec'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'keep_eax': True,
                    'inline_ok': True})
        if not inp['compressed'] and not inp['null_wave']:
            m.add_stub({'name': 'memcpy (iat)', 'kind': 'iat',
                        'addr': a['mcpy'], 'conv': 'cdecl', 'nargs': 3,
                        'pop': 0, 'action': 'copy',
                        'default': {'ret': 0}, 'inline_ok': True})

    return m


SETS = {
    # m_pWaveData NULL: eax=0 straight out, no traffic at all.
    'null-wave': dict(null_wave=True, compressed=False, dec_null=False,
                      reads=(), normal=0x40, comp_size=0),
    # Compressed, two successful Reads then the 0 terminator.
    'comp-loop': dict(null_wave=False, compressed=True, dec_null=False,
                      reads=(0x1000, 0x800, 0), normal=0x4000,
                      comp_size=0x2000),
    # Compressed, one successful Read then 0.
    'comp-single': dict(null_wave=False, compressed=True, dec_null=False,
                        reads=(0x2000, 0), normal=0x4000,
                        comp_size=0x2000),
    # Create_AudioDecoder yields NULL: exit 0, no Read, no Close.
    'decoder-null': dict(null_wave=False, compressed=True, dec_null=True,
                         reads=(), normal=0x4000, comp_size=0x2000),
    # Uncompressed odd-size copy: exe rep movsd+movsb vs ours memcpy;
    # write granularity differs by construction -> EQUAL(state).
    'uncompressed': dict(null_wave=False, compressed=False,
                         dec_null=False, reads=(), normal=0x123,
                         comp_size=0),
}
