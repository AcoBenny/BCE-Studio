// BCE ANN native Windows launcher. Bundled CPython executes the isolated app.
using System;
using System.IO;
using System.Diagnostics;
using System.Text;
using System.Windows.Forms;
static class Launcher {
    static string Quote(string s) {
        var b = new StringBuilder("\"");
        int slashes=0;
        foreach(char ch in s) {
            if(ch=='\\'){slashes++;continue;}
            if(ch=='"'){b.Append('\\',slashes*2+1);b.Append('"');}
            else {b.Append('\\',slashes);b.Append(ch);}
            slashes=0;
        }
        b.Append('\\',slashes*2);b.Append('"');return b.ToString();
    }
    [STAThread] static int Main(string[] args) {
        try {
            string root=AppDomain.CurrentDomain.BaseDirectory;
            string python=Path.Combine(root,"runtime","python.exe");
            string script=Path.Combine(root,"docs","ann","product_server.py");
            if(!File.Exists(python)||!File.Exists(script)) throw new InvalidOperationException("BCE ANN package is incomplete.");
            var cmd=new StringBuilder("-E -s -B ").Append(Quote(script));
            foreach(string arg in args)cmd.Append(' ').Append(Quote(arg));
            var info=new ProcessStartInfo(python,cmd.ToString());
            info.WorkingDirectory=root;info.UseShellExecute=false;info.CreateNoWindow=true;
            using(var process=Process.Start(info)){process.WaitForExit();return process.ExitCode;}
        } catch(Exception e) {
            if(Array.IndexOf(args,"--no-browser")<0)MessageBox.Show(e.Message,"BCE ANN",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 2;
        }
    }
}
