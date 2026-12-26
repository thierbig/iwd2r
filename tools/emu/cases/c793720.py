"""emu case 0x793720 CVidFont::TextOut
(ours ?TextOut@CVidFont@@QAEHABVCString@@HHABVCRect@@H@Z).

BOOL CVidFont::TextOut(const CString& sString, int x, int y,
const CRect& rClip, INT nSurface) -- thiscall, ret 0x14.  Per-char
sequence renderer: for each byte of the string it drives
CVidCell::SequenceSet twice, then FrameSet (with the DBCS trail-byte
stepping), reads the current frame size / center point, and calls the
virtual CVidCell::Render (vtable slot +8) at x + center.x, advancing
x by size.cx.

exe listing 0x793720..0x79381E: length = [m_pchData-8]
(0x793731), zero/negative -> return TRUE 0x793811; loop 0x793741..:
(1) SequenceSet((BYTE)(b - 1)) 0x7ae290 via `xor cx,cx; mov cl,al;
dec al` (zero-extended, clean 16-bit); (2) SequenceSet((SHORT)b +
(b < 0 ? 0x100 : 0) - 1) 0x793753..6b via `movsx cx, al` (dead high
word after the ecx arithmetic); (3) [g_pChitin+0x1A0] != 0 &&
IsDBCSLeadByte(b) (IAT 0x8472ac) -> edi++ and FrameSet((BYTE)trail -
1) via `movzx dx` (dead high word), else FrameSet(0) 0x793798..a9;
(4) GetCurrentFrameSize(&size, 0) 0x7ad800, GetCurrentCenterPoint
(&pt, 0) 0x7ad520; (5) Render = `call dword ptr [edx + 8]`
0x7937ec with 8 pushes (nSurface, x + pt.x, y, rClip, NULL, 0, 0,
-1), x += size.cx; eax = 1, ret 0x14.

ours (src/CVidFont.cpp) is the same shape; the DBCS trail-byte fix
(trail taken unsigned with index++) noted in docs/evidence/793720.md
is present (`index++; FrameSet((BYTE)sString.GetAt(index) - 1)`).
ours inlines CString GetLength/GetAt (no calls in the compiled body
0x82ca50..) and inlines the render dispatch guard: `mov esi,
[0xecf014]; test esi,esi; je` -- with the backend global null the
guard costs nothing and the classic body runs; the null global needs
no fixture (emu maps .data/.bss zeroed).  The virtual Render slot is
[vt+8] on both sides (ours 0x82cb7b mirrors exe 0x7937ec).

Fixture:
- this = zero-filled 0x500 block with [this] = synthetic vtable
  (kind 'iat' stub at vt+8 = CVidCell::Render, thiscall 8/32).
- [g_pChitin] -> chitin block, [chitin+field_1A0] = inp['dbcs'] (exe
  0x1A0 / ours layout-resolved).
- CString object cell: [cso] = m_pchData = sdata, [sdata-8] = len,
  sdata = inp['text'] bytes (row-4 CString header shape).  Pushed by
  'val' so arg1 = the object address.
- CVidCell members stubbed on both sides (exe literal / ours map):
  SequenceSet, FrameSet (thiscall 1/4, args masked 0xFFFF -- VC6
  pushes the SHORT with dead high-word garbage from the movsx/movzx
  lanes), GetCurrentFrameSize / GetCurrentCenterPoint (thiscall 2/8,
  &size / &pt are per-side stack cells -> arg_masks 0, rets_writes
  push CX=8 / (PX=3, PY=5) through the real pointers).
- IsDBCSLeadByte seam: exe stdcall 1/4 at IAT 0x8472ac, ours cdecl
  1/0 at the win32_stubs wrapper; rets scripted per set (only the
  dbcs set reaches it -- both sides short-circuit on field_1A0).

SETS (stub-driven control flow under test):
- base     "AB", dbcs=0: two chars, IsDBCSLeadByte never called
           (short-circuit), Render x advances 100 -> 108.
- dbcs     dbcs=1, text = [0x82, 0x80, 0x41], IsDBCSLeadByte rets
           [1, 0]: lead byte steps to the trail (FrameSet(0x7f),
           index skip), then 'A' (FLIP: the DBCS trail-byte fix).
- highchar dbcs=0, text = [0xE9]: pins the second SequenceSet sign
           correction ((SHORT)0xE9 -> 0xE8 after +0x100 - 1) and
           the first (BYTE)(0xE9-1) = 0xe8.
- empty    len 0 -> loop body never runs, straight TRUE (FLIP).
- nsurf1   nSurface = 1 -> Render arg1 carries it (FLIP).
"""

import struct

EXE_G_CHITIN = 0x8CF6D8            # g_pChitin
EXE_SEQSET = 0x7AE290              # CVidCell::SequenceSet
EXE_FRAMESET = 0x7ADFF0            # CVidCell::FrameSet
EXE_GETFRAMESIZE = 0x7AD800        # CVidCell::GetCurrentFrameSize
EXE_GETCENTER = 0x7AD520           # CVidCell::GetCurrentCenterPoint
EXE_ISDBCS_IAT = 0x8472AC          # vanilla exe IsDBCSLeadByte IAT slot

CX = 8                             # scripted size.cx (x advance)
PX, PY = 3, 5                      # scripted center point

CASE = {
    'name': 'CVidFont::TextOut',
    'short': 'CVidFont::TextOut',
    'exe': 0x793720,
    'ours': ('map', '?TextOut@CVidFont@@QAEHABVCString@@HHABVCRect@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x500,            # exe sizeof (packed(2)); our_end enlarges
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'seqset': EXE_SEQSET,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset': EXE_FRAMESET,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'getframesize': EXE_GETFRAMESIZE,
        'getframesize_ours': ('map',
                              '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'getcenter': EXE_GETCENTER,
        'getcenter_ours': ('map',
                           '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
        'isdbcs': EXE_ISDBCS_IAT,
        'isdbcs_ours': ('map', '?IsDBCSLeadByte@@YAHE@Z'),
    },
}

SETS = {
    'base':     dict(text=b'AB', dbcs=0, isdb=[0, 0], x=100),
    'dbcs':     dict(text=b'\x82\x80\x41', dbcs=1, isdb=[1, 0], x=100),
    'highchar': dict(text=b'\xe9', dbcs=0, isdb=[0], x=100),
    'empty':    dict(text=b'', dbcs=0, isdb=[], x=100),
    'nsurf1':   dict(text=b'A', dbcs=0, isdb=[0], x=100, nsurface=1),
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    def a(n):
        if side == 'orig' or n + '_ours' not in addrs:
            return addrs[n]
        return addrs[n + '_ours']

    pack = struct.pack
    BLK_PTR[0] = BLK_LO                 # same block addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)              # CVidFont pointee
    vt = blk_alloc(0x20)                # synthetic CVidFont vtable
    chit = blk_alloc(0x400)             # CChitin pointee (fields to +0x1A0)
    cso = blk_alloc(8)                  # CString object: [cso] = m_pchData
    sdata = blk_alloc(0x20)             # string bytes; [sdata-8] = length
    rc = blk_alloc(0x10)                # CRect cell (rClip&, never derefed)
    na = blk_alloc(4)
    xa = blk_alloc(4)
    ya = blk_alloc(4)
    sa = blk_alloc(4)                   # sString cell ('val' = pushed dword)
    ra = blk_alloc(4)                   # rClip cell ('val' = pushed dword)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, CASE['this_size'],
                [('sString', sa, 4, 'val'),
                 ('x', xa, 4, 'val'),
                 ('y', ya, 4, 'val'),
                 ('rClip', ra, 4, 'val'),
                 ('nSurface', na, 4, 'val')])
    m.set_arg('sString', 0, pack('<I', cso))
    m.set_arg('x', 0, pack('<I', inp['x']))
    m.set_arg('y', 0, pack('<I', 50))
    m.set_arg('rClip', 0, pack('<I', rc))
    m.set_arg('nSurface', 0, pack('<I', inp.get('nsurface', 0)))

    # --- planted graph ---
    text = inp['text']
    m.uc.mem_write(cso, pack('<I', sdata))
    m.uc.mem_write(sdata - 8, pack('<i', len(text)))
    m.uc.mem_write(sdata, text + b'\0')
    m.uc.mem_write(rc, pack('<4i', 1, 2, 3, 4))
    m.uc.mem_write(a('gchitin'), pack('<I', chit))
    m.uc.mem_write(
        chit + (0x1A0 if side == 'orig'
                else layout.our_offsets(ctx['pdb'], 'CChitin')['field_1A0'][0]),
        pack('<I', inp['dbcs']))
    # [this] = vptr (exe 0x7937e4 `mov edx,[ecx]`, ours 0x82cb77 same);
    # the Render stub below magic-writes the vt+8 slot
    m.uc.mem_write(this, pack('<I', vt))

    # --- stubs ---
    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # virtual CVidCell::Render via the synthetic vtable (kind 'iat'):
    # 8 pushed args (nSurface, x+pt.x, y, rClip, NULL, 0, 0, -1),
    # callee-pops 32 on both sides
    stub('CVidCell::Render', vt + 8, 'thiscall', 8, 32,
         kind='iat', default={'ret': 1})

    # SHORT-arg CVidCell setters: VC6 pushes the sub-dword param with
    # dead high-word garbage -> mask the arg at SHORT width (index 0 is
    # `this` for thiscall, so the pushed SHORT is index 1)
    stub('CVidCell::SequenceSet', a('seqset'), 'thiscall', 1, 4,
         arg_masks=[None, 0xFFFF], default={'ret': 0})
    stub('CVidCell::FrameSet', a('frameset'), 'thiscall', 1, 4,
         arg_masks=[None, 0xFFFF], default={'ret': 0})

    # &size / &pt are per-side stack cells -> mask the pointer arg (index
    # 1) and push the same values through the real pointers on both sides
    stub('CVidCell::GetCurrentFrameSize', a('getframesize'), 'thiscall',
         2, 8, arg_masks=[None, 0, None],
         default={'ret': 1, 'writes': [[0, [(CX, 4), (0, 4)]]]})
    stub('CVidCell::GetCurrentCenterPoint', a('getcenter'), 'thiscall',
         2, 8, arg_masks=[None, 0, None],
         default={'ret': 1, 'writes': [[0, [(PX, 4), (PY, 4)]]]})

    # IsDBCSLeadByte seam (only reached when field_1A0 != 0 AND the byte
    # is a candidate): exe stdcall import at IAT 0x8472ac, ours cdecl
    # win32_stubs wrapper; rets scripted per set.  The exe spills the
    # byte through a scratch stack dword (0x793785/0x793789) so the push
    # carries garbage above the byte -> mask at BYTE width (non-thiscall
    # on both sides: index 0 is the pushed byte)
    if side == 'orig':
        stub('IsDBCSLeadByte', a('isdbcs'), 'stdcall', 1, 4,
             kind='iat', rets=inp['isdb'], arg_masks=[0xFF],
             default={'ret': 0})
    else:
        stub('IsDBCSLeadByte', a('isdbcs'), 'cdecl', 1, 0,
             rets=inp['isdb'], arg_masks=[0xFF], default={'ret': 0})

    return m
