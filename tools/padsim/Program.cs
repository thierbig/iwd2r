using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.Globalization;
using System.IO;
using System.IO.Pipes;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;

using Nefarius.ViGEm.Client;
using Nefarius.ViGEm.Client.Targets;
using Nefarius.ViGEm.Client.Targets.Xbox360;

namespace padsim;

internal static class Program
{
    private const string DefaultPipe = "iwd2r-padsim";

    // Everything lives beside the tool unless PADSIM_HOME / PADSIM_SHOTS override it.
    private static readonly string HomeDir = ResolveHomeDir();
    private static readonly string DefaultShotsDir = ResolveShotsDir();
    private static readonly string RunLogFile = Path.Combine(HomeDir, "server.log");
    private static readonly string ReadyFile = Path.Combine(HomeDir, "server.ready");

    private static readonly object LogLock = new();
    private static string _logFile = Path.Combine(HomeDir, "padsim.log");

    private static string ResolveHomeDir()
    {
        string env = Environment.GetEnvironmentVariable("PADSIM_HOME");
        if (!string.IsNullOrWhiteSpace(env)) return env;
        string dir = AppContext.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        var info = new DirectoryInfo(dir);
        for (var d = info; d != null; d = d.Parent)
        {
            if (File.Exists(Path.Combine(d.FullName, "padsim.cmd")) || File.Exists(Path.Combine(d.FullName, "padsim.csproj")))
                return d.FullName;
        }
        return info.Name.Equals("dist", StringComparison.OrdinalIgnoreCase) && info.Parent != null
            ? info.Parent.FullName
            : info.FullName;
    }

    private static string ResolveShotsDir()
    {
        string env = Environment.GetEnvironmentVariable("PADSIM_SHOTS");
        if (string.IsNullOrWhiteSpace(env))
            env = Environment.GetEnvironmentVariable("PADSIM_SHOTS_DIR");
        if (!string.IsNullOrWhiteSpace(env)) return env;
        return Path.Combine(HomeDir, "shots");
    }

    public static int Main(string[] args)
    {
        try
        {
            if (args.Length == 0 || IsHelp(args[0]))
            {
                PrintHelp();
                return 0;
            }

            var mode = args[0].ToLowerInvariant();
            if (mode == "serve" || mode == "server" || mode == "daemon")
            {
                string pipe = DefaultPipe;
                for (int i = 1; i + 1 < args.Length; i++)
                    if (args[i] == "--pipe") pipe = args[i + 1];
                return RunServer(pipe);
            }

            if (mode == "status" || mode == "stop" || mode == "quit")
            {
                string pipe = DefaultPipe;
                for (int i = 1; i + 1 < args.Length; i++)
                    if (args[i] == "--pipe") pipe = args[i + 1];
                return Forward(new[] { mode == "status" ? "status" : "shutdown" }, pipe);
            }

            if (mode == "patch")
            {
                // Testing hook: overwrite CurrentControlSet\... not used.
                Console.Error.WriteLine("unknown mode");
                return 2;
            }

            // Client: padsim.cmd "cmds; ..." | padsim.cmd run script.txt | padsim.cmd script.txt
            var commands = ParseSources(args);
            if (commands.Count == 0)
            {
                Console.Error.WriteLine("padsim: no commands");
                return 2;
            }
            string activePipe = DefaultPipe;
            var cleaned = new List<string>();
            for (int i = 0; i < commands.Count; i++)
            {
                if (commands[i].StartsWith("--pipe=", StringComparison.OrdinalIgnoreCase))
                    activePipe = commands[i].Substring("--pipe=".Length);
                else
                    cleaned.Add(commands[i]);
            }
            if (IsServerRunning(activePipe, 800))
                return Forward(cleaned, activePipe);
            return RunLocal(cleaned);
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("padsim: fatal: " + ex.Message);
            return 1;
        }
    }

    private static bool IsHelp(string s) => s is "help" or "-h" or "--help" or "/?";

    private static void PrintHelp()
    {
        Console.WriteLine(@"padsim - virtual Xbox 360 controller + screenshot driver for the iwd2r rig

USAGE (from tools\padsim:  padsim.cmd <args>)
  padsim.cmd serve                     run the persistent virtual-pad server (scheduled task, desktop session)
  padsim.cmd status                    show server/pad state
  padsim.cmd stop                      stop the server (disconnects the virtual pad)
  padsim.cmd run <script.txt>          run commands from a script file
  padsim.cmd ""press A; wait 0.3; release A; shot a""   run inline commands
  padsim.cmd <script.txt>              same as run
  padsim.cmd help

COMMANDS (one per line or separated by ';', comments start with '#' or '//')
  connect                              connect the virtual Xbox 360 pad (Implicit in run/direct mode)
  disconnect                           disconnect the virtual pad
  reset                                release every button and centre sticks/triggers
  press <button> / release <button>
  tap <button> [ms]                    press, wait (default 90 ms), release
  stick <ls|rs> <x> <y>                axes -1..1; +x right, +y down (screen/SDL convention)
  trigger <lt|rt> <0..1>               analog trigger value
  wait <seconds> / sleep <seconds>
  shot <name>                          screenshot primary screen -> shots\<name>.png (or $env:PADSIM_SHOTS)
  log <text>                           print text
  status                               print state

BUTTONS: A B X Y LB RB (L1 R1) LT RT START BACK LS RS (L3 R3)
         DPADUP DPADDOWN DPADLEFT DPADRIGHT (UP DOWN LEFT RIGHT)
         GUIDE
");
    }

    // ---------------------------------------------------------------- script parsing

    private static List<string> ParseSources(string[] args)
    {
        var result = new List<string>();
        var start = 0;
        if (args.Length > 0 && (args[0].Equals("run", StringComparison.OrdinalIgnoreCase) ||
                                args[0] == "-f" || args[0] == "--file"))
            start = 1;
        bool first = true;
        for (int i = start; i < args.Length; i++)
        {
            string a = args[i];
            if (a == "--pipe" && i + 1 < args.Length)
            {
                result.Add("--pipe=" + args[i + 1]);
                i++;
                continue;
            }
            if (first && File.Exists(a))
            {
                result.AddRange(ParseText(File.ReadAllText(a)));
            }
            else
            {
                result.AddRange(ParseText(a));
            }
            first = false;
        }
        return result;
    }

    private static List<string> ParseText(string text)
    {
        var list = new List<string>();
        foreach (var rawLine in text.Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries))
        {
            string line = rawLine;
            int hash = line.IndexOf('#');
            if (hash >= 0) line = line.Substring(0, hash);
            int slashes = line.IndexOf("//", StringComparison.Ordinal);
            if (slashes >= 0) line = line.Substring(0, slashes);
            foreach (var part in line.Split(';'))
            {
                string cmd = part.Trim();
                if (cmd.Length > 0) list.Add(cmd);
            }
        }
        return list;
    }

    // ---------------------------------------------------------------- server

    private static int RunServer(string pipeName)
    {
        LogRun("server starting pipe=" + pipeName + " session=" + System.Diagnostics.Process.GetCurrentProcess().SessionId);
        SetProcessDPIAware();

        using var engine = new PadEngine();
        try
        {
            engine.Connect();
        }
        catch (Exception ex)
        {
            LogRun("connect failed: " + ex);
            Console.Error.WriteLine("padsim serve: connect failed: " + ex.Message);
            return 1;
        }
        LogRun("virtual pad connected");
        try { File.WriteAllText(ReadyFile, $"ready {DateTime.Now:yyyy-MM-dd HH:mm:ss} pid={Environment.ProcessId} pipe={pipeName}\n"); } catch { }

        var stop = new ManualResetEventSlim(false);
        Console.CancelKeyPress += (_, e) => { e.Cancel = true; stop.Set(); };

        while (!stop.IsSet)
        {
            NamedPipeServerStream server;
            try
            {
                server = new NamedPipeServerStream(pipeName, PipeDirection.InOut,
                    NamedPipeServerStream.MaxAllowedServerInstances, PipeTransmissionMode.Byte,
                    PipeOptions.Asynchronous);
            }
            catch (Exception ex)
            {
                LogRun("pipe create failed: " + ex.Message);
                Thread.Sleep(500);
                continue;
            }
            using (server)
            {
                var wait = server.WaitForConnectionAsync();
                while (!wait.Wait(250))
                {
                    if (stop.IsSet) return 0;
                }
                using var reader = new StreamReader(server, new UTF8Encoding(false), false, 4096, true);
                using var writer = new StreamWriter(server, new UTF8Encoding(false), 4096, true) { AutoFlush = true, NewLine = "\n" };
                string line;
                while ((line = reader.ReadLine()) != null)
                {
                    string cmd = line.Trim();
                    if (cmd.Length == 0) continue;
                    if (cmd.Equals("shutdown", StringComparison.OrdinalIgnoreCase) ||
                        cmd.Equals("quit", StringComparison.OrdinalIgnoreCase))
                    {
                        writer.WriteLine("OK shutting down server");
                        LogRun("client: " + cmd + " -> shutting down");
                        engine.Disconnect();
                        stop.Set();
                        break;
                    }
                    string reply;
                    try
                    {
                        bool ok = engine.Execute(cmd, out string detail);
                        reply = (ok ? "OK " : "ERR ") + OneLine(detail);
                    }
                    catch (Exception ex)
                    {
                        reply = "ERR " + OneLine(cmd + ": " + ex.Message);
                    }
                    Log("cmd: " + cmd + " -> " + reply);
                    writer.WriteLine(reply);
                }
            }
        }
        try { File.Delete(ReadyFile); } catch { }
        LogRun("server stopped");
        return 0;
    }

    private static bool IsServerRunning(string pipeName, int timeoutMs)
    {
        try
        {
            using var client = new NamedPipeClientStream(".", pipeName, PipeDirection.InOut);
            client.Connect(timeoutMs);
            return client.IsConnected;
        }
        catch
        {
            return false;
        }
    }

    private static int Forward(IEnumerable<string> commands, string pipeName)
    {
        NamedPipeClientStream client;
        try
        {
            client = new NamedPipeClientStream(".", pipeName, PipeDirection.InOut);
            client.Connect(1500);
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("padsim: no server on pipe '" + pipeName + "' (" + ex.Message + "). Start it with run_padsim_server.ps1, or use direct mode.");
            return 2;
        }
        using (client)
        using (var reader = new StreamReader(client, new UTF8Encoding(false), false, 4096, true))
        using (var writer = new StreamWriter(client, new UTF8Encoding(false), 4096, true) { AutoFlush = true, NewLine = "\n" })
        {
            int exit = 0;
            foreach (var cmd in commands)
            {
                Console.WriteLine("> " + cmd);
                writer.WriteLine(cmd);
                string reply = reader.ReadLine();
                if (reply == null)
                {
                    Console.Error.WriteLine("padsim: server closed the pipe");
                    return 1;
                }
                if (reply.StartsWith("OK ", StringComparison.Ordinal))
                {
                    string detail = reply.Substring(3);
                    if (detail.Length > 0) Console.WriteLine("  " + detail);
                }
                else
                {
                    Console.Error.WriteLine("  " + reply);
                    exit = 1;
                }
            }
            return exit;
        }
    }

    // ---------------------------------------------------------------- direct mode

    private static int RunLocal(IEnumerable<string> commands)
    {
        using var engine = new PadEngine();
        var list = commands.ToList();
        if (!list.Any(c => c.Equals("disconnect", StringComparison.OrdinalIgnoreCase)))
        {
            try
            {
                engine.Connect();
                Console.WriteLine("> connect (direct mode: " + engine.ConnectDetail + ")");
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine("padsim: connect failed: " + ex.Message);
                return 1;
            }
        }
        int exit = 0;
        try
        {
            foreach (var cmd in list)
            {
                if (cmd.Equals("connect", StringComparison.OrdinalIgnoreCase) && engine.Connected)
                {
                    Console.WriteLine("> " + cmd);
                    Console.WriteLine("  already connected");
                    continue;
                }
                Console.WriteLine("> " + cmd);
                bool ok = engine.Execute(cmd, out string detail);
                if (ok)
                {
                    if (!string.IsNullOrEmpty(detail)) Console.WriteLine("  " + detail);
                }
                else
                {
                    Console.Error.WriteLine("  ERR " + detail);
                    exit = 1;
                }
            }
        }
        finally
        {
            engine.Disconnect();
        }
        return exit;
    }

    // ---------------------------------------------------------------- engine

    private sealed class PadEngine : IDisposable
    {
        private ViGEmClient _client;
        private IXbox360Controller _pad;
        private readonly HashSet<ushort> _buttons = new();
        private static readonly Xbox360Button[] AllButtons = { Xbox360Button.A, Xbox360Button.B, Xbox360Button.X, Xbox360Button.Y, Xbox360Button.LeftShoulder, Xbox360Button.RightShoulder, Xbox360Button.Back, Xbox360Button.Start, Xbox360Button.LeftThumb, Xbox360Button.RightThumb, Xbox360Button.Guide, Xbox360Button.Up, Xbox360Button.Down, Xbox360Button.Left, Xbox360Button.Right };
        private double _lx, _ly, _rx, _ry, _lt, _rt;
        private readonly string _shotsDir;

        public PadEngine()
        {
            _shotsDir = DefaultShotsDir;
        }

        public bool Connected => _pad != null;
        public string ConnectDetail { get; private set; } = "";

        public void Connect()
        {
            if (_pad != null) return;
            _shotsDirCreate();
            _client = new ViGEmClient();
            _pad = _client.CreateXbox360Controller();
            _pad.Connect();
            ConnectDetail = "virtual Xbox 360 controller connected (ViGEmBus)";
            Submit();
        }

        private void _shotsDirCreate()
        {
            try { Directory.CreateDirectory(_shotsDir); } catch { }
        }

        public void Disconnect()
        {
            if (_pad != null)
            {
                try { _pad.Disconnect(); } catch { }
                _pad = null;
            }
            try { _client?.Dispose(); } catch { }
            _client = null;
        }

        public void Dispose() => Disconnect();

        public bool Execute(string cmd, out string detail)
        {
            detail = "";
            var tok = cmd.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            if (tok.Length == 0) return true;
            string op = tok[0].ToLowerInvariant();
            switch (op)
            {
                case "connect":
                    Connect();
                    detail = ConnectDetail;
                    return true;
                case "disconnect":
                    if (_pad == null) { detail = "already disconnected"; return true; }
                    Disconnect();
                    detail = "virtual pad disconnected";
                    return true;
                case "reset":
                case "neutral":
                    RequireConnected();
                    _buttons.Clear();
                    _lx = _ly = _rx = _ry = _lt = _rt = 0;
                    Submit();
                    detail = "all buttons released, sticks centred, triggers 0";
                    return true;
                case "press":
                    return SetButton(tok, true, out detail);
                case "release":
                    return SetButton(tok, false, out detail);
                case "tap":
                {
                    if (tok.Length < 2) { detail = "usage: tap <button> [ms]"; return false; }
                    RequireConnected();
                    var button = ParseButton(tok[1], out detail);
                    if (button == null) return false;
                    double ms = 90;
                    if (tok.Length >= 3 && !double.TryParse(tok[2], NumberStyles.Float, CultureInfo.InvariantCulture, out ms))
                    {
                        detail = "tap: bad ms '" + tok[2] + "'";
                        return false;
                    }
                    _buttons.Add(button.Value);
                    Submit();
                    Thread.Sleep((int)Math.Max(1, ms));
                    _buttons.Remove(button.Value);
                    Submit();
                    detail = $"tapped {tok[1]} for {ms:0.##} ms";
                    return true;
                }
                case "stick":
                {
                    if (tok.Length < 4) { detail = "usage: stick <ls|rs> <x> <y>"; return false; }
                    RequireConnected();
                    if (!TryNum(tok[2], out double x) || !TryNum(tok[3], out double y))
                    {
                        detail = "stick: x and y must be numbers -1..1";
                        return false;
                    }
                    x = Clamp(x); y = Clamp(y);
                    string which = tok[1].ToLowerInvariant();
                    if (which is "ls" or "left" or "l") { _lx = x; _ly = y; }
                    else if (which is "rs" or "right" or "r") { _rx = x; _ry = y; }
                    else { detail = "stick: first arg must be ls or rs"; return false; }
                    Submit();
                    detail = $"{which} = ({x:0.###}, {y:0.###})  [+x right, +y down]";
                    return true;
                }
                case "ls":
                case "rs":
                {
                    if (tok.Length < 3) { detail = $"usage: {op} <x> <y>"; return false; }
                    return Execute($"stick {op} {tok[1]} {tok[2]}", out detail);
                }
                case "trigger":
                case "lt":
                case "rt":
                {
                    RequireConnected();
                    string which;
                    string valText;
                    if (op == "trigger")
                    {
                        if (tok.Length < 3) { detail = "usage: trigger <lt|rt> <0..1>"; return false; }
                        which = tok[1].ToLowerInvariant();
                        valText = tok[2];
                    }
                    else
                    {
                        if (tok.Length < 2) { detail = $"usage: {op} <0..1>"; return false; }
                        which = op;
                        valText = tok[1];
                    }
                    if (!TryNum(valText, out double v)) { detail = "trigger: value must be a number 0..1"; return false; }
                    v = Math.Clamp(v, 0.0, 1.0);
                    if (which is "lt" or "left") _lt = v;
                    else if (which is "rt" or "right") _rt = v;
                    else { detail = "trigger: must be lt or rt"; return false; }
                    Submit();
                    detail = $"{(which == "lt" ? "LT" : "RT")} = {v:0.###}";
                    return true;
                }
                case "wait":
                case "sleep":
                {
                    if (tok.Length < 2 || !TryNum(tok[1], out double sec) || sec < 0)
                    {
                        detail = "usage: wait <seconds>";
                        return false;
                    }
                    Thread.Sleep((int)Math.Round(sec * 1000.0));
                    detail = $"waited {sec:0.###} s";
                    return true;
                }
                case "shot":
                case "screenshot":
                {
                    if (tok.Length < 2) { detail = "usage: shot <name>"; return false; }
                    return TakeShot(string.Join(" ", tok.Skip(1)), out detail);
                }
                case "log":
                case "echo":
                    detail = string.Join(" ", tok.Skip(1));
                    return true;
                case "status":
                {
                    var sb = new StringBuilder();
                    sb.Append("connected=").Append(Connected ? "true" : "false");
                    if (Connected)
                    {
                        sb.Append(" buttons=[").Append(string.Join(",", AllButtons.Where(b => _buttons.Contains(b.Value)).Select(b => ButtonName(b)))).Append(']');
                        sb.Append($" ls=({_lx:0.###},{_ly:0.###}) rs=({_rx:0.###},{_ry:0.###}) lt={_lt:0.###} rt={_rt:0.###}");
                    }
                    sb.Append($" shotsDir={_shotsDir} session={System.Diagnostics.Process.GetCurrentProcess().SessionId} pid={Environment.ProcessId}");
                    detail = sb.ToString();
                    return true;
                }
                case "quit":
                case "shutdown":
                    detail = "shutdown is handled by the server";
                    return true;
                default:
                    detail = "unknown command '" + tok[0] + "' (try: padsim.cmd help)";
                    return false;
            }
        }

        private void RequireConnected()
        {
            if (_pad == null) throw new InvalidOperationException("not connected (use 'connect')");
        }

        private bool SetButton(string[] tok, bool down, out string detail)
        {
            detail = "";
            if (tok.Length < 2) { detail = "usage: " + (down ? "press" : "release") + " <button>"; return false; }
            RequireConnected();
            var button = ParseButton(tok[1], out detail);
            if (button == null) return false;
            if (down) _buttons.Add(button.Value); else _buttons.Remove(button.Value);
            Submit();
            detail = (down ? "pressed " : "released ") + ButtonName(button);
            return true;
        }

        private static bool TryNum(string s, out double v) =>
            double.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out v);

        private static double Clamp(double v) => v < -1 ? -1 : (v > 1 ? 1 : v);

        private static Xbox360Button ParseButton(string name, out string detail)
        {
            detail = "";
            switch (name.Trim().ToUpperInvariant())
            {
                case "A": return Xbox360Button.A;
                case "B": return Xbox360Button.B;
                case "X": return Xbox360Button.X;
                case "Y": return Xbox360Button.Y;
                case "LB": case "L1": case "LEFTBUMBER": case "LEFTBUMPER": case "LSHOULDER": return Xbox360Button.LeftShoulder;
                case "RB": case "R1": case "RIGHTBUMPER": case "RSHOULDER": return Xbox360Button.RightShoulder;
                case "START": return Xbox360Button.Start;
                case "BACK": case "SELECT": return Xbox360Button.Back;
                case "LS": case "L3": case "LEFTSTICK": case "LEFTTHUMB": return Xbox360Button.LeftThumb;
                case "RS": case "R3": case "RIGHTSTICK": case "RIGHTTHUMB": return Xbox360Button.RightThumb;
                case "DPADUP": case "UP": return Xbox360Button.Up;
                case "DPADDOWN": case "DOWN": return Xbox360Button.Down;
                case "DPADLEFT": case "LEFT": return Xbox360Button.Left;
                case "DPADRIGHT": case "RIGHT": return Xbox360Button.Right;
                case "GUIDE": case "HOME": return Xbox360Button.Guide;
                default:
                    detail = "unknown button '" + name + "' (A B X Y LB RB LT RT START BACK LS RS DPADUP DPADDOWN DPADLEFT DPADRIGHT GUIDE)";
                    return null;
            }
        }

        private static string ButtonName(Xbox360Button b)
        {
            if (b == Xbox360Button.Up) return "DPadUp";
            if (b == Xbox360Button.Down) return "DPadDown";
            if (b == Xbox360Button.Left) return "DPadLeft";
            if (b == Xbox360Button.Right) return "DPadRight";
            if (b == Xbox360Button.LeftShoulder) return "LB";
            if (b == Xbox360Button.RightShoulder) return "RB";
            if (b == Xbox360Button.Start) return "Start";
            if (b == Xbox360Button.Back) return "Back";
            if (b == Xbox360Button.LeftThumb) return "LS";
            if (b == Xbox360Button.RightThumb) return "RS";
            if (b == Xbox360Button.Guide) return "Guide";
            if (b == Xbox360Button.A) return "A";
            if (b == Xbox360Button.B) return "B";
            if (b == Xbox360Button.X) return "X";
            if (b == Xbox360Button.Y) return "Y";
            return "?";
        }

        private void Submit()
        {
            if (_pad == null) return;
            foreach (var b in AllButtons)
                _pad.SetButtonState(b, _buttons.Contains(b.Value));
            // XInput sThumbY is +up; our input is +down, so negate.
            _pad.SetAxisValue(Xbox360Axis.LeftThumbX, ToAxis(_lx));
            _pad.SetAxisValue(Xbox360Axis.LeftThumbY, ToAxis(-_ly));
            _pad.SetAxisValue(Xbox360Axis.RightThumbX, ToAxis(_rx));
            _pad.SetAxisValue(Xbox360Axis.RightThumbY, ToAxis(-_ry));
            _pad.SetSliderValue(Xbox360Slider.LeftTrigger, (byte)Math.Round(Math.Clamp(_lt, 0, 1) * 255.0));
            _pad.SetSliderValue(Xbox360Slider.RightTrigger, (byte)Math.Round(Math.Clamp(_rt, 0, 1) * 255.0));
            _pad.SubmitReport();
        }

        private static short ToAxis(double v)
        {
            v = Clamp(v);
            if (v <= -1) return -32767;
            if (v >= 1) return 32767;
            return (short)Math.Round(v * 32767.0);
        }

        private bool TakeShot(string rawName, out string detail)
        {
            detail = "";
            string name = rawName.Trim().Trim('"');
            if (name.Length == 0) { detail = "usage: shot <name>"; return false; }
            if (name.IndexOfAny(new[] { '\\', '/', ':' }) >= 0 || name.Contains(".."))
            {
                detail = "shot: name must be a plain file name (e.g. wheel.png), stored under " + _shotsDir;
                return false;
            }
            if (!name.EndsWith(".png", StringComparison.OrdinalIgnoreCase)) name += ".png";
            _shotsDirCreate();
            FocusGame();
            var bounds = SystemInformation.VirtualScreen;
            using var bmp = new Bitmap(bounds.Width, bounds.Height, PixelFormat.Format24bppRgb);
            using (var g = Graphics.FromImage(bmp))
            {
                g.CopyFromScreen(bounds.Left, bounds.Top, 0, 0, bounds.Size, CopyPixelOperation.SourceCopy);
            }
            string path = Path.Combine(_shotsDir, name);
            bmp.Save(path, ImageFormat.Png);
            detail = $"shot {path} ({bounds.Width}x{bounds.Height})";
            return true;
        }
    }

    // ---------------------------------------------------------------- window focus / dpi

    [DllImport("user32.dll")]
    private static extern bool SetProcessDPIAware();

    [DllImport("user32.dll")]
    private static extern bool SetForegroundWindow(IntPtr hWnd);

    [DllImport("user32.dll")]
    private static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);

    [DllImport("user32.dll")]
    private static extern bool BringWindowToTop(IntPtr hWnd);

    [DllImport("user32.dll")]
    private static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);

    private static void FocusGame()
    {
        try
        {
            var p = System.Diagnostics.Process.GetProcessesByName("iwd2r").FirstOrDefault();
            if (p != null)
            {
                var h = p.MainWindowHandle;
                if (h != IntPtr.Zero)
                {
                    ShowWindow(h, 9);
                    keybd_event(0x12, 0, 0, UIntPtr.Zero); // Alt tap to allow foreground
                    keybd_event(0x12, 0, 2, UIntPtr.Zero);
                    BringWindowToTop(h);
                    SetForegroundWindow(h);
                    Thread.Sleep(300);
                }
            }
        }
        catch { }
    }

    // ---------------------------------------------------------------- logging

    private static string OneLine(string s) => (s ?? "").Replace("\r", " ").Replace("\n", " ");

    private static void Log(string message)
    {
        string line = $"{DateTime.Now:yyyy-MM-dd HH:mm:ss.fff} {message}";
        lock (LogLock)
        {
            try { Directory.CreateDirectory(Path.GetDirectoryName(_logFile)!); File.AppendAllText(_logFile, line + "\n"); } catch { }
        }
    }

    private static void LogRun(string message)
    {
        string line = $"{DateTime.Now:yyyy-MM-dd HH:mm:ss.fff} {message}";
        try { Directory.CreateDirectory(Path.GetDirectoryName(RunLogFile)!); File.AppendAllText(RunLogFile, line + "\n"); } catch { }
        Console.WriteLine(line);
    }
}
