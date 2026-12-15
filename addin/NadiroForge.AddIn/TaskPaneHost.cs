using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace NadiroForge.AddIn
{
    /// <summary>WebView2 barındıran Task Pane kontrolü. Backend kapalıysa çevrimdışı sayfa gösterir ve yeniden dener.</summary>
    [ComVisible(false)]
    public class TaskPaneHost : UserControl
    {
        private const string Url = "http://127.0.0.1:8765/ui/";
        private readonly WebView2 _web;
        private readonly Timer _retry = new Timer { Interval = 3000 };
        private bool _online;

        public TaskPaneHost()
        {
            BackColor = System.Drawing.Color.FromArgb(22, 24, 28);
            _web = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = BackColor };
            Controls.Add(_web);
            _retry.Tick += (s, e) => { if (!_online) Navigate(); };
            HandleCreated += async (s, e) =>
            {
                try
                {
                    var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(Log.Dir, "WebView2"));
                    await _web.EnsureCoreWebView2Async(env);
                    var core = _web.CoreWebView2;
                    // eski sürümün önbelleğe alınmış arayüzü gelmesin
                    try { await core.Profile.ClearBrowsingDataAsync(CoreWebView2BrowsingDataKinds.DiskCache); }
                    catch (Exception ex) { Log.Write("cache: " + ex.Message); }
                    core.Settings.AreDevToolsEnabled = true;
                    core.Settings.IsStatusBarEnabled = false;
                    core.NavigationCompleted += OnNavigated;
                    core.WebMessageReceived += OnMessage;
                    // araç pencereleri (ui/tool.html) kendi penceresinde, diğer bağlantılar varsayılan tarayıcıda açılır
                    await core.AddScriptToExecuteOnDocumentCreatedAsync("window.NF_HOST={toolWindows:true};");
                    core.NewWindowRequested += (o, a) => { a.Handled = true; OpenUri(env, a.Uri); };
                    Navigate();
                    _retry.Start();
                }
                catch (Exception ex)
                {
                    Log.Write("WebView2 init: " + ex);
                    Controls.Add(new Label
                    {
                        Dock = DockStyle.Fill, ForeColor = System.Drawing.Color.White,
                        Text = "WebView2 başlatılamadı. Microsoft Edge WebView2 Runtime kurulu olmalı.\n\n" + ex.Message
                    });
                }
            };
        }

        private void Navigate()
        {
            try { _web.CoreWebView2?.Navigate(Url + "?t=" + DateTime.Now.Ticks); } catch (Exception ex) { Log.Write("Navigate: " + ex.Message); }
        }

        private void OnNavigated(object sender, CoreWebView2NavigationCompletedEventArgs e)
        {
            var src = _web.Source?.ToString() ?? "";
            if (src.StartsWith("http://127.0.0.1:8765"))
            {
                _online = e.IsSuccess;
                if (!e.IsSuccess) _web.CoreWebView2.NavigateToString(OfflinePage);
            }
        }

        private void OnMessage(object sender, CoreWebView2WebMessageReceivedEventArgs e)
        {
            string msg = e.TryGetWebMessageAsString();
            if (msg == "startBackend") StartBackend();
            else if (msg == "retry") Navigate();
        }

        private static string FindRoot()
        {
            // addin\dist\NadiroForge.AddIn.dll -> D:\NadiroForge_AI
            var dir = new DirectoryInfo(Path.GetDirectoryName(typeof(TaskPaneHost).Assembly.Location));
            for (int i = 0; i < 5 && dir != null; i++, dir = dir.Parent)
                if (File.Exists(Path.Combine(dir.FullName, "start_nadiroforge.bat"))) return dir.FullName;
            return @"D:\NadiroForge_AI";
        }

        private static void StartBackend()
        {
            try
            {
                string root = FindRoot();
                Process.Start(new ProcessStartInfo("cmd.exe", "/c start \"NadiroForge\" \"" + Path.Combine(root, "start_nadiroforge.bat") + "\"")
                { WorkingDirectory = root, UseShellExecute = false, CreateNoWindow = true });
            }
            catch (Exception ex) { Log.Write("StartBackend: " + ex); }
        }

        internal static void OpenUri(CoreWebView2Environment env, string uri)
        {
            if (uri != null && uri.StartsWith("http://127.0.0.1:8765/ui/tool.html")) ToolWindow.Show(env, uri);
            else OpenExternal(uri);
        }

        private static void OpenExternal(string uri)
        {
            if (uri != null && (uri.StartsWith("http://") || uri.StartsWith("https://")))
                Process.Start(new ProcessStartInfo(uri) { UseShellExecute = true });
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing) { _retry.Dispose(); _web.Dispose(); }
            base.Dispose(disposing);
        }

        private const string OfflinePage = @"<!DOCTYPE html><html><head><meta charset='utf-8'><style>
body{background:#16181c;color:#e3e6eb;font:13px 'Segoe UI';padding:16px}
b{color:#f08a24}button{background:#f08a24;border:0;border-radius:6px;padding:8px 12px;font-weight:600;cursor:pointer;margin:4px 4px 0 0}
.g{background:none;border:1px solid #323741;color:#e3e6eb}small{color:#8b93a1}</style></head><body>
<h3><span style='color:#F08A24'>■</span> Solid<b>Nadiro</b> AI</h3>
<p>Backend'e ulaşılamıyor (127.0.0.1:8765).</p>
<button onclick=""chrome.webview.postMessage('startBackend')"">Backend'i Başlat</button>
<button class='g' onclick=""chrome.webview.postMessage('retry')"">Tekrar Dene</button>
<p><small>start_nadiroforge.bat LM Studio sunucusunu ve Python backend'ini başlatır. Sayfa her 3 sn'de bir otomatik yeniden dener.</small></p>
</body></html>";
    }
}
