using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace NadiroForge.AddIn
{
    /// <summary>Toplu araçların adım adım penceresi: Task Pane'deki karttan açılır, SolidWorks'ün üstünde durur.
    /// Aynı araç ikinci kez istenirse yeni pencere açılmaz, var olan öne gelir.</summary>
    [ComVisible(false)]
    public class ToolWindow : Form
    {
        private static readonly Dictionary<string, ToolWindow> Open = new Dictionary<string, ToolWindow>();
        private readonly WebView2 _web;
        private readonly string _key;

        public static void Show(CoreWebView2Environment env, string uri)
        {
            string key = uri.Split('#')[0];
            if (Open.TryGetValue(key, out var w) && !w.IsDisposed)
            {
                if (w.WindowState == FormWindowState.Minimized) w.WindowState = FormWindowState.Normal;
                w.Activate();
                return;
            }
            w = new ToolWindow(env, uri, key);
            Open[key] = w;
            var owner = Process.GetCurrentProcess().MainWindowHandle;
            if (owner != IntPtr.Zero) w.Show(new OwnerHandle(owner)); else w.Show();
        }

        private ToolWindow(CoreWebView2Environment env, string uri, string key)
        {
            _key = key;
            Text = "SolidNadiro AI";
            StartPosition = FormStartPosition.CenterScreen;
            Width = 1040; Height = 760;
            MinimumSize = new System.Drawing.Size(760, 520);
            BackColor = System.Drawing.Color.FromArgb(13, 23, 38);
            ShowInTaskbar = true;
            _web = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = BackColor };
            Controls.Add(_web);
            Load += async (s, e) =>
            {
                try
                {
                    await _web.EnsureCoreWebView2Async(env);
                    var core = _web.CoreWebView2;
                    core.Settings.IsStatusBarEnabled = false;
                    core.Settings.AreDevToolsEnabled = true;
                    await core.AddScriptToExecuteOnDocumentCreatedAsync("window.NF_HOST={toolWindows:true,inWindow:true};");
                    core.DocumentTitleChanged += (o, a) => Text = core.DocumentTitle + " — SolidNadiro AI";
                    core.WindowCloseRequested += (o, a) => Close();
                    core.NewWindowRequested += (o, a) => { a.Handled = true; TaskPaneHost.OpenUri(env, a.Uri); };
                    core.Navigate(uri);
                }
                catch (Exception ex) { Log.Write("ToolWindow: " + ex); }
            };
        }

        protected override void OnFormClosed(FormClosedEventArgs e)
        {
            Open.Remove(_key);
            base.OnFormClosed(e);
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing) _web.Dispose();
            base.Dispose(disposing);
        }

        private sealed class OwnerHandle : IWin32Window
        {
            public OwnerHandle(IntPtr h) { Handle = h; }
            public IntPtr Handle { get; }
        }
    }
}
