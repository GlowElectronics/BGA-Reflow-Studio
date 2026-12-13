using System.Linq;
using System.Windows;
using System.Windows.Controls;
using BGAReflowStudio.Models;

namespace BGAReflowStudio;

/// <summary>
/// Unified Preferences dialog: COM-port configuration, display toggles (board-temp trace,
/// segment beep), auto-connect, exit confirmation and serial logging. Replaces the old
/// stand-alone "Com Port Configuration" window and the trace toggles that used to live on
/// the control panel. Changes are applied back to the owning MainWindow on OK.
/// </summary>
public partial class PreferencesWindow : Window
{
    private readonly MainWindow _main;
    private readonly string _iniPath;

    public PreferencesWindow(MainWindow main, string iniPath)
    {
        InitializeComponent();
        _main = main;
        _iniPath = iniPath;

        // ---- COM port list (present ports + the saved one, natural-sorted) ----
        var savedPort = IniFile.Read("Serial", "Port", _iniPath, "COM1");
        var ports = System.IO.Ports.SerialPort.GetPortNames().ToList();
        if (!ports.Contains(savedPort)) ports.Add(savedPort);
        foreach (var p in ports.Distinct().OrderBy(PortNum).ThenBy(p => p)) PortBox.Items.Add(p);
        foreach (var b in new[] { "300", "600", "1200", "2400", "4800", "9600", "19200" }) BaudBox.Items.Add(b);
        foreach (var d in new[] { "7", "8" }) DataBox.Items.Add(d);
        foreach (var p in new[] { "EVEN", "MARK", "NONE", "ODD", "SPACE" }) ParityBox.Items.Add(p);
        foreach (var s in new[] { "1", "2" }) StopBox.Items.Add(s);

        Select(PortBox, savedPort, 0);
        Select(BaudBox, IniFile.Read("Serial", "BaudRate", _iniPath, "9600"), 5);
        Select(DataBox, IniFile.Read("Serial", "DataBits", _iniPath, "7"), 0);
        Select(ParityBox, IniFile.Read("Serial", "Parity", _iniPath, "EVEN"), 0);
        Select(StopBox, IniFile.Read("Serial", "StopBits", _iniPath, "1"), 0);

        // ---- toggles: seed from the live app state / ini ----
        AutoConnectToggle.IsChecked = Bool(IniFile.Read("General", "AutoConnect", _iniPath, "False"));
        BoardTempToggle.IsChecked   = _main.Show1.IsChecked == true;
        SegBeepToggle.IsChecked     = _main.SegBeep.IsChecked == true;
        ConfirmExitToggle.IsChecked = Bool(IniFile.Read("General", "ConfirmExit", _iniPath, "True"));
        SerialLogToggle.IsChecked   = Bool(IniFile.Read("General", "SerialLog", _iniPath, "True"));
    }

    private static bool Bool(string s) => string.Equals(s.Trim(), "True", System.StringComparison.OrdinalIgnoreCase);

    /// <summary>Numeric part of a port name ("COM10" → 10) for natural sorting; non-numeric sorts last.</summary>
    private static int PortNum(string name)
    {
        var digits = new string(name.Where(char.IsDigit).ToArray());
        return int.TryParse(digits, out var n) ? n : int.MaxValue;
    }

    private static void Select(ComboBox box, string value, int fallback)
    {
        box.SelectedItem = value;
        if (box.SelectedIndex < 0) box.SelectedIndex = fallback;
    }

    private void Ok_Click(object sender, RoutedEventArgs e)
    {
        // COM settings
        IniFile.Write("Serial", "Port", PortBox.SelectedItem?.ToString() ?? "COM1", _iniPath);
        IniFile.Write("Serial", "BaudRate", BaudBox.SelectedItem?.ToString() ?? "9600", _iniPath);
        IniFile.Write("Serial", "DataBits", DataBox.SelectedItem?.ToString() ?? "7", _iniPath);
        IniFile.Write("Serial", "Parity", ParityBox.SelectedItem?.ToString() ?? "EVEN", _iniPath);
        IniFile.Write("Serial", "StopBits", StopBox.SelectedItem?.ToString() ?? "1", _iniPath);

        // Display toggles — set the (hidden) main-window checkboxes so their existing
        // handlers persist to ini and redraw the chart.
        _main.Show1.IsChecked   = BoardTempToggle.IsChecked == true;
        _main.SegBeep.IsChecked = SegBeepToggle.IsChecked == true;

        // Auto-connect — mirror into the machine-card checkbox (its handler writes the ini).
        _main.AutoConnectBox.IsChecked = AutoConnectToggle.IsChecked == true;

        // Exit confirmation + serial logging — no live checkbox, apply directly.
        _main.SetConfirmExit(ConfirmExitToggle.IsChecked == true);
        _main.SetSerialLog(SerialLogToggle.IsChecked == true);

        DialogResult = true;
    }

    private void Cancel_Click(object sender, RoutedEventArgs e) => DialogResult = false;
}
