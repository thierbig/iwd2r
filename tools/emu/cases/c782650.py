"""CDimm::CDScan (exe 0x782650) - CD-drive availability probe:
BOOL thiscall(USHORT mask).  Saves the current directory (exe:
GetGameBaseFolder 0x7E9BF7, a wrapped current-directory getter; ours:
_getcwd into char[260]); NULL -> UtilAssert(439, ..) exe / (222, ..)
ours @0x7826A9 / 0x4B5835 (both noreturn).  Loop i = 0..7, switch
jump tables 0x782888/98/A8 (ours 0x4B5864/74/84): mask(i) = 2/4/8/0x10
for i<3, else 0.  m = mask(i) & param (exe: and eax,ebp @0x7826E2;
ours and 0x8(%ebp),%eax @0x4B56BB); m == 0 -> skip @0x7826E7/0x4B56C1.
Body: sprintf(buf, "cd%01d:\\", i) (0x7E8317 / ours _sprintf 0x44C740,
add esp,0xc both @0x7826F8/0x4B56DF); CString temp (exe
CString_Construct thiscall @0x782709, ours CString(const char*)
0x906600; ours additionally default-ctors sResolvedFilePath once
@0x4B5666 and dtors it in the epilogue @0x4B580D); ResolveFileName
thiscall 2 pop 8, receiver = [g_pChitin] + 0x1916 (lAliases) both
@0x78272B / 0x4B5700; ret != 1 -> CString_Destruct temp
@0x782742 / 0x4B5711 + resolve-fail ANDNOT arm (3rd jump table
0x7828B8 / 0x4B5894).  Resolve TRUE -> probe _chdir(resolved)
@0x782754 / 0x4B5725: ret == 0 -> OR mask(i) into word
this->field_EA (+0xEA) @0x7827B9.. / 0x4B573D.., nonzero -> AND
~mask(i) @0x782765.. / 0x4B578C.. (mask(i)==0 for i>3 makes both a
no-op: `not eax; and ax,+0xea`).  THEN BOTH SIDES RESTORE INSIDE THE
LOOP: _chdir(saved dir) @0x7827EF / 0x4B57B9; failure ->
UtilAssert(463 / ours 294, "..") @0x78280C / 0x4B584B (in-loop,
noreturn) and the loop tail @0x782849 / 0x4B57FD moves on.  There is
NO final chdir after the loop: the epilogue is the SEH scope-exit
marker (exe mov [esp+0x12c],-1 @0x782857), CString_Destruct, return 1
@0x782871 / 0x4B5812.  So the chdir stub fires TWICE per
masked-and-resolved iteration: probe, restore.
ours ?CDScan@CDimm@@QAEHG@Z 0x4B5630, src/CDimm.cpp:213 (arm-for-arm;
the exe's saved-dir getter 0x7E9BF7 itself resolves to a wrapped
current-directory query, so "cwd in, cwd restored" matches).

Fixture: this = CDimm blob in the COMPARED blk band (field_EA +0xEA
observed, preset per set to prove OR and AND-NOT arms); g_pChitin cell
planted both sides -> chitin band 0x10048000, receiver arg COMPARED
raw (planted base + 0x1916 both sides pins the lAliases offset); all
I/O stubbed on BOTH sides (exe real addresses / ours map+import
symbols), no real filesystem or heap is touched.  ResolveFileName and
chdir rets are scripted per set; chdir's default ret 0 covers every
call a set does not script (scripted rets exhaust to 0 anyway, but
unscripted is clearer).  Ours-only @__security_check_cookie inline_ok
keep_eax (c781E60 precedent).

Waivers:
1. CString ctor/dtor stubs inline_ok on BOTH sides (exe thiscall
   wrappers 0x7FCC88/0x7FCC1A vs ours 0x906600/0x906670/0x9066A0):
   ours has two extra calls (default-ctor + epilogue dtor of
   sResolvedFilePath) the exe lacks, so shape differs; they write
   nothing observable.
2. getcwd (exe 0x7E9BF7 cdecl / ours ('import','_getcwd') IAT) and
   sprintf (exe 0x7E8317 / ours ('map','_sprintf')) COMPARED with the
   buffer arg masked and the format COMPARED BY CONTENT ("cd%01d:\\"
   literal pins at .rdata/.rdata).
3. UtilAssert noreturn on both sides, args masked: the exe's __LINE__
   constants (439/463) differ from ours (222/294) because the sources
   disagree on line numbers; the callee-termination EQUAL proves both
   sides reach the same assert on the same scripted failure.
4. chdir arg masked (points at per-side stack buffers the stubs never
   write); its RETURN is the compared signal.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CDimm::CDScan',
    'short': 'CDimm::CDScan',
    'exe': 0x782650,
    'ours': ('map', '?CDScan@CDimm@@QAEHG@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': ('field_EA',),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getcwd_orig': 0x7E9BF7,   # GetGameBaseFolder(buf, 260) wrapper
        'getcwd_ours': ('import', '_getcwd'),
        'sprintf_orig': 0x7E8317,  # sprintf thunk (cdecl 3)
        'sprintf_ours': ('map', '_sprintf'),
        'csctor_orig': 0x7FCC88,   # CString_Construct thiscall 1
        'csctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'csdef_ours': ('map', '??0CString@@QAE@XZ'),
        'csdtor_orig': 0x7FCC1A,   # CString_Destruct thiscall 0
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'resolve_orig': 0x781AC0,  # CAliasList::ResolveFileName
        'resolve_ours': ('map',
                         '?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z'),
        'chdir_orig': 0x7E9D2A,    # _chdir
        'chdir_ours': ('map', '?iwd2r_chdir@@YAHPBD@Z'),
        'assert_orig': 0x780C00,   # CUtil::UtilAssert (noreturn)
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'u32',
}

# p = the USHORT mask param; fea = preset this->field_EA; resolve = one
# scripted ret per masked iteration; chdir = TWO rets per masked-and-
# resolved iteration (probe, restore - the restore runs inside the loop
# on both sides).  Unscripted stubs keep their default ret 0.
SETS = {
    # all four drives resolve, every chdir succeeds: field_EA 0 -> 0x1E
    # (p=0x1F: mask(i)=2/4/8/0x10 for i<4, so 0xF would gate i3 off)
    'all-ok': dict(p=0x1F, fea=0, resolve=[1, 1, 1, 1]),
    # probe fails i1(7)/i3(9), restores ok: those bits AND-NOTed, i0/i2
    # ORed: 0xFFFF -> 0xFFEB; chdir rets interleave probe,restore x4
    'chdir-fails': dict(p=0x1F, fea=0xFFFF, resolve=[1, 1, 1, 1],
                        chdir=[0, 0, 7, 0, 0, 0, 9, 0]),
    # i1/i2 never resolve: AND-NOT with no chdir call: 0xFFFF -> 0xFFF3
    'resolve-fails': dict(p=0x1F, fea=0xFFFF, resolve=[1, 0, 0, 1]),
    # param 0x4 gates the loop to i1 only; probe fails (5), restore ok:
    # 0xFFFF -> 0xFFFB
    'one-drive-fail': dict(p=0x4, fea=0xFFFF, resolve=[1], chdir=[5, 0]),
    # no mask bits at all: the loop body never runs, field_EA untouched
    'no-bits': dict(p=0x0, fea=0xFFFF),
    # saved-dir getter returns NULL: UtilAssert(439/222) on both sides
    'getcwd-null': dict(p=0x1F, fea=0, getcwd=[0]),
    # restore-chdir fails in i1 (rets probe,restore x2 = [0,0,0,3]):
    # in-loop UtilAssert(463/294) on both sides
    'chdirback-fails': dict(p=0x1F, fea=0, resolve=[1, 1, 1, 1],
                            chdir=[0, 0, 0, 3]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pcell = blk_alloc(4)       # the USHORT mask param, by value
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('p', pcell, 4, 'val')])
    m.uc.mem_write(pcell, pack('<I', inp.get('p', 0)))

    if side == 'ours':
        import layout
        di = layout.our_offsets(pdb, 'CDimm')
        off_ea = di['field_EA'][0]
        assert off_ea == 0xEA
        # exe offset, listing-verified: +0xEA (or/and word [edi+0xea]);
        # lAliases lives at CChitin+0x1916 on BOTH sides
        ci = layout.our_offsets(pdb, 'CChitin')
        assert ci['lAliases'][0] == 0x1916
    else:
        off_ea = 0xEA

    m.uc.mem_write(this + off_ea, pack('<H', inp.get('fea', 0)))

    # g_pChitin -> chitin band (pre-mapped, c789710 pattern); the
    # ResolveFileName receiver is COMPARED raw, so the planted base
    # plus +0x1916 must agree on both sides.
    chitin = 0x10048000
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # Scripted rets bypass default once scripted (Task 184: exhaust -> 0),
    # so a set with no script for a stub must pass NO rets key at all.
    kw_resolve = {'rets': list(inp['resolve'])} if inp.get('resolve') else {}
    kw_chdir = {'rets': list(inp['chdir'])} if inp.get('chdir') else {}
    kw_getcwd = {'rets': [0]} if inp.get('getcwd') else {}

    # COMPARED calls: the drive probe itself.  ResolveFileName's receiver
    # is compared raw (planted chitin + 0x1916 both sides); both pointer
    # args are per-side stack CStrings -> masked.
    stub('CAliasList::ResolveFileName', a('resolve'), 'thiscall', 2, 8,
         arg_masks=[0xFFFFFFFF, 0, 0], default={'ret': 0}, **kw_resolve)
    stub('_chdir', a('chdir'), 'cdecl', 1, 0, arg_masks=[0],
         default={'ret': 0}, **kw_chdir)
    stub('UtilAssert', a('assert'), 'cdecl', 4, 0, arg_masks=[0, 0, 0, 0],
         default={'ret': 0}, noreturn=True)

    # saved-dir getter: buffer arg masked, ret must agree (NULL vs not is
    # the only branch both sides take on it)
    stub('GetGameBaseFolder', a('getcwd'), 'cdecl', 2, 0,
         arg_masks=[0, 0xFFFFFFFF], kind='iat' if side == 'ours' else 'code',
         default={'ret': 0x1000}, **kw_getcwd)
    # sprintf: buffer masked, format compared BY CONTENT
    stub('sprintf', a('sprintf'), 'cdecl', 3, 0, arg_masks=[0, 0, 0xFFFFFFFF],
         arg_cstr=[None, 1, None], default={'ret': 6})
    # CString helpers: shape differs (ours default-ctors + epilogue-dtors
    # sResolvedFilePath) -> inline_ok both sides, writes nothing observed
    stub('CString ctor', a('csctor'), 'thiscall', 1, 4, inline_ok=True,
         default={'ret': 0})
    stub('CString dtor', a('csdtor'), 'thiscall', 0, 0, inline_ok=True,
         default={'ret': 0})
    if side == 'ours':
        stub('CString default ctor', a('csdef'), 'thiscall', 0, 0,
             inline_ok=True, default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m
