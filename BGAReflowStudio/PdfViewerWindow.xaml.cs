using System.Collections.ObjectModel;
using System.ComponentModel;
using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Docnet.Core;
using Docnet.Core.Models;

namespace BGAReflowStudio;

/// <summary>
/// Self-contained PDF viewer for the bundled manuals, so the app never depends on a PDF
/// application being installed. Pages are rasterised with PDFium (via Docnet.Core). To stay crisp
/// at any zoom, pages are re-rendered at the resolution the current zoom and display DPI actually
/// need (debounced), with a per-document scale cap that keeps total bitmap memory bounded.
/// "Open externally" still hands off to the system viewer for anyone who prefers it.
/// </summary>
public partial class PdfViewerWindow : Window
{
    // PDFium (Docnet) is a process-wide singleton and is NOT thread-safe — serialise all use and
    // never dispose the instance (disposing unloads the native library for the whole process).
    private static readonly object DocGate = new();

    private const double MinZoom = 0.25, MaxZoom = 6.0;
    private const double PointsToDip = 96.0 / 72.0;     // PDF points (1/72") → WPF device-independent px
    private const double MemoryBudgetBytes = 256 * 1024 * 1024;   // cap for all page bitmaps together

    private readonly string _path;
    private readonly ObservableCollection<PageItem> _pages = new();
    private readonly DispatcherTimer _sharpenTimer;
    private byte[] _bytes = Array.Empty<byte>();
    private double _zoom = 1.0;
    private double _renderScale;        // scale the current bitmaps were rasterised at
    private double _pendingScale;       // scale we want next
    private double _maxScale = 4.0;     // per-document cap (set once page count is known)
    private bool _fitPending = true;
    private bool _fitMode = true;       // auto re-fit to width on resize until the user picks a manual zoom
    private CancellationTokenSource? _sharpenCts;

    public PdfViewerWindow(string pdfPath)
    {
        InitializeComponent();
        _path = pdfPath;
        Title = $"Manual — {Path.GetFileNameWithoutExtension(pdfPath)}";
        TitleText.Text = Path.GetFileNameWithoutExtension(pdfPath);
        PagesList.ItemsSource = _pages;
        Scroll.SizeChanged += OnViewportSizeChanged;
        _sharpenTimer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(170) };
        _sharpenTimer.Tick += Sharpen;
        Loaded += (_, _) => RenderInitialAsync();
        Closed += (_, _) => { _sharpenTimer.Stop(); _sharpenCts?.Cancel(); };
    }

    private async void RenderInitialAsync()
    {
        try { _bytes = await Task.Run(() => File.ReadAllBytes(_path)); }
        catch (Exception ex) { ShowError("Could not read the file:\n" + ex.Message); return; }

        const double initialScale = 2.0;
        bool ok = await RenderPagesAsync(initialScale, initial: true, CancellationToken.None);
        if (!ok) { ShowError("Could not render the PDF."); return; }
        if (_pages.Count == 0) { ShowError("The document has no pages to display."); return; }

        _renderScale = initialScale;
        _maxScale = MaxScaleFor(_pages.Count);
        LoadingText.Visibility = Visibility.Collapsed;
        StatusText.Text = $"{_pages.Count} page{(_pages.Count == 1 ? "" : "s")} · rendered in the app (no external viewer needed)";

        if (_fitPending) { _fitPending = false; FitWidth(); }   // sets the zoom, then sharpens to it
    }

    /// <summary>Largest render scale that keeps all page bitmaps within the memory budget (clamped 2–4×).</summary>
    private static double MaxScaleFor(int pageCount)
    {
        const double pageAreaAt1x = 595.0 * 842.0 * 4;   // A4 at 72 dpi, BGRA bytes
        double s = Math.Sqrt(MemoryBudgetBytes / (Math.Max(1, pageCount) * pageAreaAt1x));
        return Math.Clamp(s, 2.0, 4.0);
    }

    private async Task<bool> RenderPagesAsync(double scale, bool initial, CancellationToken token)
    {
        try
        {
            return await Task.Run(() =>
            {
                lock (DocGate)
                {
                    IDocLib lib = DocLib.Instance;               // singleton — never dispose
                    using var doc = lib.GetDocReader(_bytes, new PageDimensions(scale));
                    int count = doc.GetPageCount();
                    for (int i = 0; i < count; i++)
                    {
                        if (token.IsCancellationRequested) return false;
                        using var page = doc.GetPageReader(i);
                        int w = page.GetPageWidth();
                        int h = page.GetPageHeight();
                        byte[] raw = page.GetImage();
                        if (w <= 0 || h <= 0 || raw.Length < w * h * 4) continue;

                        var bmp = BitmapSource.Create(w, h, 96, 96, PixelFormats.Bgra32, null, raw, w * 4);
                        bmp.Freeze();                            // safe to hand to the UI thread
                        double baseDip = (w / scale) * PointsToDip;   // on-screen width at 100% (scale-independent)
                        int idx = i;
                        Dispatcher.Invoke(() =>
                        {
                            if (initial) _pages.Add(new PageItem(bmp, baseDip, _zoom));
                            else if (idx < _pages.Count) _pages[idx].Source = bmp;
                        });
                    }
                }
                return true;
            }, token);
        }
        catch (OperationCanceledException) { return false; }
        catch (Exception ex) { Dispatcher.Invoke(() => ShowError("Could not render the PDF:\n" + ex.Message)); return false; }
    }

    private void ShowError(string message)
    {
        LoadingText.Text = message;
        LoadingText.Visibility = Visibility.Visible;
        StatusText.Text = "Use “Open externally” to try your system PDF viewer.";
    }

    private void ApplyZoom()
    {
        _zoom = Math.Clamp(_zoom, MinZoom, MaxZoom);
        foreach (var p in _pages) p.SetZoom(_zoom);
        ZoomText.Text = $"{Math.Round(_zoom * 100)}%";
        ScheduleSharpen();
    }

    /// <summary>Queue a re-render at the resolution this zoom + the display DPI need, if it differs enough.</summary>
    private void ScheduleSharpen()
    {
        if (_pages.Count == 0) return;
        double dpi = VisualTreeHelper.GetDpi(this).DpiScaleX;
        _pendingScale = Math.Clamp(PointsToDip * _zoom * dpi, 1.5, _maxScale);
        if (Math.Abs(_pendingScale - _renderScale) < 0.2) return;   // current bitmaps are already close enough
        _sharpenTimer.Stop();
        _sharpenTimer.Start();
    }

    private async void Sharpen(object? sender, EventArgs e)
    {
        _sharpenTimer.Stop();
        _sharpenCts?.Cancel();
        var cts = _sharpenCts = new CancellationTokenSource();
        double scale = _pendingScale;
        bool ok = await RenderPagesAsync(scale, initial: false, cts.Token);
        if (ok && !cts.IsCancellationRequested) _renderScale = scale;
    }

    private void OnViewportSizeChanged(object sender, SizeChangedEventArgs e)
    {
        if (!e.WidthChanged || !_fitMode || _pages.Count == 0) return;
        // Defer so the ScrollViewer's new ViewportWidth is in effect before we measure against it.
        Dispatcher.BeginInvoke(DispatcherPriority.Background, new Action(() => { if (_fitMode) FitWidth(); }));
    }

    private void FitWidth()
    {
        if (_pages.Count == 0) return;
        _fitMode = true;
        double widest = 0;
        foreach (var p in _pages) widest = Math.Max(widest, p.BaseWidth);
        if (widest <= 0) return;
        double avail = Scroll.ViewportWidth > 0 ? Scroll.ViewportWidth : ActualWidth - 80;
        _zoom = Math.Max(MinZoom, (avail - 28) / widest);   // room for page margins + scrollbar
        ApplyZoom();
    }

    private void ZoomIn_Click(object sender, RoutedEventArgs e) { _fitMode = false; _zoom *= 1.25; ApplyZoom(); }
    private void ZoomOut_Click(object sender, RoutedEventArgs e) { _fitMode = false; _zoom *= 0.8; ApplyZoom(); }
    private void FitWidth_Click(object sender, RoutedEventArgs e) => FitWidth();
    private void ActualSize_Click(object sender, RoutedEventArgs e) { _fitMode = false; _zoom = 1.0; ApplyZoom(); }

    private void OpenExternally_Click(object sender, RoutedEventArgs e)
    {
        try { System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(_path) { UseShellExecute = true }); }
        catch (Exception ex)
        {
            new ConfirmWindow("Open externally",
                "No external PDF application is available:\n\n" + ex.Message +
                "\n\nThe document is already shown here in the built-in viewer.",
                "OK", showCancel: false) { Owner = this }.ShowDialog();
        }
    }

    /// <summary>One rendered page: a frozen bitmap plus its display width (driven by the zoom level).</summary>
    private sealed class PageItem : INotifyPropertyChanged
    {
        private ImageSource _source;
        public ImageSource Source { get => _source; set { _source = value; Notify(nameof(Source)); } }

        public double BaseWidth { get; }
        private double _displayWidth;
        public double DisplayWidth { get => _displayWidth; private set { _displayWidth = value; Notify(nameof(DisplayWidth)); } }

        public PageItem(ImageSource source, double baseWidth, double zoom)
        {
            _source = source; BaseWidth = baseWidth; _displayWidth = baseWidth * zoom;
        }

        public void SetZoom(double zoom) => DisplayWidth = BaseWidth * zoom;

        public event PropertyChangedEventHandler? PropertyChanged;
        private void Notify(string name) => PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
    }
}
