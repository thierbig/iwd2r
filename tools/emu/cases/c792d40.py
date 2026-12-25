"""0x792D40 CVidFont::GetStringLength(sString, bDemanded): the sum of the
frame widths, a byte per sequence (128 and up from 0x792DD8) and, in the
double-byte versions, the trail byte unsigned as the frame (0x792E12)."""
import gfx_model as gm

STUBS = {'Ex': (0x792E60, '?GetStringLengthEx@CVidFont@@QAEHHABVCString@@E@Z', 'thiscall', 3),
         'Seq': (0x7AE290, '?SequenceSet@CVidCell@@QAEHF@Z', 'thiscall', 1),
         'Frame': (0x7ADFF0, '?FrameSet@CVidCell@@QAEHF@Z', 'thiscall', 1),
         'Size': (0x7AD800, '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z', 'thiscall', 2),
         'LeadOurs': (None, '?IsDBCSLeadByte@@YAHE@Z', 'cdecl', 1)}
CASE = gm.case(0x792D40, '?GetStringLength@CVidFont@@QAEHABVCString@@E@Z', 'CVidFont::GetStringLength',
               'u32', STUBS)
_B = dict(text=b'Icewind', font=b'', dbcs=0, res=1, demanded=0, wide=1)
SETS = {'plain': {}, 'demanded': dict(demanded=1), 'high': dict(text=b'a\x80\xE9\xFF\x01'), 'empty': dict(text=b''),
        'zero-wide': dict(wide=0), 'font-name': dict(font=b'Tahoma', demanded=1), 'font-name-high': dict(font=b'\xFF'),
        'no-res': dict(res=0), 'dbcs-single': dict(dbcs=1), 'dbcs-pair': dict(dbcs=1, text=b'a\x81\xF0b\x9F\x41'),
        'dbcs-one': dict(dbcs=1, text=b'\x81\x01')}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS)
    s16 = lambda v: (v & 0xFFFF) - (v & 0x8000) * 2
    text = g.string(inp['text'])
    g.poke(gm.CHITIN + g.off('CChitin', 'm_sFontName'), 'I', g.read_blob(g.string(inp['font'])))
    g.poke(gm.CHITIN + g.off('CChitin', 'field_1A0'), 'I', inp['dbcs'])
    f = g.blob(b'', 0x600)
    g.poke(f + g.off('CVidFont', 'pRes'), 'I', g.blob(b'res') if inp['res'] else 0)
    at = [0]

    def seq(this, n):
        at[0] = s16(n)
        return 1, [this == f, s16(n)]

    def size(this, out, demanded):
        g.write(out, '2i', (at[0] % 13 + 2) * inp['wide'], 9)
        return 1, [this == f, demanded & 0xFF]
    lead = lambda c: (int((c & 0xFF) in (0x81, 0x9F)), [c & 0xFF])
    g.on('Ex', lambda this, surf, s, d: (321, [this == f, surf, s == text, d & 0xFF]))
    g.on('Seq', seq)
    g.on('Frame', lambda this, n: (1, [this == f, s16(n)]))
    g.on('Size', size)
    g.on('LeadOurs', lead)
    m = g.start([text, inp['demanded']], this=f)
    if side == 'orig':
        g.write(0x8472AC, 'I', g._model('LeadOurs', 'stdcall', 1, lead))
    return m
