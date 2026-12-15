using System;
using System.Collections.Generic;
using System.Net;
using System.Text;
using System.Threading;
using SolidWorks.Interop.sldworks;

namespace NadiroForge.AddIn
{
    /// <summary>
    /// "Gelişmiş kaydet" için: parça ve montajların kayıt sonrası bildirimini dinler, dosya yolunu arka planda
    /// backend'e (/api/smart_save/hook) bildirir. Ayar kapalıysa backend hiçbir şey yapmaz. SolidWorks'ün
    /// ana iş parçacığı asla beklemez; backend çalışmıyorsa sessizce geçilir.
    /// </summary>
    internal sealed class SaveHook
    {
        private const string Url = "http://127.0.0.1:8765/api/smart_save/hook";
        private readonly SldWorks _sw;
        private readonly Dictionary<string, object> _hooked = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);

        public SaveHook(ISldWorks sw)
        {
            _sw = (SldWorks)sw;
            _sw.DocumentLoadNotify2 += OnLoad;
            _sw.ActiveModelDocChangeNotify += OnActive;
            object d = _sw.GetFirstDocument();
            while (d != null)
            {
                Attach(d as ModelDoc2);
                d = ((ModelDoc2)d).GetNext();
            }
        }

        public void Detach()
        {
            try
            {
                _sw.DocumentLoadNotify2 -= OnLoad;
                _sw.ActiveModelDocChangeNotify -= OnActive;
            }
            catch (Exception ex) { Log.Write("SaveHook.Detach: " + ex.Message); }
            _hooked.Clear();
        }

        private int OnLoad(string title, string path)
        {
            try { Attach(_sw.GetOpenDocumentByName(path) as ModelDoc2); } catch { }
            return 0;
        }

        private int OnActive()
        {
            try { Attach(_sw.ActiveDoc as ModelDoc2); } catch { }
            return 0;
        }

        private void Attach(ModelDoc2 doc)
        {
            if (doc == null) return;
            try
            {
                string key = doc.GetTitle() + "|" + doc.GetType();
                if (_hooked.ContainsKey(key)) return;
                if (doc is PartDoc part)
                {
                    part.FileSavePostNotify += (t, f) => Fire(f);
                    _hooked[key] = part;
                }
                else if (doc is AssemblyDoc asm)
                {
                    asm.FileSavePostNotify += (t, f) => Fire(f);
                    _hooked[key] = asm;
                }
            }
            catch (Exception ex) { Log.Write("SaveHook.Attach: " + ex.Message); }
        }

        private static int Fire(string path)
        {
            if (string.IsNullOrEmpty(path)) return 0;
            ThreadPool.QueueUserWorkItem(_ =>
            {
                try
                {
                    string body = "{\"path\":\"" + path.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"}";
                    using (var wc = new WebClient())
                    {
                        wc.Encoding = Encoding.UTF8;
                        wc.Headers[HttpRequestHeader.ContentType] = "application/json";
                        wc.UploadString(Url, body);
                    }
                }
                catch { /* backend kapalı olabilir */ }
            });
            return 0;
        }
    }
}
