"""Replay captures on a two-host rig: a Windows host records the original in
Windows Sandbox, a Linux host replays the scenario in our engine and compares
the state dumps.

`tools/oracle.py replay record|compare` drives both sides on one Windows
machine through WSL (wslpath, /mnt/c, cmd.exe interop, one filesystem). A rig
without WSL can still run replays by splitting the two halves, which is what
this module does:

  record (Windows host, native PowerShell/python)
      python tools/rig/replay.py record --tree C:\\wt\\replay \\
          --scenario scenarios/walk_and_talk.txt --out C:\\replay\\runs\\wt
  compare (Linux host, after the recording's dumps are copied to
           RUN/original/)
      python tools/rig/replay.py compare --run /data/replay-runs/wt \\
          --scenario walk_and_talk

The record half mirrors the sandbox half of oracle.record_original: it builds
the .wsb, the read-only tools folder (replay-driver.ps1 + config.json + the
host's DirectPlay files) and runs the injector with the recorder DLL inside a
fresh Windows Sandbox, then copies the recorder's dumps out. The compare half
mirrors oracle.run_ours and oracle.compare_checkpoints/compare_frames: it runs
our engine headless over the same scenario and compares the dumps.

Three things a WSL-less rig has to do itself, and this module encodes:

- Windows Sandbox does not start from an SSH session: SSH runs in session 0
  and the sandbox needs the interactive console session. The record half
  launches it through a one-shot scheduled task with an interactive logon
  token (Register-ScheduledTask -LogonType Interactive + Start-ScheduledTask).
- The sandbox image has no Visual C++ runtime, so injector.exe fails with
  STATUS_DLL_NOT_FOUND (0xC0000135). deploy_runtime() copies the x86 runtime
  DLLs from the host's SysWOW64 beside the build artifacts.
- The sandbox image's DirectPlay DLLs are stubs, so the original's imports
  must be the host's 32-bit files (see tools/winsandbox.py's
  stage_directplay). The record half stages them into the tools folder, as
  replay-driver.ps1 installs them into the sandbox's SysWOW64.

The module keeps the file-format helpers pure (INI rewrite, recorder
environment, driver config, .wsb text, staging plans) so they are testable on
any host; only run_record/run_compare touch a machine.

Standard library only.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

# The sandbox's fixed paths, as winsandbox.replay_folders maps them. The game
# folder keeps its own host path inside the sandbox: its icewind2.ini's
# [Alias] paths name it.
BOX_ORACLE = r'C:\iwd2r\oracle'
BOX_RESULTS = r'C:\iwd2r\results'
BOX_TOOLS = r'C:\iwd2r\tools'
BOX_REPLAY_DIR = BOX_RESULTS + r'\replay'
MEMORY_MB = 4096
# replay-driver.ps1 kills the injector this long after the injector's own
# timeout should have ended the run.
BACKSTOP = 60
# On top of the backstop the host gives the sandbox for booting, running and
# shutting down before it gives up on done.txt.
BOOT_ALLOWANCE = 180
# The sandbox rarely closes within a few seconds of the driver's shutdown;
# a replay's results are complete once done.txt exists (written last).
CLOSE_TIMEOUT = 5
VANILLA_RESOLUTION = '800'
DIRECTPLAY = ('dplayx.dll', 'dpmodemx.dll', 'dpwsockx.dll', 'dplaysvr.exe',
              'dpnet.dll', 'dpnaddr.dll', 'dpnhpast.dll', 'dpnhupnp.dll',
              'dpnlobby.dll', 'dpnsvr.exe')
# The x86 Visual C++ runtime the injector and the recorder link against. The
# sandbox has no redistributable; the host's SysWOW64 copies are deployed
# beside them. vcruntime140_1.dll is x64-only, so it is optional.
VC_RUNTIME = ('msvcp140.dll', 'msvcp140_1.dll', 'msvcp140_2.dll',
              'vcruntime140.dll', 'concrt140.dll',
              'MSVCP140_ATOMIC_WAIT.dll')
SANDBOX_EXE = r'C:\Windows\System32\WindowsSandbox.exe'
CMD_EXE = r'C:\Windows\System32\cmd.exe'
TASKKILL_EXE = r'C:\Windows\System32\taskkill.exe'
TASKLIST_EXE = r'C:\Windows\System32\tasklist.exe'
POWERSHELL = r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
SANDBOX_TASK = 'iwd2r-sandbox'
SANDBOX_PROCESSES = ('WindowsSandbox.exe', 'WindowsSandboxClient.exe',
                     'WindowsSandboxRemoteSession.exe',
                     'WindowsSandboxServer.exe')


# ---------------------------------------------------------------------------
# Pure helpers: the formats the driver and the recorder read


def sandbox_ini(text):
    """icewind2.ini's text set up for a recording: windowed
    (Full Screen=0) at Resolution=VANILLA_RESOLUTION and muted (the sandbox's
    audio device stays, so a volume above 0 would be audible). Raises
    ValueError when a required key is missing rather than guessing where it
    belongs."""
    for key in ('Full Screen', 'Resolution'):
        if not re.search(r'^%s=' % key, text, re.MULTILINE):
            raise ValueError('icewind2.ini has no %s= line' % key)
    text = re.sub(r'^(Full Screen=)[^\r\n]*', r'\g<1>0', text,
                  flags=re.MULTILINE)
    text = re.sub(r'^(Resolution=)[^\r\n]*',
                  r'\g<1>' + VANILLA_RESOLUTION, text, flags=re.MULTILINE)
    return re.sub(r'^(Volume (?:Movie|Music|Voices|Ambients|SFX)=)[^\r\n]*',
                  r'\g<1>0', text, flags=re.MULTILINE)


def recorder_environment(script_win, replay_dir_win, seed, dump_every):
    """The recorder's environment as oracle.recorder_env builds it (sandbox
    paths): the scenario, the dump folder, the seed and the dump interval."""
    return {'IWD2R_SCRIPT': script_win,
            'IWD2R_REPLAY_DIR': replay_dir_win,
            'IWD2R_DUMP_EVERY': str(dump_every),
            'IWD2R_SEED': str(seed)}


def driver_config(injector_win, recorder_win, exe_win, game_win, script_win,
                  seed, dump_every, timeout):
    """config.json for tools/sandbox/replay-driver.ps1, the same fields
    tools/winsandbox.py's replay_driver_config writes. Every path is the
    *sandbox's*: the build is mapped read-only at BOX_ORACLE and the run
    folder's results and tools at BOX_RESULTS/BOX_TOOLS, so the host paths
    would not resolve inside. Only the game stays at its host path, because
    the copy's INI names it."""
    replay_dir = BOX_REPLAY_DIR
    return {
        'injector': injector_win,
        'recorder': recorder_win,
        'exe': exe_win,
        'workdir': game_win,
        'replay_dir': replay_dir,
        'results': BOX_RESULTS,
        'env': recorder_environment(script_win, replay_dir, seed, dump_every),
        'timeout': timeout,
        'backstop': timeout + BACKSTOP,
        'exclusions': [BOX_ORACLE, game_win, BOX_RESULTS],
        'stop_audio': False,
        'directplay': BOX_TOOLS + r'\directplay',
        'shutdown': True,
    }


def wsb_text(folders, logon_command, memory_mb=MEMORY_MB):
    """The .wsb XML text. folders: (host_path, sandbox_path, read_only)."""
    root = ET.Element('Configuration')
    ET.SubElement(root, 'vGPU').text = 'Enable'
    ET.SubElement(root, 'Networking').text = 'Disable'
    ET.SubElement(root, 'MemoryInMB').text = str(memory_mb)
    ET.SubElement(root, 'ClipboardRedirection').text = 'Disable'
    ET.SubElement(root, 'PrinterRedirection').text = 'Disable'
    ET.SubElement(root, 'AudioInput').text = 'Disable'
    ET.SubElement(root, 'VideoInput').text = 'Disable'
    mapped = ET.SubElement(root, 'MappedFolders')
    for host, box, read_only in folders:
        folder = ET.SubElement(mapped, 'MappedFolder')
        ET.SubElement(folder, 'HostFolder').text = host
        ET.SubElement(folder, 'SandboxFolder').text = box
        ET.SubElement(folder, 'ReadOnly').text = \
            'true' if read_only else 'false'
    logon = ET.SubElement(root, 'LogonCommand')
    ET.SubElement(logon, 'Command').text = logon_command
    ET.indent(root)
    return ET.tostring(root, encoding='unicode') + '\n'


def replay_folders(build_host, game_host, out_host):
    """The .wsb mapped folders of a recording: the build and the tools are
    read-only, the game copy and the results are writable."""
    return [(build_host, BOX_ORACLE, True),
            (game_host, game_host, False),
            (out_host + r'\results', BOX_RESULTS, False),
            (out_host + r'\tools', BOX_TOOLS, True)]


def logon_command(tools_win=BOX_TOOLS):
    """The sandbox's logon command: replay-driver.ps1 with the config the
    record half writes into the tools folder."""
    return ('powershell.exe -NoProfile -ExecutionPolicy Bypass -File '
            '%s\\replay-driver.ps1 -Config %s\\config.json'
            % (tools_win, tools_win))


def sandbox_script_path(script_win=BOX_REPLAY_DIR + r'\scenario.txt'):
    """The scenario path inside the sandbox (the recorder's IWD2R_SCRIPT)."""
    return script_win


def staging_plan(source_dir, names):
    """(source, destination-name) pairs for the DLLs a run stages, and the
    names source_dir lacks. Case-insensitive, as the Windows folders are."""
    have = {name.lower(): name for name in os.listdir(source_dir)}
    pairs = []
    missing = []
    for name in names:
        if name.lower() in have:
            pairs.append((os.path.join(source_dir, have[name.lower()]), name))
        else:
            missing.append(name)
    return pairs, missing


def launch_task_command(wsb, user, task=SANDBOX_TASK):
    """The PowerShell that starts Windows Sandbox in the logged-on user's
    session: an interactive scheduled task, because SSH is session 0 and the
    sandbox does not start there. The .wsb path is double-quoted inside the
    single-quoted -Argument value (spaces in a rig path)."""
    return (
        "$a = New-ScheduledTaskAction -Execute '{exe}' -Argument '\"{wsb}\"'; "
        "$p = New-ScheduledTaskPrincipal -UserId '{user}' "
        "-LogonType Interactive -RunLevel Limited; "
        "Register-ScheduledTask -TaskName '{task}' -Action $a -Principal $p "
        "-Force | Out-Null; Start-ScheduledTask -TaskName '{task}'"
        .format(exe=SANDBOX_EXE, wsb=wsb, user=user, task=task))


def build_dir(tree):
    """The runner/replay build folder of a Windows tree (the preset's output
    where injector.exe, recorder.dll and iwd2r_oracle.exe sit)."""
    return os.path.join(tree, 'build', 'windows-msvc-x86', 'oracle',
                        'RelWithDebInfo')


def sandbox_running(listing):
    """Whether a tasklist CSV listing names a sandbox process (tools
    winsandbox.sandbox_running's check, from text so it is testable)."""
    out = listing.lower()
    return any(name.lower() in out for name in SANDBOX_PROCESSES)


# ---------------------------------------------------------------------------
# The Windows half


def run_command(command, **kwargs):
    result = subprocess.run(command, capture_output=True, text=True, **kwargs)
    if result.returncode != 0:
        raise RuntimeError('%s failed (%d): %s %s'
                           % (command[0], result.returncode, result.stdout,
                              result.stderr))
    return result


def deploy_runtime(build, syswow64=r'C:\Windows\SysWOW64'):
    """Copies the x86 Visual C++ runtime DLLs from the host's SysWOW64 beside
    the build's injector.exe: the sandbox image has no redistributable, and
    the injector exits with STATUS_DLL_NOT_FOUND without them."""
    pairs, missing = staging_plan(syswow64, VC_RUNTIME)
    for source, name in pairs:
        shutil.copyfile(source, os.path.join(build, name))
    optional = ('vcruntime140_1.dll',)
    missing = [name for name in missing if name.lower() not in optional]
    if missing:
        raise RuntimeError('the host has no x86 runtime: %s'
                           % ', '.join(missing))
    print('deployed %d runtime DLL(s) into %s' % (len(pairs), build))


def copy_vanilla(vanilla, game, install_hint=None):
    """A writable copy of the verified vanilla folder, its INI paths moved to
    the copy and set up for a recording. The copy is created once; later runs
    only rewrite the INI."""
    if not os.path.isfile(os.path.join(game, 'iwd2.exe')):
        if not os.path.isdir(os.path.dirname(game)):
            os.makedirs(os.path.dirname(game))
        print('copying the vanilla game to %s' % game)
        if os.path.isdir(game):
            shutil.rmtree(game)
        shutil.copytree(vanilla, game)
    names = {name.lower(): name for name in os.listdir(game)}
    if 'icewind2.ini' not in names:
        raise RuntimeError('%s has no icewind2.ini' % game)
    path = os.path.join(game, names['icewind2.ini'])
    with open(path, 'rb') as f:
        text = f.read().decode('latin-1')
    if install_hint:
        text = re.sub(re.escape(install_hint), lambda m: game, text,
                      flags=re.IGNORECASE)
    text = sandbox_ini(text)
    with open(path, 'wb') as f:
        f.write(text.encode('latin-1'))
    return game


def remove_tree(path, attempts=15, delay=2):
    """Remove a run folder. A sandbox that was just closed still holds its
    mapped folders for a few seconds (WinError 32), so the removal retries
    instead of failing the run."""
    for attempt in range(attempts):
        if not os.path.isdir(path):
            return
        try:
            shutil.rmtree(path)
            return
        except PermissionError:
            if attempt + 1 == attempts:
                raise
            time.sleep(delay)


def kill_sandbox():
    for name in SANDBOX_PROCESSES:
        subprocess.run([TASKKILL_EXE, '/IM', name, '/F'],
                       capture_output=True)


def wait_sandbox_gone(timeout=30):
    """Wait until no sandbox process is left. A sandbox that is still
    shutting down keeps its mapped folders and makes the next launch exit at
    once without running its logon command, so a recording starts from a
    clean host."""
    end = time.time() + timeout
    while time.time() < end:
        listing = run_command([TASKLIST_EXE, '/FO', 'CSV', '/NH']).stdout
        if not sandbox_running(listing):
            return True
        time.sleep(2)
    return False


def run_record(args):
    tree = os.path.abspath(args.tree)
    build = os.path.abspath(args.build or build_dir(tree))
    injector = os.path.join(build, 'injector.exe')
    recorder = os.path.join(build, 'recorder.dll')
    for path in (injector, recorder):
        if not os.path.isfile(path):
            sys.exit('replay: no %s; build iwd2r_injector iwd2r_recorder'
                     % path)
    # A relative scenario is looked up in the tree (as tools/oracle.py's
    # scenario_path does), so the command works from any directory.
    script = args.scenario if os.path.isabs(args.scenario) \
        else os.path.join(tree, args.scenario)
    script = os.path.abspath(script)
    if not os.path.isfile(script):
        sys.exit('replay: no scenario %s' % script)
    if args.deploy_runtime:
        deploy_runtime(build, args.syswow64)
    game = copy_vanilla(args.vanilla, args.game, args.install_hint)
    out = os.path.abspath(args.out)
    remove_tree(out)
    results = os.path.join(out, 'results')
    tools = os.path.join(out, 'tools')
    os.makedirs(os.path.join(results, 'replay'))
    os.makedirs(tools)
    shutil.copyfile(script, os.path.join(results, 'replay', 'scenario.txt'))
    config = driver_config(
        BOX_ORACLE + r'\injector.exe', BOX_ORACLE + r'\recorder.dll',
        os.path.join(game, 'iwd2.exe'), game,
        BOX_REPLAY_DIR + r'\scenario.txt', args.seed, args.dump_every,
        args.timeout)
    with open(os.path.join(tools, 'config.json'), 'w') as f:
        json.dump(config, f, indent=1)
    driver = os.path.join(tree, 'tools', 'sandbox', 'replay-driver.ps1')
    if not os.path.isfile(driver):
        sys.exit('replay: no %s' % driver)
    shutil.copy2(driver, os.path.join(tools, 'replay-driver.ps1'))
    directplay = os.path.join(tools, 'directplay')
    os.makedirs(directplay)
    pairs, missing = staging_plan(args.syswow64, DIRECTPLAY)
    if missing:
        sys.exit('replay: the host lacks DirectPlay (%s); enable it under '
                 'Windows Features, Legacy Components' % ', '.join(missing))
    for source, name in pairs:
        shutil.copyfile(source, os.path.join(directplay, name))
    wsb = os.path.join(out, 'run.wsb')
    with open(wsb, 'w', newline='\r\n') as f:
        f.write(wsb_text(replay_folders(build, game, out), logon_command()))
    listing = run_command([TASKLIST_EXE, '/FO', 'CSV', '/NH']).stdout
    if sandbox_running(listing):
        kill_sandbox()
        if not wait_sandbox_gone():
            sys.exit('replay: a Windows Sandbox is still running')
    run_command([POWERSHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass',
                 '-Command',
                 launch_task_command(wsb, args.user or current_user())])
    print('recording %s in a fresh Windows Sandbox' % os.path.basename(script))
    done = os.path.join(results, 'done.txt')
    end = time.time() + args.timeout + BACKSTOP + BOOT_ALLOWANCE
    while not os.path.isfile(done):
        if time.time() > end:
            kill_sandbox()
            wait_sandbox_gone()
            sys.exit('replay: the sandbox wrote no done.txt within %d s'
                     % (args.timeout + BACKSTOP + BOOT_ALLOWANCE))
        time.sleep(2)
    end = time.time() + CLOSE_TIMEOUT
    while time.time() < end:
        time.sleep(1)
    kill_sandbox()
    wait_sandbox_gone()

    def read(name):
        path = os.path.join(results, name)
        if not os.path.isfile(path):
            return ''
        with open(path, 'rb') as f:
            return f.read().decode('latin-1').strip()

    code = read('exitcode.txt')
    error = read('error.txt')
    status = read(os.path.join('replay', 'status.txt'))
    dumps = sorted(name for name in os.listdir(os.path.join(results, 'replay'))
                   if os.path.isfile(os.path.join(results, 'replay', name)))
    print('injector exit code %r, error %r, %d result file(s)'
          % (code or None, error or None, len(dumps)))
    if status:
        print('status: %s' % status.replace('\n', ' '))
    print('original dumps: %s' % os.path.join(results, 'replay'))
    return 0 if code == '0' and not error else 1


def current_user():
    """The interactive user the sandbox task must run as: the SSH token's
    domain\\user, not $env:USERDOMAIN (WORKGROUP on a standalone host)."""
    out = subprocess.run(
        [POWERSHELL, '-NoProfile', '-Command',
         '[System.Security.Principal.WindowsIdentity]::GetCurrent().Name'],
        capture_output=True, text=True).stdout.strip()
    if not out:
        sys.exit('replay: cannot resolve the current user; pass --user')
    return out


# ---------------------------------------------------------------------------
# The Linux half


def load_oracle(root, home, win_home):
    """tools/oracle with the two Windows-only path assumptions pointed at
    this host: IWD2R_WIN_HOME must be set before the import (ORACLE_DIR is
    computed at import), and the copy lives under that folder. The copy is
    ours, so the Windows-drive guard is relaxed."""
    os.environ['IWD2R_HOME'] = home
    os.environ['IWD2R_WIN_HOME'] = win_home
    tools = os.path.join(root, 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import oracle
    oracle.unsafe_target = lambda game, install, *a, **k: None
    oracle.windows_reparse = lambda path: None
    return oracle


def run_compare(args):
    root = os.path.abspath(args.root)
    run_dir = os.path.abspath(args.run)
    original = os.path.join(run_dir, 'original')
    if not os.path.isdir(original):
        sys.exit('replay: %s has no original/ folder; copy the recording '
                 'there first' % run_dir)
    oracle = load_oracle(root, args.home, args.win_home)
    script = oracle.scenario_path(args.scenario)
    actions = oracle.load_actions(script)
    names = [action['name'] for action in actions
             if action['op'] == 'checkpoint']
    screens = oracle.load_screens()
    known = oracle.load_known()
    timeout = oracle.replay_timeout(args.timeout, script)
    exe = args.exe or os.path.join(root, 'build', 'linux-gcc', 'iwd2r')
    if not os.path.isfile(exe):
        sys.exit('replay: no Linux engine at %s' % exe)
    game = oracle.ensure_vanilla()
    oracle.prepare_replay_ini(game)
    print('scenario %s, seed %d, %d checkpoint(s), timeout %d s'
          % (os.path.basename(script), args.seed, len(names), timeout))
    ours = os.path.join(run_dir, 'ours')
    if not os.path.isdir(ours):
        oracle.run_ours(exe, game, script, actions, args.seed, timeout,
                        oracle.REPLAY_DUMP_EVERY, run_dir, 'ours')
    counts = {}
    lines, failures, _ = oracle.compare_checkpoints(
        original, ours, names, screens, known, counts)
    for line in lines:
        print(line)
    frame_lines, frame_failures, _ = oracle.compare_frames(
        original, ours, screens, known, counts)
    frames = len([n for n in os.listdir(original) if n.startswith('frame-')])
    print('frames: %d dump(s), %d failure(s); checkpoints: %d failure(s)'
          % (frames, frame_failures, failures))
    return 0 if failures == 0 and frame_failures == 0 else 1


# ---------------------------------------------------------------------------


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__.split('\n\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    record = sub.add_parser('record',
                            help='record one scenario in Windows Sandbox '
                                 '(Windows host)')
    record.add_argument('--tree', required=True,
                        help='the repository tree the build was made in')
    record.add_argument('--build', help='the build folder (default: the '
                        "tree's windows-msvc-x86 RelWithDebInfo)")
    record.add_argument('--scenario', required=True,
                        help='scenarios/<name>.txt')
    record.add_argument('--out', required=True,
                        help='run folder; receives results/replay and '
                             'tools/ (removed first)')
    record.add_argument('--seed', type=int, default=1)
    record.add_argument('--dump-every', type=int, default=30)
    record.add_argument('--timeout', type=int, default=180)
    record.add_argument('--vanilla', default=r'C:\iwd2r-cos\oracle\game',
                        help='the verified vanilla copy to copy')
    record.add_argument('--game', default=r'C:\iwd2r-cos\replay\game',
                        help='the writable game copy a recording runs')
    record.add_argument('--install-hint',
                        help='the path the copy came from: its INI paths are '
                             'rewritten to --game')
    record.add_argument('--syswow64', default=r'C:\Windows\SysWOW64')
    record.add_argument('--user',
                        help='interactive user for the sandbox task '
                             '(default: the SSH token user)')
    record.add_argument('--no-deploy-runtime', dest='deploy_runtime',
                        action='store_false',
                        help='skip copying the x86 VC runtime beside the '
                             'build')
    record.set_defaults(func=run_record)
    compare = sub.add_parser('compare',
                             help='replay a scenario in our engine and '
                                  'compare it with a recording (Linux host)')
    compare.add_argument('--run', required=True,
                         help='run folder with original/ and for ours/')
    compare.add_argument('--scenario', required=True,
                         help='scenarios/<name>.txt or a path')
    compare.add_argument('--root', default=os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))),
        help='the repository root (default: this module\'s)')
    compare.add_argument('--home', default=os.environ.get(
        'IWD2R_HOME', os.path.expanduser('~/.local/share/iwd2r')),
        help='the data home (the oracle copy is HOME/iwd2r-oracle)')
    compare.add_argument('--win-home', default=os.environ.get(
        'IWD2R_WIN_HOME', os.path.dirname(os.environ.get(
            'IWD2R_HOME', os.path.expanduser('~/.local/share/iwd2r')))),
        help='the parent of the oracle folder (default: HOME\'s parent)')
    compare.add_argument('--exe', help='our engine (default: '
                         'build/linux-gcc/iwd2r)')
    compare.add_argument('--seed', type=int, default=1)
    compare.add_argument('--timeout', type=int, default=None,
                         help='seconds (default: the scenario header)')
    compare.set_defaults(func=run_compare)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
