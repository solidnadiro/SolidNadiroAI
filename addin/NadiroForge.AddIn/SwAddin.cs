using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32;
using Environment = System.Environment;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swpublished;

namespace NadiroForge.AddIn
{
    /// <summary>
    /// SolidWorks eklentisi: sağ paneldeki (Task Pane) "SolidNadiro AI" sekmesini oluşturur.
    /// Arayüz WebView2 içinde http://127.0.0.1:8765/ui/ adresinden yüklenir; CAD işlemleri Python backend'i yapar.
    /// </summary>
    [ComVisible(true)]
    [Guid("6E1C7F3A-4B2D-4F8E-9A61-2D3C5B7A9F10")]
    [ProgId("NadiroForge.AddIn")]
    [ClassInterface(ClassInterfaceType.None)]
    public class SwAddin : ISwAddin
    {
        public const string Title = "SolidNadiro AI";
        public const string Description = "Lokal LM Studio destekli Text-to-CAD / Photo-to-CAD yapay zeka ajanı";

        private ISldWorks _sw;
        private int _cookie;
        private TaskpaneView _taskPane;
        private TaskPaneHost _host;
        private SaveHook _saveHook;

        public bool ConnectToSW(object ThisSW, int Cookie)
        {
            try
            {
                _sw = (ISldWorks)ThisSW;
                _cookie = Cookie;
                // Not: SetAddinCallbackInfo2 komut geri çağrıları içindir; bu eklentide komut yok.
                // Gömülü interop tipleriyle 'this' marshal edilemediği için (InvalidCastException) çağrılmıyor.
                Log.Write("ConnectToSW: başladı (SW " + _sw.RevisionNumber() + ")");

                string[] icons = Icons.Ensure();
                _taskPane = _sw.CreateTaskpaneView3(icons, Title);
                if (_taskPane == null)
                {
                    Log.Write("CreateTaskpaneView3 null döndü, CreateTaskpaneView2 deneniyor");
                    _taskPane = _sw.CreateTaskpaneView2(Icons.Bitmap(), Title);
                }
                _host = new TaskPaneHost();
                _host.CreateControl();
                bool shown = _taskPane.DisplayWindowFromHandlex64(_host.Handle.ToInt64());
                Log.Write("Task Pane oluşturuldu, DisplayWindowFromHandlex64=" + shown);
                try { _saveHook = new SaveHook(_sw); }
                catch (Exception ex) { Log.Write("SaveHook: " + ex.Message); }
                return true;
            }
            catch (Exception ex)
            {
                Log.Write("ConnectToSW: " + ex);
                return false;
            }
        }

        public bool DisconnectFromSW()
        {
            try
            {
                _saveHook?.Detach();
                _host?.Dispose();
                _taskPane?.DeleteView();
                if (_taskPane != null) Marshal.ReleaseComObject(_taskPane);
            }
            catch (Exception ex) { Log.Write("Disconnect: " + ex); }
            _taskPane = null; _host = null; _saveHook = null; _sw = null;
            GC.Collect();
            GC.WaitForPendingFinalizers();
            return true;
        }

        // ------------------------------------------------------------------ COM kayıt (RegAsm /codebase)
        [ComRegisterFunction]
        public static void Register(Type t)
        {
            string guid = "{" + t.GUID.ToString().ToUpper() + "}";
            using (var k = Registry.LocalMachine.CreateSubKey(@"SOFTWARE\SolidWorks\Addins\" + guid))
            {
                k.SetValue(null, 1);
                k.SetValue("Description", Description);
                k.SetValue("Title", Title);
            }
            using (var k = Registry.CurrentUser.CreateSubKey(@"Software\SolidWorks\AddInsStartup\" + guid))
                k.SetValue(null, 1, RegistryValueKind.DWord);
        }

        [ComUnregisterFunction]
        public static void Unregister(Type t)
        {
            string guid = "{" + t.GUID.ToString().ToUpper() + "}";
            try { Registry.LocalMachine.DeleteSubKey(@"SOFTWARE\SolidWorks\Addins\" + guid, false); } catch { }
            try { Registry.CurrentUser.DeleteSubKey(@"Software\SolidWorks\AddInsStartup\" + guid, false); } catch { }
        }
    }

    internal static class Log
    {
        public static readonly string Dir = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "NadiroForge");

        public static void Write(string msg)
        {
            try
            {
                Directory.CreateDirectory(Dir);
                File.AppendAllText(Path.Combine(Dir, "addin.log"), DateTime.Now.ToString("s") + " " + msg + Environment.NewLine);
            }
            catch { }
        }
    }

    /// <summary>Task Pane ikonlarını (20/32/40 px) çalışma anında üretir; ayrı görsel dosyası gerekmez.</summary>
    internal static class Icons
    {
        public static string Bitmap()
        {
            string png = Ensure()[0];
            string bmp = Path.ChangeExtension(png, ".bmp");
            if (!File.Exists(bmp))
                using (var img = Image.FromFile(png)) img.Save(bmp, ImageFormat.Bmp);
            return bmp;
        }

        public static string[] Ensure()
        {
            string dir = Path.Combine(Log.Dir, "icons");
            Directory.CreateDirectory(dir);
            int[] sizes = { 20, 32, 40, 64, 96, 128 };
            var paths = new string[sizes.Length];
            for (int i = 0; i < sizes.Length; i++)
            {
                paths[i] = Path.Combine(dir, $"snN_{sizes[i]}.png");
                if (!File.Exists(paths[i])) Draw(sizes[i], paths[i]);
            }
            return paths;
        }

        // SolidNadiro logosu: lacivert zemin üzerinde kırmızı-beyaz "N" (ui/mark.png, 128 px)
        private const string MarkPng =
            "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAAAgAElEQVR4AezBe5Te90Hf+ffn+zwzP808o8dyLo6Nw1iGcmLxx156" +
            "Vm4ZWhmsLQ2xkwCFntMtp2W7sKV7dg9t2VAuIQOlFMtLZZmeENgxUDdOQ0kTLpGS2IntxHFi5+bEzg3HiSHkal1GsqUZSaPn+b73" +
            "+WkYZ6Q8MopHDs6evF7h6UimSreZ7UzM/M3SbP5bnab3P3Un+9/NN31dDVeOfWi4cuz9w5Vj7x+sHPuQgxOPUusSX4PwtSidfre5" +
            "6Hu7m7a8uNNs/q7SbV4ImSSZTErDN319WVfUFXClDk89VleOvn9w4vHbTx0/8jbqqcOch3CeJjZdfF1n+jk/2Gk2by9l4vKUzmZS" +
            "JvmmZwcd6PCow1P7hytLDw6WD7z21InH3471JE8hPJWkk073ksnpS/5Jd+q5P1Qmmm9L6W6BdPmmZymrdXisnjrx8ODE4r6V5YOv" +
            "c3Dys+gpxgjnlIkyMfWiyf5l/7LbXPS9pbvpSiB80zeMOjj52cHKE/eeOvrl1wxPLn0Q6knOEsZJJkp36kWTvRf8+GT/sp/im76h" +
            "nTq2/9aVY1/+reGppQfQFdYJXyUTZWLTiyZ6z//RyZnLfjKlcxHnoQN8aznFRcqQVeHCk68YEL5Ah6MW/v+gi1RC5cKyDo+eWj7w" +
            "+pVj+2+pK8sPQl3hL4X1kk7pbPqOyZkX/PjEzCX/W0p3C+dpKvKyzhLfW08AUoCwJmycyJmOUbiDKd5VpzghGEbCN6rnZ8hkKodq" +
            "lxOsCReCdXj01PLiG08d/eKe4WD54+iAkbBOuhOXTm6+/Kcne5f8s5TuczhvUoDLM+TXssiL6kk2BYJIK1xQQpAaOUiHV+b5fLhO" +
            "clKoYSR8Iwki4W92Vrg2S9w+7PGnTnCKAALhQrAOnzh1/NAfnXz8L17pYOVzjIR1mv63/JuJmUv/99Ld9G18jaKYcEmpvIpF/pYn" +
            "mFBEAsgzIUykcjBT/Fy28JE6wYkKJMg3jiASrioDdnGQv2CC37XPA04SJIiEC8HhypdOLR183Ykjf/4KRsJfmpjact1k/1tf1Wk2" +
            "bwfC01CQSnh+qbyCI+xwmSkrJnQCyoWjEKiGTuQgHXblObzXhqM1tEz4RhBEwrbOKXZ5iCs9xQdo+E9s5l1OESCIhAuhDk48cvLI" +
            "X7zy1PLBPwit0ulPbdl6U3f6OS9PmXguG1CQEF6YAf80R/l7LnORQyqhIEnQkEB4egS0QkCkCh3g85nklvS52ymO1NAy4dkuiITv" +
            "LKf4tRzkijpgYHggDa9nhrucIkAQCRtlHR4dnHz8ruOHHvmxMNKdfs7Lm4tm/22nO/WdJF02KEgH+LYM+Ac5xotd5mKHVEInAgFD" +
            "IgaQVeGpyUgAaamAmKBg5DPZxH/NDHfWKQ7X0DLh2SyIhG2dFW7wMFe4AsrxhIcyxRuY4e11EwGCSNgYax2sfPHkkc/+TEimNl18" +
            "5e6J6ef9cEr3eVwAoSVd4G9kwEuzxHUucbGVinQSziYQRhLOSVkVVEDWSEuGKXwqk/wxPe5wmsUaZCTh2SqIhG2dFW5wka0OwIrA" +
            "8XT4KJt4PdPc5RQBgkjYCK3Lg+XFvcnEphdNXfw3fqvTzFydlGkukNCSLvAdGfCyLPESl9jikEroBBAEEr4iIYBKEs6msp4yIgSU" +
            "04aBP6XhzfS4w2kOGQKY8GwURMK2zgo3sMiVwwEgIhCWKXw0k7yOGd7pFKElEJ42PTUcHH843d7z/tGm/uwvl26zlWSCCyhIqwt8" +
            "Wwb8UI7x/S7Td0gSwoiQMBJA1kvC2VTOpkBARCHAEPhUGv4wm7nDTRypQQLhWSeIhG2dFXa5yBUOiAIiQeQU4aHS8Gq28GCdYMia" +
            "8PQ4tA4Ws+nirXsmei/4ZymdzTwDgrQ6wOUZ8mMc5TqXaBCQJIRWWCWrQsIZVCAQQEGgAIKCSABZVVN4NJO8jh7vcIqjNZjwbBNE" +
            "wrbOCrtcZKsDsLIqiMhIwnsyzW+7mYed4CRrwtOV6ed/5x2dTf2/m5RNrFNKmJjo0u10WVo+zkYFKcAlqfwsh/kuTzCBFCAB5ElJ" +
            "UCkljCfKaUmoVRJQRqQlAaQGvkiXV+di7q6bOCnUMBKeLYJI2NZZYZeLbK0DQEAgtAxUK910eCcNC1zEw05wkjXh6Ujv0v/u/Z2J" +
            "6f+elEnWmZ7axOwLL+Xyyy/hnvc8wGAwRGUjgkC4qMi/4xDb6wkmkQKEMyX8pQCShDMIBFSSoEDAKiIgBDAkctQu/6Y8lwdqw3HB" +
            "MBKeDYJI2NZZYZeLXFEHBBEJoRWgRrTQZcjd6bFgn08wwYAAAuFrld5l/8NHO92pF5FMsE5/c49rd2zn5//1j/OK+d3c854Pk4Ra" +
            "KxtRkEp4XhnySo7wtz3OlBUJnQAJAZTTEoFwNhGEJKi0FBJQTgtiwkDpprKYTcxnCx+oDccrmPBsEETCts4Ku1xkqwNQREIgolAo" +
            "DBlSCZMpvDtT3OJmPsgkEYJI+Fqk9y3/4yOlu2lrSJd1ZnpT7NyxnVt+45c5cvQJ/vFP/AIPfvRhVk4NUNmIgkjYUir/ksfZ6RIz" +
            "ikAXkFUJI0ElCQljqSShVklYJUhLEqAWKEMW0+HGPId3100crUFGEv46BZGwrbPCLhfZ6gAUkRBCIKASoAYqUoAPsYlb2cw7nSJI" +
            "AAnnK5u/9W+vJKULhHVmelNcu2M7v737VWza1PCJTz3Kv931Gt77/oc4tnSclsrTVRAIL8yAH80x/r5LXOyQSuggBjC0EkiCSisJ" +
            "Z1OBkICyShARKJGhUpDP0/B7ZTN3OsXhWmiZ8NcliIRtnRV2ucgVDogiEkISWioihSBQgRXgwTT8fjbzjjpNkCASzkf6s3Myxkxv" +
            "mp07tvPbN72KyckJapWPfOxhbnrNbdx73wM8cXSJlsrTFaQDbM2AH8gyL3GJ5zlgSOgASTgtgLIqJJxBJQkqZxBkjRhAMOFRGt6Q" +
            "Hne4iUO1cFrCX4cgErZ1VrjBRbbWAUFEQkjCKqlKCAEqInA8hY+xiTcww+1uIkAQCX+V9GfnZIyZmWl27tjOwp55JiYmqLVSq7z3" +
            "Aw9y6+v/hHe954MsHn4ClacrtKQDfHsGXM8y17PEcxwiUICEr5KE9QQCyIhABBkJIC2VADWAoQY+xSRvpscdTLG/Fk5L+HoLImFb" +
            "Z4UbXGRrHRBEJISUgCIjSgiySlYtU/h4Gn6fHm93igBBJDyV9GfnZIyZ3hQ7d1zNws3zNE3DYDAgCacGA977gQe57b/u46573sfh" +
            "I0fZiNCSDvDtGfDSLHO9S1zsgEroIBAS1gmtICScQRBZL4FaGRERCK0aeIRJ3pwZ9jnNYg2nJXw9BZGwrbPCDS6ytQ4IIlISkqCy" +
            "RgLKeiLHKXw8k9xGn7vcRGgJhHNJf3ZOxpjpTbPzmu0s7JmnaRpqrWglKaycOsW993+Y296wj3e++4McPnIUkKcrSKtD2JoBP8Ix" +
            "XswSFzkkQBJCABEIX5GE9USQMyRBRUEEREKAGvh0JnlDNvOOuonDtSCB8HUTRMK2zgo3uMjWOiCISElIggqElkCEigQIUBGBAeHj" +
            "pWGPW/ioEwxohXNJf3ZOxpjpTbHzmqtZ2DNP0zTUOiQJtVaSwsqpAfd/6CF+73V/xJ3vej/Hji2j8nQFaXWAyzLkn+QoL3WJTVZC" +
            "KGEkrJJVIeFMghEMAUSSUKskoCAQRFbVhD8vk7zOGe5wiqM1kCBfH0EkbOuscIOLbHVAFJGSkASVJxmIKOtIpRUSuDfTLDjDnzLJ" +
            "CcO5pD87J2PM9KbZec12FvbM0zQN1sppCbVWkjAYDvjQg59kz2tu4573PMDxEytoZSOChHBRKj+fw/yduswmoABhVQATUJKQcA6i" +
            "kAQVhZSAgAIiwUhFDjDJnrKFu4ebWBGGYSQ804JI2NZZ4QYX2eqAKCIlgQSUJIjEIAIBQYQAgpGqdFN4TxpudguPOMGAME76s3My" +
            "xszMNDt3XM3CnlfRNA21ViCsklorCdQqn3zkUX7pht/infd+CJVaKxsRRMLmIr+cQ3zX8ARTSKsACSMBRCFhJICEQHiSjChJaFUl" +
            "jAgSRIwgdJHH0+XnyvP44HCS44JhJDyTgkjY1lnhBhfZWgcEESkJSVBJAoKRGKoCIQERlBCGtKQk/Hou4i32OGiHcdKfnZMxNs9M" +
            "c+2O7SzsmadpGmqtkIDSSkKtlTVfeGw/P/mv/h33vf8hVFQ2oiCV0C+VV3KEHS4zZUVCJ5AEhQSUEUnC2VSSoNIKoSIBlNOCVIJI" +
            "N/I4k8yXi7m/NixVMOGZFETCVZ0VdrnIVgdEESkJSVBJgkgMRpCR0FIhoiGAQAncRJ+99thPl3HSn52TMWZ60+y8ZjsLe+ZpmoZa" +
            "K+dSayUp7D94iP/jFf+e+973IMdProCyEQWR8NwM+Rd5gv/ZJbZYkVCABBQSRoJKEhLGEonBiAJypkg1lAw5bJf/WLZwl1McrgUZ" +
            "SXgmBJFwVWeFXS6ytQ4IIlISkqCShPVUQhCREYEAgkAK3FT77KXHAbqMk/7snIwx05ti5zVXs7BnnqZpqLXSSsIalTXD4ZBSOnzq" +
            "0T/jV/6fBd793gd44tgSyIYECeFbMuQf5SgvcYnnOqQSCkICQsJfCiAJI+EMgpEYWrJKRhSBUBkSOsjnM8mt6fMON3GoFgKYcKEF" +
            "kbCts8INLrLVAVFESkIIIkk4m8qqgEBARSAFbqp99tLjAF3GSX92TsaYmZlm547tLOyZp2kaaq20krCeSktFReAjH3uYV9/y+7zz" +
            "3g9y+PATbFSQAlxRBrzcJa5nmUscMCB0kKSwRiVhJCScQSQGkZZCwkhQkZYQQIHCZzLJm9LjDqfYXwunJVxIQSRs66ywy0WucEAU" +
            "kZKQBJUkrKfSCiBrgopACtxU++ylxwG6jJP+7JyMMTMzxc4dV7OwZ56maai10krCmUQDiIpArZUPfPhj3Ppf3syd97yPg4eOsBGh" +
            "JR3gygy4jmVeyhLPc4BAJ+E0gfCkJHwVgXCayqogLVE5LYBQCZ/OBHvT461Os78WTku4UIJI2NZZYZeLXFEHBBEpCUlQScIZBMJp" +
            "KquCikAK3FT77KXHAbqMk/7snIwx05tm5zXbWdgzT9M01FppJSEJKuuptKqVAMMq93/gIW57wz7ufNf7OHjoCBsRpNUBrsyA67PM" +
            "9R7jeQ6RUBAICeuEVZKE9WREOVNQEQkgqyrw6Uzy5vR4m9McqIWWCRdCEAnbOivscpGtdQCISElIQCEJ56RIK6gIpMBNtc9eehyg" +
            "yzjpz87JGDO9aXZes52FPfM0TUOtlVYSIICcTaVVa6WUwmAw4L4PPsTr3vAW3vHO+zl0+AlQnq4grQJ8a4b8MMe43iUuZohAISQB" +
            "pKWQcFoSziTKWQKIMiKtSggi8GiZ5E2Z4W11ikO1IIGwYUEkbOussMtFrqgDgoiUhCSoJOGpqEBQEUiBm2qfvfQ4QJdx0p+dkzFm" +
            "elPsvOZqFvbM0zQNtVZaSUhAeZJKElTWqCRhMBzywY98gt+97Q+5/c73cvTYMipPV2hJAS5J5X/lCV7GMRohQCeMhFXSSoJCwhmU" +
            "0xJQSYJKSxkRCDUQQeDzpcvr2Mw+pzlagwkbFUTCts4Ku1xkax0AIlISkqCShHMTZSSoCKTATbXPXnocoMs46c/OyRgzM9Ps3LGd" +
            "hT3zNE1DrZVWEpKwnsoalTUqBKzy0Mc/xa+/+j9z97s/wPHjJ1HZiCAhbI78Iof5bpdpkA4QRgJhJAFFoZSgkoRxVCCAQFA5LZym" +
            "IpXDTPIfOlu4azjFCaGGkfB0BZGwrbPCLhfZ6gAUkZKQBJUknJMiraAikAI31T576XGALuOkPzsnY8zMTLFzx9Us7JmnaRpqrbSS" +
            "kISzqZwWQFAhYJWWyiOP/gWvuuE13Hn3/VRFZSMKUgmbI/M5xHfXE0whIAVIAgSVJCSiIeGrqCRBZVUAUZ5kpApdKsfS5RfK83jf" +
            "sGFZMIyEpyOIhKs6K9zIIlfUAVFESkISVJLwVFQgqAikwE21zz567KfLOOnPzskYm2emuXbHdhb2zNM0DbVWWqUUzqaSBBWVpCCC" +
            "kgQVFRL2H1zkX/z0r3DPez5MrRWVjShIJfSK/CyHudZlZqxUQgdIgkopUGsoRSB8FcWEKAJJqFUSUJ5kpCqdUjhRO/xSZwvvrps4" +
            "VoMJT0cQCVd1VriRRbbWASgiJSEJKkl4KioQVARS4KbaZx899tNlnPRn52SMmd4UO6+5moU98zRNQ62VVhKS8FSqlRBaAgFUaq2k" +
            "hAMHD/NTP7+Ld7/nwywdPwHKRhREwpZUfjxP8P0s8dw6REJhJIKhlFCrkBAEAoHw1VSSoDxJKgoJVEM3Qxad4DfLFt7uJhZrQUYS" +
            "vhZBJFzVWeFGFtlaB6CIlIQkqCThXJQRgaAiUArsts9eexygyzjpz87JGDO9aXZes52FPfM0TUOtlVYSknAuKiFUKiGsUVFRKaXw" +
            "yKN/zq/u/h3eee8HefyJYyAbEiTAZRnyD3OM61ji+XVIBTpAEiCoJDwpjCSsp5IElfVkREaEwFDoRD6fSV6XzdxRpzhQCwFMOF9B" +
            "JFzVWeFGFrmiDogiUhKSoJKEcxFBRoKKQCmw24vYa48DdBgn/dk5GWNmZoqdO65mYc88TdNQa6WVhCT8VUSQJ6msURH5yMc+xW//" +
            "3hu46573c/DQETYqSAFmM+ClWealHuNShwwIHSABCa0gq0LCGQTCKpU1ypMSqAgKFD6TCf6EHrc7zZcsnJZwPoJIuKqzwo0ssrUO" +
            "QBEpCUlQScK5yIgCQUWgFNhtn3322E+XcdKfnZMxZnrT7LxmOwt75mmahlorrSQk4XyorKeSBJXWsA754Ec+wa2v/xPecff9HDh0" +
            "hI0ILSnA1gx4Ccu8jCUucYhIh2AgBJCvCAmoJOFMonwVhSBDIEAFHmWSfemxj2keq4XTEv4qQSRc1VnhRha5og6IIlISkqCShHNR" +
            "RgSCikApsNs+++yxny7jpD87J2PM9KbZec12FvbM0zQNtVZaSUjC+VJZTyWBWqVVa+X+Dz3Ef/lvb+Xtd9/PgYOH2YggrQJckSHX" +
            "ZYmXucQlDpBQWBVWyaqE05KwnjIiZwoqIJVVAQQ+k0nenBne6hSP1cJpCU8liISrOivc6CJbHYAiUhKSoJKEcxNlJKgIlAK77bPX" +
            "HgfoMk76s3Myxkxvip3XXM3CnnmapqHWSisJSTgfKklQWU+lpZKE4XDI+x/4KLe94S3cced9HDx8BORpC9IqwGUZ8sMs8YMcY4tD" +
            "JBQgBPlLkdAKCWdSSGiprAooAiJrglTCZ9PwxvR4i9McqsGEpxJEwlWdFW50ka11AIhISUiCShLORUYUCCoCpcBu++y1xwG6jJP+" +
            "7JyMMdObZuc121nYM0/TNNRaaSUhCV8rlTUqrSTUWknCsFY+/NAnueU/v4m33flenji6hMrTFVoSwnNT+Yk8wcvqMSaRDpBAWC+A" +
            "QEg4JxUSrJKAjAhBjGgw4ct0uTV93uIUT9RgwrkEkXBVZ4UbXWRrHQAiUggJCCThnBRpBRWBUmC3ffba4wBdxkl/dk7GmJmZYueO" +
            "q1nYM0/TNNRaaSUhCU+HikopBZU1w1ppWSufePgz7P7N13LH3fdz/PhJVDYiCISpyCtzmB11mWmkAAVZFZIAolBKUEnCOCpJWKOi" +
            "QkBGhABH6PAfOlu4czjFsqGGkXC2IBKu6qywy0WudACKSElIgkoSzkUZEQgqAqXAbvvstccBuoyT/uycjDEzM83OHdtZ2DNP0zTU" +
            "WmklIQlPh0oSaq0koaXSUmkl4bOf/xKv/NX/yFvuuBcFlY0oSCVMRV6Zw3xPXaaHtAqQMBIQCCSiIeGrqCRBZVUAURA5LaChZMAJ" +
            "JvnFznO5dzjJcg2GkbBeEAkv6qxwo4tc6QAUkZKQBJUkPBUVCCoCpcBu++y1xwG6jJP+7JyMsXlmmmt3bGdhzzxN01BrpVVK4UJQ" +
            "SYKKymmKSkrh0ONH+D9/+t9z5z0fYDAYorIRBamEqQL/N0f4ey5xkRWBToAEqySMBJAkPBWVJKi0lK+IVGEisESHXbmYO93E4zWY" +
            "sF4QCS/qrHCji1zpABSRkpAElSQ8FRUIKgKlwG777LPHfrqMk/7snIwx05tm5zXbWdgzT9M01FppJSEJF0KtlSSsp1JrpSQcPHyE" +
            "V7xqN3e+6/0cXToOykYURMJFqfxTjnI9S1zigEroAIloSALIqkAktMLZVEKQr1ARSGCoTFA5zAQL6fM2ptlfC6cltIJIuKqzwo0u" +
            "srUOABEpCUlQScJTUYGgIlAK7LbPXnscoMs46c/OyRgzM9Ps3LGdhT3zNE1DrZVWEpKwUSrjqKBUpZTCw5/+c3b9xu9x97s/wJEj" +
            "R9moICFclgE/xBLXs8RlDpEQJGEkqEBIZFVIOINKCCKrAoiMyIgYUOhEPpeG388Mt9cpHquFACYEkXBVZ4UbXWRrHQAikoSSoJKE" +
            "cxFBRoKKQCmw2z577XGALuOkPzsnY8zMTLFzx9Us7JmnaRpqrbSSkIQLRaWlkgQUWaWi8tAnHuGWW9/I29/5PvYfXGSjghTghRly" +
            "Hcv8AMe4zCEDoAMkgEB4UsJIOINAOE1lVVD5CiEBoQY+ywR70+MtTvGF2qGVgISrOivscpErHYAiUhKSoJKEcxJEIKgIlAK77bPX" +
            "HgfoMk76s3Myxkxvmmt3bOeWm+dpmoZaK60kJOFCUllPJQm1VloCH/rIx7n19W/mjrvv48DBw2xEaEkIV2TAS7LMy1ziUk9RCZ1A" +
            "FBIUEiCAYZUk4WwqZ1NpGU6L8GeZZC899jLFl2qHAtSEq8oKu1jkSgegiJSEJKgk4VyUEYGgIlAK7LbPXnscoMs46c/OyRgzvSmu" +
            "3XE1t9w8T9M01FppJSEJF5pKSyUJLZVaK0mh1iHvf+BjvP5Nb+OOu+7jsf2H2IggrRBmM+D6LPMyj/ECB0goCAlhjEAIZ1M5m4II" +
            "EQwJKDyaCd6cGd7iNPtroSZcVVa4kUW21gEgIiEkASQJ5ybKSFARKAV222evPQ7QZZz0Z+dkjJneFNfuuJpbbp6naRpqrbSSkIQL" +
            "SSUJKipJaKm0apVSQq3yoQc/wWv/YC9vueNeDi0eYSOCtApwaYb8gyzxQx7jYodASCC0wipZFRLOpJCgjMiTBJFVQVoVCX9RJnkT" +
            "Pfba46CFbZ0VdrnI1joARCSEJIAk4VxkRIGgIlAK7LbPXnscoMs46c/OyRgzvSl27tjOws2/RNM01FppJSEJzxSVNSprVJJQa+XD" +
            "H3uYhVvfyO13vpfHnziGytMVWhLCllR+ojzBy4bHmEI6QFgnEINISSCMpdJKQq2SAIK0ZI2BA3T5T7mIP6lTXN4ZsstDbK0DQESS" +
            "kASUJJyLyqqgIlAK7LbPXnscoMs46c/OyRgzM1Ps3HE1C3vmaZqGWiutJCThmaSiUkpBRSUJtQ5Z8/CnP8vu17yWvW+7h+PHT7JR" +
            "QSBMFPjFHOZ7hsv0GNIBwqokPMlAkRgIY6kkQSFAVVZJS6CDLKXLr+ZiHs0Ev+ohrqwDoCIQQhJAknAuMqJAUBEoBXbbZ689DtBl" +
            "nPRn52SMmd40O6/ZzsKeeZqmodZKKwlJeKaotJJQayUJKmtUWkn4wpcf42d/+TfY97Z7IEFlIwpSCZtS+YUc4VqX2awIJJAEBJEE" +
            "qIEiIayREaWVBBUCVkhAGRECGkQ6qRxkE3/cneH7h09wWR2ySpIAASQJ5yIjCgQVgVJgt3322uMAXcZJf3ZOxtg8M821O7azsGee" +
            "pmmotdIqpfD1I7VCKaCiPEmllMLRpSX+r5+5gbe+4z2srJxCZSMKUgkTgX/F47zEY1xMRaAACSiEQBFqSIAwnmAkBgUiEFaJiBZK" +
            "hkDQQCQyEgSSAJKEp6ICQUWgFNhtn3322E+XcdKfnZMxNvemufaa7SzsmadpGmqttJKQhPOh8rVKwhqFRGqFBKQlIajUWimlsP/g" +
            "Ij/3K7/BO+6+nyeOLrFRBZFwcSo/mmNczzFeUAdUQgdJggaQhNOSoNJKwhqRGIy0FEIrVEWkpKIFCYU1AiGBEESS8FRUIKgIlAK7" +
            "7bPXHgfoMk76s3MyxuaZKa7dcTULe+ZpmoZaK60kJOF8qbSScC4qrSScSTSAnE1FxCqlFD79Z59j96tfyx1338ehxSNsVJAQXpAB" +
            "L88SL2OJyx1QhQ4hYSR8hbSScAbBSAwi64kgBJGCQCIQUFpJgACShHMTZSSoCJQCu+2z1x4H6DJO+rNzMsbm3jTXXrOdhT3zNE1D" +
            "rZVWEpJwvlTOVxLOJBoSRkR5kkpLZVX42Ccf4Zbb/pDb73wvj+0/xEYFCXB5hnx/lvlBl7jcU1SgEBJQTkt4UhKeJBBWCSKrgkoA" +
            "GS+MhJEQhIRzEkQgqAiUArvts88e++kyTvqzczLG5t4U1+64moWb52mahlorrSQk4XyorFE5WxJUkrAmCQJRSFhPBHmSShKqgtL6" +
            "0IOf5HVv2Mfb7nwvX37sIBsRWhLCt2bAi7PMD7jE5Z6iEgotgbBeElpBSDibytcijISRcG6ijAQVgVJgt3322WM/XcZJf3ZOxtjc" +
            "m+LaHVezcPM8TdNQa6WVhCScD5U1KiprktBKwrkk4Wwq64kg1CopUKs88OAnef2b3spb334vX37sEBsRpBXC5RlwHcv8oMe4lAES" +
            "CkICcloYCaeFkYSzqbTCU5NVYSSMhHMTZSSoCJQCu+2zzx776TJO+rNzMsZMb5qd12xnYc88TdNQa6WVhCScD5U1KmtUktBKwhqB" +
            "JEQRSMI4KiASQJDTVJKg8uGHPslr/2Afe2+/h4OHjrARQVoBnp/KD7PEj3CUi6wEKIHQCqtkVUg4g0grBJW/SgATUJJwToIIBBWB" +
            "UmC3ffbZYz9dxkl/dk7GmOlNsXPHdhZu/iWapqHWSisJSTgfKmtUVGqtlFJoJWG9MJLQCiMJ56KikPZJWJYAAB2ASURBVAiCQBJq" +
            "rbQEPvqJR1i49Y3su+PdHHn8KBsRWtLqR34yT3B9XaJHpQOEr0gYCSgp4etDlJGgIlAK7LbPXnscoMs46c/OyRgzvWmu3bGdW26e" +
            "p2kaaq20kpCE86GyptbKiRMn+eL+A3zLCy6hmZwgYSS0EiABIQlrkqCShPUEgtQKKYEqRlpWWfOZP/8ce15zG298812cOHGSjQoi" +
            "oRv4uRzm++oSPSoFKKwJJARphSCShGeSCgQVgVJgt3322uMAXcZJf3ZOxpjpTbNzx3YWbp6naRpqrbRKKZwvFZVV4QtfeowbfuN3" +
            "+J657fzAS76HVlIopXBaICmgJEGllYSvJhoSqVWSAlQUklBrpZUSvrz/ID/7yzfzx/veyYVQkEpoIq/IEV7sMn2HSCiBJCinBalA" +
            "SXimqUBQESgFdttnnz3202Wc9GfnZIyZ3jQ7d2xn4eZ5mqah1korCUk4HyoqKiqf+8KX+de/8Ovc9e4P8P/u+UX+/s7vZnrTJpJQ" +
            "OoWwKgktlVIKKq0kjKXIGllTBWullMKJkyf5qZ+/kTe/9V0cP36SjSpIJXQC/zxP8HKXeIGnEOgQElAgUAhVSULCM0JGFAgqAqXA" +
            "bvvstccBuoyT/uycjDHTm2LnjqtZuHmepmmotdJKQhLOh4qKSutzX3iMn/ml3dx+531c+oLn8Yuv+AlefO13s6W/GQJJSAJKSgEC" +
            "yHpJOJuMKGuUEQkgUIdDOt0uX3rsAK/6tVdzx1338/gTx9ioglTCllT+lxzj5R7jUgdIKEgSlNMSRgJIKwkXkowoEFQESoHd9tlr" +
            "jwN0GSf92TkZY6Y3zc4d21m4eZ6maai10kpCEs6HikpL5fNffIyfmd/N2+68jyR8+5Uv5J//2I9w3ff9HS55/nNoJYVCIJCE9ZIw" +
            "nkBQQSCsUgRUVEopfOrRz/Kbv/MHvPXt97L/wCIbFQTCpRlwHcu8nCWucIUhoUNIwlfIqpBwQamsCioCpcBu++y1xwG6jJP+7JyM" +
            "MdOb5tod27nl5nmapqHWSisJSTgfKiotlc9/8TFeMb+b2++8j1IKIFd9x5X82D9+Odd/39/lkuc/F4VOCUloJWG9JDwVlScpskql" +
            "JfCJhz/D7972R7z1He/hy48dZOMkwOUZ8v05zg9ylMvrgP+vPTgBk7su0Dz+fX9VnX+6q1K5T0gTIBzirZvMTouJpDkSQkIOCIfi" +
            "gbczj7Nz2LjrDoWz67irD9XJrM4qCbOi6HAToAPdSKML47bPHs8cDwqCItBH0mmuJJ3O0d2/d+vfTWsSKmxDgcI+fD4RyEiIFxMC" +
            "GRCvBlNmA8I2BkKAkgu0OEcfWSpRob7BVJDP1bJsyWK2bCqSJAkxRlKSkMR42MY2Kdt09fTyhWKJtvYOQgjYRsA7334yF61dzrln" +
            "v595c2aSCkGAEKMkMUYSmDKDxKFscyTbpGI0Ehj4x395hL+/7R5af/gTurfvpFrCCHGshjhb+zjf/dR7ECMCIFEmjBGHEAhRPWNT" +
            "JmxjIAQouUCLc/SRpRIV6htMBflcHcuWLGLLpiJJkhBjJCUJSYyHbWyTsk1nTy9XFEu0tncgiVFGEm8/7SQuXr+cNeeewawZ0zBG" +
            "CgiQhCSOJMokXsTGHM42KdukbPNPD/2CG25rpaX1Abb3Pk01hBkl5miYlQxwIf3M8SBGBEASYDAgfkMS1bIpMyBsYyAEKLlAi3P0" +
            "kaUSFeobTAX5XC2NSxazeVORJEmIMZKShCTGwza2Sdmms6eXK4olWts7kIRtJF4g3vaWhXz00tWcd/b7mT5tMigQQkCAJA4lgS0k" +
            "DmeDRMo2h7KNJGKMSMI2//TQL7j+pm20tD3Azr5nqYYwo8R0RS5iL+vZzVRHAhDEIQQYEBLVMxgDwjYGQoCSC7Q4Rx9ZKlGhvsFU" +
            "kM/V0bhkEZs3FUmShBgjKUlIYjxsY8psbNPZ00tT8Wra2n+KJGyTkhghiYXHz+dTH7uAdeedSSFfhyRCCIyRKBNjJPFSbGMbSRwq" +
            "xkjKNo889gRbrr+N2++6n+d37aFawoCok/mEdrPO/UxyJAMIEGCERJmRRLWMwZQJ2xgIAUou0OIcfWSpRIX6BlNBPldH45JFbN5U" +
            "JEkSYoykJCGJ8bCNbVK26ezppalYoq29A0nY5lBCgJk9ezp/+YVPsX7VmWRCIGSEFJABCUmkbCMJAZaQDRKHso0kYoxIwjYgUo4R" +
            "xIgnOnsoffM6brmjnf0HDlItYYwIgi+G5zgnDlBwJGACAlEmbCNRJsBI4pWyDQjbGAgBSi7Q4hx9ZKlEhfoGU0E+V0fjkkVs3lQk" +
            "SRJijKRCCIyXbWzKjDGd3b00FUu0tXcgCdscShJj8nUT2fi1L7LyrNPJKKAQCCEgCQGSsA0SKdlYQhxdjBFJpGwjCdtgQxB9zzxH" +
            "8at/yw23tmGbagVMRGQEf6rnWeV+pjhiREYgCZsXGBASr5htQNjGQAhQcoFtzrGTLJWoUN9gKsjnamlcsojNm64iSRJijKQkIYnx" +
            "sI1tUsZ0dvfSVCzR1t6BJGxTiSRsU1OT5eqv/AWrzllKvq4WSWQyAUnYRhICbEMIyMYS2IgyicOZGEEykrCNzQjbSLD/wCB/9u+/" +
            "zp13/3f2DuyjWsIYUSPzKe3hfO9ltocwEAAJbJAEGBskASYlifGyDQjbGAgBSi7Q4hx9ZKlEhfoGU0E+V0vj0sVs3lgkSRJijKQk" +
            "IYnxsI1tUrbp7Oml6coSbfd3IAnbHI0kbDNn9gyaPv9RVp61hBnTJoNAQQhhmxAECCRG2IyQEIezKTM2IyRG2MY2YKTA9t6n+euN" +
            "W7i77UGefW431RLGiCmKXKC9rPFe5vsgEZEBJMqEbSQBZpSQGBebMgPCNgZCgJILtDhHH1kqUaG+wVSQz9XRuHQRmzcWSZKEGCMp" +
            "SUhiPGxjm5RtOnt6aSqWaGvvQBK2eSmSSC2on8dnLr+Q885ZwuwZ00iFEJBEShIp20giJcokDmdsAcY2kkjZZpSxGfHLJzr59ndu" +
            "YVvbg+zofZpqCQNipoZZyQDr6GeBBxkCMogQhG0OJyTGx8akhG0MhAAlF2hxjj6yVKJCfYOpIJ+rpXHpYjZvLJIkCTFGUpKQxHjY" +
            "xjYp23T29NJULNHW3oEkbDNebz31RD500UpWnr2EebNnAiaEgCRSEmBAIiVGWUI2SBzKNr9lbJDABtsY+Pkjv+K6G+7i7nsfpGdH" +
            "H9UzII7REOewj7X0U+8hjAkSwthCEmDGSMI2kjgaU2YDwjYGQoCSC7Q4Rx9ZKlGhvsFUkM/V0bh0EZs3FkmShBgjKUlIYjxsY5uU" +
            "bTp7ermiWKK1vQNJ2Ga8gsRbT1vIhjVns3r5Uo6dOwsQISNAgJECRyOJI9kmZRtJpGxjm5Rt/vlnj3Ljba1s++E/0NXdS/WMgHka" +
            "5mz2sY5+6j1IRGQwICQxyhxKEkdnbMqEbQyEACUXaHGOPrJUokJ9g6kgn6ujcekiNm8skiQJMUZSkpDEeNjGNinbdPX00lQs0dre" +
            "gSRs87II3vaWhVyyfjlrz13GrJnTSIUQSElCEi8iIQ5ng2RsMCBGGYPBNpKwzT//7FFuuLWVO1t/zPYdT1MdM0rM1jAr2ctF9DPH" +
            "QxgRAEmMMiDApCRxNDZlBoRtDIQAJRfY5hw7yVKJCvUNpoJ8vpbGJYvZvLFIkiTEGElJQhLjYRvbpGzT1dNL01UlWu/rQBK2ebkk" +
            "cdopx/ORS1ezevlSpk+dQggBSUhCEiNskBgjicMZECnbpIQwZoxtUjGaf/n5o3z/5m3c1foAvTufoVrCgJiqyEXq50LvYYojAciI" +
            "ETZIlAkwICQwIA5nymxA2MZACFDyZLY5x04yVKJCfYOpIJ+ro3HpIjZvLJIkCTFGUpKQxHjYxjYp23T19NJ0VYnW+zqQhG1eCUks" +
            "qJ/LZy7fwIbzz2FSrhYFEULAgAAxyhKBUZaQDRIvYrAMERC/EWMEjA2PPf4Uf3f9Vm68vY1du/upljBGJDKf1h7Wxz3kiWQBYVKS" +
            "AGGbVAjCNpI4lDGYMmEbAyFAyQVanKOPLJWoUN9gKsjnamlcupjNG4skSUKMkZQkJDEetrFNyjZdPb00FUu0tncgCdu8IhLYzJwx" +
            "leIVn+GCVWeSzQYkIQVEmYQkfkNCNpYQL2YbSURHMIQQiDGScowggcRTXdu5+hvXcdPt93Lg4CDVEsaIrMwV2sVZHmCyhwiAEBJl" +
            "wgaJMgNC4jA2ZQaEbQwoQLMLtDhHH1kqUaG+wVQwKV/HsiWL2LyxSJIkxBhJhRAYL9uYMhvbdPb00lQs0dbegSRs80pJwjYTkho2" +
            "/nUTa889g5qaLEiEEBAgCUk4RiRhCdkg8VJijEgiZRtJ2GbMc7t38x+/fg3X/eAuhmOkWsIYIcGfaBfnu59pHsaIDGUStpEoE5IB" +
            "cSTbgLCNAQVo9mS2OcdOMlSiQn2DqSCfr6VxySI2b7yKJEmIMZKShCTGwza2Sdmms6eXpitLtN3fgSRsUw1J2KamJsvXvvxvOH/F" +
            "GRQm5ZEghIAkbCPAgCRSAiyBjSiTOFKMEUlIwjYp28QYkWD//kGu+PJGbt92P/39A1RLGCNqZD6mfta6n3kewkAgZUBIwjYSZUIY" +
            "RJmwDQjbGFCAZk9mm3PsJEMlKtQ3mAryuToalyxi86YiSZIQYyQlCUmMh21sk7JNZ08vTcUSbe0dSMI21ZKEbebMns6ffvZDrF7+" +
            "AWbNnAoYKSACxoQQ+A0JbEZIiMPZJmWblCRStjHG0YQQ2N67k+ZvfZ+tLT+i7+nnqJYwRkxVZDUDrKOf432QiAiARJmwjSTAjJCQ" +
            "jUkJ2xhQgGYXaHGOPrJUokJ9g6kgn6tl2ZLFbNlUJEkSYoykJCGJ8bCNbVK26ezppalYoq29A0nY5tUgCTDHzZ/HJz+8jtUrljJv" +
            "zkxsCCEgiVQIgRgjokwiJcokjiY6gkESxmBG2AbB4090cc11t9LS+gA9O/qoljBGzNQwKxjgAvo53oMMITJAkIg2EocQkrEpE7Yx" +
            "oADNsUALOfrIUokK9Q2mgnyulmVLFrNlU5EkSYgxkpKEJMbDNrZJ2aazp5emYom29g4kYZtXjQDDW045nkvWr2DV8qXMnzcHCSQh" +
            "CRBgJDFGpIRlZIE4jDEYjBFijG1sY5uHH32c62/exra2B+ns7qV6BsQ8DXEm+1jLXk7wQYzIUCZjCyGQOZywjQEFaI4FWsjRR5ZK" +
            "VKhvMBXkc7UsW7KYLZuKJElCjJGUJCQxHraxTco2nT29XFEs0dregSRs82qTxFtOOZ4Na85h7cozOHbebMBIARASSAIB5kUkcSTb" +
            "jDAgRtjGNtgYeOjhx7hp673c1fYAT3XuoHpGwBxFGrWPC72HBR4EhDAgRJkEGBskyoRtDChAcyzQQo4+slSiQn2DqSCfq6VxyWI2" +
            "byqSJAkxRlKSkMR42MY2KQNd3TtoKpZobe9AErZ5rZx2yglcsn4Fa1aewdzZMxAgBSRBACFeRCDEoWwzQmAbDJIAY4Ntxjz08GPc" +
            "eHsbW+/+Md09O6mOGSVmaJiVDHAxezjGQxghgUiJUQYDErYxoADNsUALOfrIUokK9Q2mgny+jsYli9i8sUiSJMQYSUlCEuNhG9uk" +
            "DHR176CpWKK1vQNJ2Oa1IomTTqznwxevYt15jcyaPhVJhIwAIYmUEMakhEAclW1sAyIEiNFIwtEYY5uHH32c7998N7e1tNO781mq" +
            "Z0AUFNmgfi71HqY4EoAgRhkkykTKNgYUoDkWaCFHH1kqUaG+wVSQz9XSuHQxmzcWSZKEGCNjJDFGEkdjG9ukDHR176DpyhKt93cg" +
            "Cdu81o6ZN4vPXr6BD16wkkm5WkJGSIExkjiSJGwjiSPZBgwISdgmFR3BjPjVE51suf42bri1jV27+qmWMEZkZP4o7GbtcD8FIllA" +
            "GEmMEinbGFCA5lighRx9ZKlEhfoGU0E+V0fj0kVs3lgkSRJijCAhfksSL8U2tkkZ6OreQVOxRGt7B5KwzWtKAptpUwt86c8/xWUX" +
            "rkQBJBFCICUJSUjCNpKwjSQqsY0kYoykpAAYMDGaMd29fWz81vf57g/uZHBwiGoJY0SQ+ZOwm9XD/UwlkgqABJKwwTYGFKA5Fmgh" +
            "Rx9ZKlGhvsFUMClfx7L3L+LbzVdSWzsRx4gZJYkxkjga22BjwEBX9w6aiiVa2zuQhG1ea5KwTepv/vMVrFvVyMQJE0AihIAkUpJw" +
            "jKRCCNhGEi/JJhokygwI29gm1T+wj682b2HLdbczODREtYQxwhKf0y7Wu5+ZHsJARkKCaMBgQAGaY4Ft5NhJlkpUqG8wFeTzdTQu" +
            "WcyWv7mKTAjYEIJISSJlm5QkxkjCNpKwjW1SBrq6d9BULNHa3oEkbPO7IAnb1NYmXNn0adavOpNpUyajAEECBAbEiBACthFgCdmM" +
            "kDiUTVnEFhK/YZsYIxLsHdjPX339Gm66vY1du/upljBGTJC5VP1c4H7mexAjAiCBDQYUoDkWaCFHH1kqUaG+wVSQCYGFJ9ZzZdOn" +
            "WNF4OrZJhRCQxJEkkbKNJFK2sU3KQFf3DpqKV9Pa/lMkYZvfFUnYZtaMqfzRJy5m3eozmTt7OqmggBDGhBCQhG0OIyGOZGwBEZtR" +
            "EtiAiREk2LHzab557U3ccscP6d35DNUSxojJiqzUAOvdz0k+iBEpAQYUoNkFWpyjjyyVqFDfYI6idmLCaaeeyGcvv5DzV3yAbDaL" +
            "bSQxRhJjbCOJlCRsY5uUga7uHTQVr6a1/adIwja/S5KwzXHz53L5h9ay5twPcMzcWaRCCEgiJQnbiDKJlCiTOJoYI5JI2WZMtBHw" +
            "6ye7ufb627nznh/T1bOTagljxAwNs5x9XMAeTvAgw0BApBSg2ZNpcY4+MlSiQn2DeQk12SxvO20hH7lkNatXfIAphTxjJHGkEAK2" +
            "SdlmjDFd3b00FUu0tncgCdv8zgkwnHLSAi5et5zVKz7AgmPngkASkhgjyiQOJQnbSOJQthljgwS2SdnGNg8/9mv+/ta7ueueB3iq" +
            "awfVMyDmaphl7GMt/ZzsgwwjBASZZqbQ4hx9ZKhEhfoGMw5vfctCPrjhXM5tPJ15c2aSyQRSkkhJIiWJMbYZY0xXdy9NxRKt7R1I" +
            "wja/T6eefDwb1pzN2pXLqD92DmCkQEoSEmWiEkkcyTY2IyTKjA22MSb1s0d+yU2338udrQ/wVOd2qmNGiVka5iz2sYF+FngQA0Gm" +
            "2VNoIUcfGSpRob7BjIMkjl9wDBvWnM2KM0/nxAXHMjGZAIgQhCTGSMI2hzKmq7uXK64qcc99HUjCNr9vp560gIvXrWDtecs4Zt4M" +
            "REBBCIFAiCNJ4ki2kYRtUjZIZky0wWDMzx75FTfd3sbWbT+mq6eX6pgxM4is0D4u0h7mxyEkU/JktpGnjwyVqFDfYMZBEqnpUyez" +
            "ZuUZrF99Jm87dSG1tQkhBCTxUozp6u7liquauee+/4EkbPN6cOKCY7ns4lVctPYcZk2fCgGCAkeSxBhJVGZsRthGEmBAxGjA2OaR" +
            "Xz7BD265m5u3/pCdfc9SPQMip8h67eVj3sM0hml2gW3k6CNLJSrUN5hxkgSGCUmWlWe9n49cupr3vuNUJk6ciBSQBBhJSMKmzKSM" +
            "6erupalYorW9A0nY5vdOgGHenJl87pMXcdkF55HLTSQEgQRmhCQkYRtJiDIJ20hijM0LTMoGSdgRCWI0KQO/fqqba793G9+/+R52" +
            "7+6nWsIYIcGfhF2sinv5jvO0UkcfWSpRof4PI0iMkyRSAha/92187uMXsbzxfWQygRgjmUyGlCQkMSbGSGdPL03FEm3tHUjCNq8L" +
            "EtgUCnmKTZ/msg0rCQKFABJBAoQkJJEyIBskXsyAsI1tQIQAMRoJYjRjevueoflb1/N3393K0PAw1RLGCASfz+yiM2b4SZzITrJU" +
            "ovy89zwWsskCUJZxkoRtUgvqj+Hjl63l0x9dz4Rs4OBQpCab5Ui26ezppalYoq29A0nY5vVCEraxzdVf+XMuPP9scrUTkUQIAUnY" +
            "ZowoCwFsJHF0xhEsIwQ2SKRijEhiYP9+/lPztVzznVs5cHCQagljRI1MHWafxUFEJcrPfddDIVt7MlINr0AIgVkzprLy7CVc2fRp" +
            "CpNyDA9HQhCSSEVHUl09O2kqlmhr70AStnk9kYRt6mon8u++8AkuWHUWM6ZNQYAkJGGbIIHEGAFmlCiTGGMDMkSwQPyWbWKMpPbu" +
            "28dXm6/lhlvbeO753VTPgBBgjk652e/435kJubcjTeAVymQyTJk8iff/4Xv48hc/w7w5M5FEKoRAykBXTy9NxRJt7R1IwjavN5Kw" +
            "zZzZ0/nM5RtYd94yjpkzk5QUkMQoEYKwzWEkxKGMLYSJGAySSNkGjA0Itu94mm/9t5u55Y772N7bx++C6maddl8mKbxPChN5hQQo" +
            "BPK5WpYtWcwnP7Ked5x2ErUTE4RQEKmunl6aiiVa2zuQhG1ejyRhm+OPO4bLLjqPNSvPoP7YOQghCUmkJHEkSRyNbcCAGGVsRsQY" +
            "kcTjT3Tx3Rtb2Lrtfp7q2sFrTcm0E/52Qt3MyxQyeaogiVRd3UTe9wfv5pL15/C+xe9i+rQpjOnevpOmYonW9g4kYZvXLwHmlIXH" +
            "sf78s1hz7hmcuOBYUgpCCNtIQhKHE5KxhcRhbJOyQWKEbVIxRgw8+qsnuWnrvdxx94/49RPdvJZUk5v10WTy/CtDZsJ8pCxVkEQq" +
            "kwn8wXvfzoa1Z7NsyWLmzZ4Bhq7tO7niqmZa2zuQhG3eCE5eeBwXnH8WF55/JvXHzCElBVICFASIl8M2ICTKjA22MSDg4cd+zU1b" +
            "72Xrth/x5FM9vAaih4d2KVNT9/Zk2gnfzEzI/ysp1FIlSdgm9e53nsoFq8/knGUNLJg/l+7tfTQVS7Td/1MkYZs3ipMXHsdF685h" +
            "3XmNzJ83CyRCyCBAEmBskMR42UYSEsRoxhiwzc9/8Ti33PFDtm67nyc7t/OqsgeHh/Y9JkLI1U454ZvZummrFbJTeTVIYJM6/rhj" +
            "WLuqkYvXnkNNNsO//Q+baL2vA0nY5o3kuPlz+eCGlVy24TxmTp+CJEIIHE6kJF4mYzPCgGMk9fiTXdxwWyvfu3EbO/ue5dVix33D" +
            "+3e1i7KaupmXJJOPLYaaiSeBAq+ymTOmcu6Zp7N2VSPXXHczd9/7EyRhmzeaObNn8LmPX8hHLl5NrrYWBZGSxCghURUDtsEm9VT3" +
            "Dq793u1894a72L1nLy+PAXEEe3iwb/+up74kUiE7tXbqCf81WztluUJ2Mq8ySeRytRxXPw878vOHH+eNSBK2qaur5Ut/8Qk+8aG1" +
            "ZEJAEilJvJpsM+bZ53fzX675Ad/YfAMxmmrYcWD4wJ7/OfD0YxeKF9TUTl05YfL8KzMT8ot5DUjCNm90krBN6it/+cdcvGY5kybl" +
            "kMCMEmBeOVGBxIEDB9n47ev5xjU3sH//QV6pOLT/Vweef+pLgwNP3yjGKCRJ4Zgv1uRmfSxkk+N401FJwjaFQp7T//W7mDwpTwgC" +
            "zGvFFgpiYGAf9z/4v9izZ4AYIy+Xhw/2Dg48c/OB55/8gh33i0OoZuLCZNLcP6upm3mpQnYyb/p/yufqyGQC4gXitWFAIrWnf4Dh" +
            "4WFeLnu4f2jfc3cf2N355Xhw388pE4eSajI1uXfV5GZ/siY342KFzCTe9P8Fe3jv0L7n7z64Z/s3hg/u6cAepEy8SEgyE3LvzuZn" +
            "fmxCbuYlUmYSb3pDcxzeO7j/2bsG+3duiQf2/MSO+3mBqESaEGrq3plMmvvHNblZH+ZNb2iDA89uPdi//RvDB3b/A/YBDiGOShMy" +
            "Nbl3TJg6/8uZmty7FDJTpEwtIN70umfHAceh3XFw4KGDu3u+Nnxg94N23M8RxEuRssrUzE3ycz+fSSY1hJq60xQyBVDgTa9Xtof3" +
            "xYN7/3H44N7/c3Dvjmvi4P5HsQepQIxTTd20DTW5WR8ME/LvUchOk5SAMrzpdcLR9gHi8J44OPCzg/293xra9+yddtzPSxAvR8hM" +
            "qamdtiJbO21NNpn0fmUmzOVNrwuOg88MH9jTMbjvuTsGB57dShx8mnH4v7gTBKknct0nAAAAAElFTkSuQmCC";

        private static void Draw(int s, string path)
        {
            using (var ms = new MemoryStream(Convert.FromBase64String(MarkPng)))
            using (var src = Image.FromStream(ms))
            using (var bmp = new Bitmap(s, s, PixelFormat.Format32bppArgb))
            using (var g = Graphics.FromImage(bmp))
            {
                g.SmoothingMode = SmoothingMode.AntiAlias;
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                g.Clear(Color.Transparent);
                g.DrawImage(src, 0, 0, s, s);
                bmp.Save(path, ImageFormat.Png);
            }
        }
    }
}
