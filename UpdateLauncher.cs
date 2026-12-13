using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;

internal sealed class ReleaseInfo {
 public Version Version; public string Tag, ZipUrl, HashUrl, ZipName; public long ZipSize;
}

internal static class UpdatePackage {
 public const string Repository="pol2002co-cloud/steel-empire-rework";
 public const string CurrentVersion="0.29.2";
 public const int MaxZipBytes=64*1024*1024;
 public static ReleaseInfo ParseRelease(string json) {
  var root=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(json);
  if(root.ContainsKey("draft")&&(bool)root["draft"] || root.ContainsKey("prerelease")&&(bool)root["prerelease"])throw new InvalidDataException("정식 릴리스가 아닙니다.");
  string tag=(string)root["tag_name"]; Version version;
  if(!tag.StartsWith("v",StringComparison.Ordinal)||!Version.TryParse(tag.Substring(1),out version))throw new InvalidDataException("릴리스 버전 형식이 잘못되었습니다.");
  var result=new ReleaseInfo{Version=version,Tag=tag,ZipName="SteelEmpire-Rework-"+tag+"-PatchOnly.zip"};
  foreach(object item in (System.Collections.IEnumerable)root["assets"]) {
   var asset=(Dictionary<string,object>)item; string name=(string)asset["name"];
   if(name!=result.ZipName&&name!="SHA256SUMS.txt")continue;
   string url=(string)asset["browser_download_url"];
   string expected="https://github.com/"+Repository+"/releases/download/"+tag+"/"+name;
   if(!String.Equals(url,expected,StringComparison.Ordinal))throw new InvalidDataException("배포 파일 주소가 저장소와 일치하지 않습니다.");
   if(name==result.ZipName){if(result.ZipUrl!=null)throw new InvalidDataException("중복된 패치 파일입니다.");result.ZipUrl=url;result.ZipSize=Convert.ToInt64(asset["size"]);}
   else {if(result.HashUrl!=null)throw new InvalidDataException("중복된 검증 파일입니다.");result.HashUrl=url;}
  }
  if(result.ZipUrl==null||result.HashUrl==null||result.ZipSize<1||result.ZipSize>MaxZipBytes)throw new InvalidDataException("패치 또는 SHA256SUMS.txt가 없거나 크기가 잘못되었습니다.");
  return result;
 }
 public static string ExpectedHash(string text,string name) {
  string found=null;
  foreach(string raw in text.TrimStart('\ufeff').Split('\n')) {
   string line=raw.Trim(); if(line.Length<67)continue;
   string file=line.Substring(64).Trim().TrimStart('*'); if(file!=name)continue;
   string hash=line.Substring(0,64).ToLowerInvariant();
   foreach(char c in hash)if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))throw new InvalidDataException("체크섬 형식이 잘못되었습니다.");
   if(found!=null)throw new InvalidDataException("중복된 체크섬입니다.");found=hash;
  }
  if(found==null)throw new InvalidDataException("패치 체크섬이 없습니다.");return found;
 }
 public static string Hash(string path) {using(var stream=File.OpenRead(path))using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant();}
 public static void Verify(string path,long bytes,string expected) {
  if(new FileInfo(path).Length!=bytes||!String.Equals(Hash(path),expected,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException("다운로드 파일 검증 실패. 게임 파일은 변경하지 않았습니다.");
 }
 public static void Download(string url,string destination,int limit) {
  var request=(HttpWebRequest)WebRequest.Create(url);request.UserAgent="SteelEmpire-Rework-Updater/"+CurrentVersion;request.Timeout=30000;request.ReadWriteTimeout=30000;
  using(var response=(HttpWebResponse)request.GetResponse()) {
   if(response.ContentLength>limit)throw new InvalidDataException("다운로드 파일이 너무 큽니다.");
   using(var input=response.GetResponseStream())using(var output=new FileStream(destination,FileMode.CreateNew)) {
    byte[] buffer=new byte[16384];int n,total=0;
    while((n=input.Read(buffer,0,buffer.Length))>0){total=checked(total+n);if(total>limit)throw new InvalidDataException("다운로드 제한을 초과했습니다.");output.Write(buffer,0,n);}
   }
  }
 }
 public static void Extract(string zip,string destination,string version) {
  string prefix=Path.GetFullPath(destination).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar;
  var paths=new HashSet<string>(StringComparer.OrdinalIgnoreCase);long total=0;
  using(var archive=ZipFile.OpenRead(zip)) {
   if(archive.Entries.Count>1000)throw new InvalidDataException("패치 파일 수가 너무 많습니다.");
   // Validate the whole archive before creating any file.
   foreach(var entry in archive.Entries) {
    string name=entry.FullName.Replace('/',Path.DirectorySeparatorChar);
    if(String.IsNullOrEmpty(name)||Path.IsPathRooted(name)||name.IndexOf(':')>=0||name.IndexOf('\0')>=0)throw new InvalidDataException("안전하지 않은 ZIP 경로입니다.");
    string path=Path.GetFullPath(Path.Combine(destination,name));
    if(!path.StartsWith(prefix,StringComparison.OrdinalIgnoreCase)||!paths.Add(path.TrimEnd(Path.DirectorySeparatorChar)))throw new InvalidDataException("ZIP 경로가 중복되거나 압축 폴더 밖을 가리킵니다.");
    if((((uint)entry.ExternalAttributes>>16)&0xf000)==0xa000)throw new InvalidDataException("링크 파일은 설치할 수 없습니다.");
    total=checked(total+entry.Length);if(total>128L*1024*1024)throw new InvalidDataException("압축 해제 크기가 너무 큽니다.");
   }
   if(Directory.Exists(destination))throw new IOException("압축 해제 폴더가 이미 존재합니다.");
   Directory.CreateDirectory(destination);
   foreach(var entry in archive.Entries) {
    string path=Path.GetFullPath(Path.Combine(destination,entry.FullName.Replace('/',Path.DirectorySeparatorChar)));
    if(entry.Name.Length==0){Directory.CreateDirectory(path);continue;}
    Directory.CreateDirectory(Path.GetDirectoryName(path));
    using(var input=entry.Open())using(var output=new FileStream(path,FileMode.CreateNew)) {
     byte[] buffer=new byte[16384];int n;long count=0;
     while((n=input.Read(buffer,0,buffer.Length))>0){count=checked(count+n);if(count>entry.Length)throw new InvalidDataException("ZIP 내부 파일 크기가 잘못되었습니다.");output.Write(buffer,0,n);}
     if(count!=entry.Length)throw new InvalidDataException("ZIP 내부 파일이 잘렸습니다.");
    }
   }
  }
  foreach(string name in new[]{"Install-Patch.ps1","PatchEngine.cs","patch-manifest.json","Restore-Patch.ps1"})if(!File.Exists(Path.Combine(destination,name)))throw new InvalidDataException("필수 설치 파일이 없습니다: "+name);
  var manifest=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(Path.Combine(destination,"patch-manifest.json"),Encoding.UTF8));
  if((string)manifest["version"]!=version)throw new InvalidDataException("패치 내부 버전이 릴리스와 다릅니다.");
 }
 public static string Quote(string value) {if(value.IndexOf('"')>=0||value.IndexOf('\r')>=0||value.IndexOf('\n')>=0)throw new ArgumentException("잘못된 경로입니다.");return "\""+value+(value.EndsWith("\\",StringComparison.Ordinal)?"\\":"")+"\"";}
 [DllImport("kernel32.dll",SetLastError=true)] static extern IntPtr OpenProcess(uint access,bool inherit,int pid);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool QueryFullProcessImageName(IntPtr process,uint flags,StringBuilder path,ref int size);
 [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);
 public static bool GameBusy(string dir,int exceptPid,bool updating=true) {
  foreach(string name in new[]{"SteelEmpire","SteelRework","SteelRework169","SteelReworkQHD","SteelCharacterEditor","SteelEquipmentEditor","SteelReworkLauncher"})
   foreach(var process in Process.GetProcessesByName(name))using(process) {
    if(!updating&&(name.EndsWith("Editor")||name=="SteelReworkLauncher"))continue;
    if(process.Id==exceptPid)continue;
    IntPtr handle=OpenProcess(0x1000,false,process.Id);
    if(handle==IntPtr.Zero){if(!process.HasExited)return true;continue;}
    try {var path=new StringBuilder(32768);int length=path.Capacity;if(!QueryFullProcessImageName(handle,0,path,ref length))return true;if(String.Equals(Path.GetDirectoryName(path.ToString()),dir,StringComparison.OrdinalIgnoreCase))return true;}
    finally {CloseHandle(handle);}
   }
  return false;
 }
 public static int Apply(string[] args) {
  if(args.Length!=7)throw new ArgumentException("업데이트 인수가 잘못되었습니다.");
  string stage=Path.GetFullPath(args[1]),dir=Path.GetFullPath(args[2]).TrimEnd('\\');int parent=int.Parse(args[3]);
  string temp=Path.GetFullPath(Path.GetTempPath()).TrimEnd('\\')+"\\";
  if(!stage.StartsWith(temp+"SteelReworkUpdate-",StringComparison.OrdinalIgnoreCase)||Path.GetDirectoryName(stage)+"\\"!=temp)throw new InvalidDataException("업데이트 임시 경로가 잘못되었습니다.");
  string zip=Path.Combine(stage,"patch.zip");Verify(zip,long.Parse(args[6]),args[4]);
  string unpack=Path.Combine(stage,"install");Extract(zip,unpack,args[5]);
  try {using(var p=Process.GetProcessById(parent)){if(!p.WaitForExit(30000))throw new IOException("런처가 종료되지 않았습니다.");}}catch(ArgumentException){}
  if(GameBusy(dir,Process.GetCurrentProcess().Id))throw new IOException("게임·런처·에디터를 종료한 후 다시 업데이트해 주세요.");
  string powershell=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System),"WindowsPowerShell\\v1.0\\powershell.exe");
  var start=new ProcessStartInfo(powershell,"-NoProfile -STA -ExecutionPolicy Bypass -File "+Quote(Path.Combine(unpack,"Install-Patch.ps1"))+" -GamePath "+Quote(dir)){UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true,WorkingDirectory=unpack};
  string output,error;int exit;
  using(var p=Process.Start(start)) {
   string capturedError=null;var readError=new Thread(delegate(){capturedError=p.StandardError.ReadToEnd();});readError.Start();output=p.StandardOutput.ReadToEnd();p.WaitForExit();readError.Join();error=capturedError;exit=p.ExitCode;
  }
  File.WriteAllText(Path.Combine(stage,"install.log"),output+Environment.NewLine+error,Encoding.UTF8);
  if(exit!=0)throw new IOException("업데이트 설치 실패. 로그: "+Path.Combine(stage,"install.log")+Environment.NewLine+error);
  Process.Start(new ProcessStartInfo(Path.Combine(dir,"SteelReworkLauncher.exe")){UseShellExecute=false,WorkingDirectory=dir});return 0;
 }
}

internal sealed class PlayProfile {
 public int Shape=3, Mode=0; public bool Quick=false;
 public static readonly string[] Shapes={"4:3 · 기본 비율","16:9 · 1280 × 720","16:9 · 1920 × 1080","16:9 · 2560 × 1440","16:9 · 1600 × 900"};
 public static readonly string[] Modes={"창 모드","테두리 없는 전체 창","전체 화면"};
 public static PlayProfile Read(string path){
  var p=new PlayProfile();
  if(!File.Exists(path))return p;
  foreach(string line in File.ReadAllLines(path)){
   string[] kv=line.Split('=');int n;
   if(kv.Length!=2||!Int32.TryParse(kv[1],out n))continue;
   if(kv[0]=="shape"&&n>=0&&n<Shapes.Length)p.Shape=n;
   if(kv[0]=="mode"&&n>=0&&n<Modes.Length)p.Mode=n;
   if(kv[0]=="quick")p.Quick=n==1;
  }
  return p;
 }
 public static void Write(string path,string content,Encoding encoding){
  string tmp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
  try{File.WriteAllText(tmp,content,encoding);if(File.Exists(path))File.Replace(tmp,path,null);else File.Move(tmp,path);}
  finally{if(File.Exists(tmp))File.Delete(tmp);}
 }
 public void Save(string path){Write(path,"shape="+Shape+"\r\nmode="+Mode+"\r\nquick="+(Quick?"1":"0")+"\r\n",Encoding.ASCII);}
 public string Configure(string input,Rectangle work){
  int aspect=Shape==0?4:16, divisor=Shape==0?3:9;
  int width=new[]{1280,1280,1920,2560,1600}[Shape];
  int units=Math.Max(1,Math.Min(width/aspect,Math.Min(Math.Max(aspect,work.Width-32)/aspect,Math.Max(divisor,work.Height-80)/divisor)));
  var values=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase){
   {"width",(Mode==0?units*aspect:0).ToString()},{"height",(Mode==0?units*divisor:0).ToString()},
   {"windowed",Mode==2?"false":"true"},{"fullscreen",Mode==0?"false":"true"},
   {"border",Mode==0?"true":"false"},{"maintas",Shape==0?"true":"false"},{"boxing","false"},
   {"resizable","false"},{"savesettings","0"},{"adjmouse","true"},{"posX","-32000"},{"posY","-32000"}};
  var lines=new List<string>();bool active=false,found=false;
  foreach(string line in input.Replace("\r\n","\n").TrimEnd('\n').Split('\n')){
   string trim=line.Trim();
   if(trim.StartsWith("[")&&trim.EndsWith("]")){
    active=trim.Equals("[ddraw]",StringComparison.OrdinalIgnoreCase);lines.Add(line);
    if(active&&!found){foreach(var pair in values)lines.Add(pair.Key+"="+pair.Value);found=true;}
    continue;
   }
   int equals=trim.IndexOf('=');if(active&&equals>0&&values.ContainsKey(trim.Substring(0,equals).Trim()))continue;
   lines.Add(line);
  }
  if(!found){lines.Add("[ddraw]");foreach(var pair in values)lines.Add(pair.Key+"="+pair.Value);}
  return String.Join("\r\n",lines)+"\r\n";
 }
}

internal sealed partial class UpdateLauncher : Form {
 void Launch() {
  try {
   using(var gate=new Mutex(false,"Local\\SteelEmpireWideLauncher")){
    bool held;try{held=gate.WaitOne(0);}catch(AbandonedMutexException){held=true;}
    if(!held)throw new IOException("다른 런처가 게임을 실행 중입니다.");
    try{
     if(UpdatePackage.GameBusy(dir,Process.GetCurrentProcess().Id,false))throw new IOException("이미 실행 중인 게임을 종료한 뒤 다시 실행해 주세요.");
     var p=new PlayProfile{Shape=profile.Shape,Mode=profile.Mode,Quick=profile.Quick};
     string cfg=Path.Combine(dir,"SteelReworkDisplay.ini"),ini=Path.Combine(dir,"ddraw.ini"),exe=Path.Combine(dir,"SteelRework.exe");
     if(!File.Exists(exe)||!File.Exists(ini)||!File.Exists(Path.Combine(dir,"ddraw.dll")))throw new IOException("게임이 설치된 폴더에서 실행해 주세요.");
     PlayProfile.Write(cfg,p.Configure(File.ReadAllText(ini,Encoding.Default),Screen.FromControl(this).WorkingArea),Encoding.Default);
     p.Save(ProfilePath);
     var start=new ProcessStartInfo(exe){WorkingDirectory=dir,UseShellExecute=false};
     start.EnvironmentVariables["CNC_DDRAW_CONFIG_FILE"]=cfg;start.EnvironmentVariables["STEEL_REWORK_QUICK_START"]=p.Quick?"1":"0";
     if(!offline)using(var process=Process.Start(start)){} Status("실행 설정 저장 완료",true);
    }finally{gate.ReleaseMutex();}
   }
  }catch(Exception ex){MessageBox.Show(this,ex.Message,"실행 안내");}
 }
 void Check() {
  if(checking||offline)return;checking=true;update.Enabled=false;Status("업데이트 확인 중…",false);
  var worker=new BackgroundWorker();string stage=null;ReleaseInfo release=null;string hash=null;
  worker.DoWork+=delegate {
   ServicePointManager.SecurityProtocol=(SecurityProtocolType)3072;
   stage=Path.Combine(Path.GetTempPath(),"SteelReworkUpdate-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(stage);
   string json=Path.Combine(stage,"release.json");UpdatePackage.Download("https://api.github.com/repos/"+UpdatePackage.Repository+"/releases/latest",json,2*1024*1024);release=UpdatePackage.ParseRelease(File.ReadAllText(json,Encoding.UTF8));
   if(!Newer(release.Version))return;
   if(UpdatePackage.GameBusy(dir,Process.GetCurrentProcess().Id))throw new IOException("새 버전 "+release.Tag+"이 있습니다. 게임·다른 런처·에디터를 종료한 뒤 업데이트 확인을 눌러 주세요.");
   string sums=Path.Combine(stage,"SHA256SUMS.txt"),zip=Path.Combine(stage,"patch.zip");
   UpdatePackage.Download(release.HashUrl,sums,1024*1024);hash=UpdatePackage.ExpectedHash(File.ReadAllText(sums,Encoding.UTF8),release.ZipName);
   UpdatePackage.Download(release.ZipUrl,zip,UpdatePackage.MaxZipBytes);UpdatePackage.Verify(zip,release.ZipSize,hash);
  };
  worker.RunWorkerCompleted+=delegate(object sender,RunWorkerCompletedEventArgs e) {
   if(IsDisposed||Disposing)return;checking=false;update.Enabled=true;
   if(e.Error!=null){Status("업데이트 확인 실패",false,e.Error.Message);ClearStage(stage);return;}
   if(!Newer(release.Version)){Status("설치 가능한 새 버전 없음",true);ClearStage(stage);return;}
   try {
    if(UpdatePackage.GameBusy(dir,Process.GetCurrentProcess().Id)){Status("게임 종료 후 다시 확인",false);ClearStage(stage);return;}
    string workerPath=Path.Combine(stage,"SteelReworkUpdateWorker.exe");File.Copy(Application.ExecutablePath,workerPath);
    string args="--apply "+UpdatePackage.Quote(stage)+" "+UpdatePackage.Quote(dir)+" "+Process.GetCurrentProcess().Id+" "+hash+" "+release.Version+" "+release.ZipSize;
    Process.Start(new ProcessStartInfo(workerPath,args){UseShellExecute=false,WorkingDirectory=stage});Application.Exit();
   }catch(Exception ex){Status("설치 시작 실패",false,ex.Message);ClearStage(stage);MessageBox.Show(this,ex.Message,"업데이트 오류");}
  };worker.RunWorkerAsync();
 }
 static void ClearStage(string path){
  try{if(path!=null&&Path.GetFileName(path).StartsWith("SteelReworkUpdate-",StringComparison.Ordinal)&&
    String.Equals(Path.GetDirectoryName(path),Path.GetTempPath().TrimEnd('\\'),StringComparison.OrdinalIgnoreCase))
     Directory.Delete(path,true);}catch(IOException){}catch(UnauthorizedAccessException){}
 }
 [DllImport("user32.dll")] internal static extern bool SetProcessDPIAware();
 [STAThread] static int Main(string[] args) {
  try {if(args.Length>0&&args[0]=="--apply")return UpdatePackage.Apply(args);SetProcessDPIAware();Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);Application.Run(new UpdateLauncher());return 0;}
  catch(Exception ex){MessageBox.Show(ex.Message,"강철제국 업데이트 오류",MessageBoxButtons.OK,MessageBoxIcon.Error);return 1;}
 }
}
