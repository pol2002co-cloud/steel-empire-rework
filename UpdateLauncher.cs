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
 public const string CurrentVersion="0.18.17.1";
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

internal sealed class UpdateLauncher : Form {
 readonly string dir=AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
 readonly ComboBox resolution=new ComboBox(),display=new ComboBox();
 readonly CheckBox quick=new CheckBox();readonly Button run=new Button(),update=new Button();readonly Label status=new Label();bool checking;
 string ProfilePath {get{return Path.Combine(dir,"SteelReworkLaunch.ini");}}
 public UpdateLauncher() {
  Font=new Font("맑은 고딕",10);Text="강철제국 리워크 v"+UpdatePackage.CurrentVersion;ClientSize=new Size(476,433);
  FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;StartPosition=FormStartPosition.CenterScreen;
  var title=new Label{Text="강철제국 리워크",Left=22,Top=12,Width=280,Height=36,Font=new Font(Font.FontFamily,19,FontStyle.Bold)};
  Controls.Add(title);Controls.Add(new Label{Text="v"+UpdatePackage.CurrentVersion,Left=330,Top=22,Width=115,TextAlign=ContentAlignment.MiddleRight});
  foreach(var box in new[]{display,resolution}){box.DropDownStyle=ComboBoxStyle.DropDownList;Controls.Add(box);}
  Controls.Add(new Label{Text="화면 방식",Left=24,Top=66});display.SetBounds(130,60,320,30);display.Items.AddRange(PlayProfile.Modes);
  Controls.Add(new Label{Text="화면 비율",Left=24,Top=105});resolution.SetBounds(130,98,320,30);resolution.Items.AddRange(PlayProfile.Shapes);
  quick.SetBounds(24,140,280,27);quick.Text="빠른 시작 · 오프닝 건너뛰기";Controls.Add(quick);
  var reset=new Button{Text="기본값 복원"};reset.SetBounds(326,137,124,31);Controls.Add(reset);
  ApplyProfile(PlayProfile.Read(ProfilePath));reset.Click+=delegate{try{var p=new PlayProfile();p.Save(ProfilePath);ApplyProfile(p);}catch(Exception e){MessageBox.Show(this,e.Message,"설정 저장");}};
  status.SetBounds(24,180,426,45);Controls.Add(status);
  run.SetBounds(24,235,250,39);run.Text="게임 실행";Controls.Add(run);run.Click+=delegate{Launch();};AcceptButton=run;
  update.SetBounds(288,235,162,39);update.Text="업데이트 확인";Controls.Add(update);update.Click+=delegate{Check();};Shown+=delegate{Check();};
 }
 protected override void OnLoad(EventArgs e){
  base.OnLoad(e);
  var notes=new GroupBox{Text="최근 패치 노트",Left=24,Top=285,Width=426,Height=124};
  Controls.Add(notes);
  notes.Controls.Add(new Label{Left=12,Top=24,Width=401,Height=48,
   Text="v0.18.17.1  전승 병과 초상 · 기존 런처 업데이트 호환\r\nv0.18.16  전투 행동 대기 배속 · 전승 지휘 효과 · 지휘관 13인\r\nv0.18.15  전승 · 용병단별 보복 · 일식의 파수기\r\nv0.18.14  전투 고배속 행동 대기 단축\r\nv0.18.13  소장 급행 건설·연구 (비용 2배, 기간 절반)\r\nv0.18.12  전투 배속 F2 기본 · F3 6배 · F4 10배"});
  var history=new Button{Text="전체 패치 내역",Left=12,Top=78,Width=190,Height=32};
  var report=new Button{Text="버그 제보",Left=216,Top=78,Width=197,Height=32};
  notes.Controls.Add(history);notes.Controls.Add(report);
  history.Click+=delegate{OpenProjectPage("/releases");};
  report.Click+=delegate{
   string body="게임 버전: v"+UpdatePackage.CurrentVersion+"\r\n\r\n발생한 도시 또는 화면\r\n\r\n재현 순서\r\n1. \r\n\r\n기대한 결과\r\n\r\n실제 결과 및 오류 문구\r\n";
   OpenProjectPage("/issues/new?title="+Uri.EscapeDataString("[버그] ")+"&body="+Uri.EscapeDataString(body));
  };
 }
 void OpenProjectPage(string path){
  try{Process.Start(new ProcessStartInfo("https://github.com/"+UpdatePackage.Repository+path){UseShellExecute=true});}
  catch(Exception ex){MessageBox.Show(this,"기본 브라우저를 열 수 없습니다.\r\n"+ex.Message,"강철제국 리워크");}
 }
 void ApplyProfile(PlayProfile p){display.SelectedIndex=p.Mode;resolution.SelectedIndex=p.Shape;quick.Checked=p.Quick;}
 void Launch() {
  try {
   using(var gate=new Mutex(false,"Local\\SteelEmpireWideLauncher")){
    bool held;try{held=gate.WaitOne(0);}catch(AbandonedMutexException){held=true;}
    if(!held)throw new IOException("다른 런처가 게임을 실행 중입니다.");
    try{
     if(UpdatePackage.GameBusy(dir,Process.GetCurrentProcess().Id,false))throw new IOException("이미 실행 중인 게임을 종료한 뒤 다시 실행해 주세요.");
     var p=new PlayProfile{Shape=resolution.SelectedIndex,Mode=display.SelectedIndex,Quick=quick.Checked};
     string cfg=Path.Combine(dir,"SteelReworkDisplay.ini"),ini=Path.Combine(dir,"ddraw.ini"),exe=Path.Combine(dir,"SteelRework.exe");
     if(!File.Exists(exe)||!File.Exists(ini)||!File.Exists(Path.Combine(dir,"ddraw.dll")))throw new IOException("게임이 설치된 폴더에서 실행해 주세요.");
     PlayProfile.Write(cfg,p.Configure(File.ReadAllText(ini,Encoding.Default),Screen.FromControl(this).WorkingArea),Encoding.Default);
     p.Save(ProfilePath);
     var start=new ProcessStartInfo(exe){WorkingDirectory=dir,UseShellExecute=false};
     start.EnvironmentVariables["CNC_DDRAW_CONFIG_FILE"]=cfg;start.EnvironmentVariables["STEEL_REWORK_QUICK_START"]=p.Quick?"1":"0";
     using(var process=Process.Start(start)){} status.Text="실행 설정을 저장했습니다.";
    }finally{gate.ReleaseMutex();}
   }
  }catch(Exception ex){MessageBox.Show(this,ex.Message,"실행 안내");}
 }
 void Check() {
  if(checking)return;checking=true;update.Enabled=false;status.Text="GitHub 최신 버전을 확인하고 있습니다…";
  var worker=new BackgroundWorker();string stage=null;ReleaseInfo release=null;string hash=null;
  worker.DoWork+=delegate {
   ServicePointManager.SecurityProtocol=(SecurityProtocolType)3072;
   stage=Path.Combine(Path.GetTempPath(),"SteelReworkUpdate-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(stage);
   string json=Path.Combine(stage,"release.json");UpdatePackage.Download("https://api.github.com/repos/"+UpdatePackage.Repository+"/releases/latest",json,2*1024*1024);release=UpdatePackage.ParseRelease(File.ReadAllText(json,Encoding.UTF8));
   if(release.Version<=new Version(UpdatePackage.CurrentVersion))return;
   if(UpdatePackage.GameBusy(dir,Process.GetCurrentProcess().Id))throw new IOException("새 버전 "+release.Tag+"이 있습니다. 게임·다른 런처·에디터를 종료한 뒤 업데이트 확인을 눌러 주세요.");
   string sums=Path.Combine(stage,"SHA256SUMS.txt"),zip=Path.Combine(stage,"patch.zip");
   UpdatePackage.Download(release.HashUrl,sums,1024*1024);hash=UpdatePackage.ExpectedHash(File.ReadAllText(sums,Encoding.UTF8),release.ZipName);
   UpdatePackage.Download(release.ZipUrl,zip,UpdatePackage.MaxZipBytes);UpdatePackage.Verify(zip,release.ZipSize,hash);
  };
  worker.RunWorkerCompleted+=delegate(object sender,RunWorkerCompletedEventArgs e) {
   checking=false;update.Enabled=true;run.Enabled=true;
   if(e.Error!=null){status.Text="업데이트 확인을 마치지 못했습니다. "+e.Error.Message;return;}
   if(release.Version<=new Version(UpdatePackage.CurrentVersion)){status.Text="최신 버전입니다. v"+UpdatePackage.CurrentVersion;Directory.Delete(stage,true);return;}
   try {
    if(UpdatePackage.GameBusy(dir,Process.GetCurrentProcess().Id)){status.Text="게임 종료 후 업데이트 확인을 눌러 주세요.";Directory.Delete(stage,true);return;}
    string workerPath=Path.Combine(stage,"SteelReworkUpdateWorker.exe");File.Copy(Application.ExecutablePath,workerPath);
    string args="--apply "+UpdatePackage.Quote(stage)+" "+UpdatePackage.Quote(dir)+" "+Process.GetCurrentProcess().Id+" "+hash+" "+release.Version+" "+release.ZipSize;
    Process.Start(new ProcessStartInfo(workerPath,args){UseShellExecute=false,WorkingDirectory=stage});Application.Exit();
   }catch(Exception ex){status.Text="자동 설치를 시작하지 못했습니다.";MessageBox.Show(this,ex.Message,"업데이트 오류");}
  };worker.RunWorkerAsync();
 }
 [STAThread] static int Main(string[] args) {
  try {if(args.Length>0&&args[0]=="--apply")return UpdatePackage.Apply(args);Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);Application.Run(new UpdateLauncher());return 0;}
  catch(Exception ex){MessageBox.Show(ex.Message,"강철제국 업데이트 오류",MessageBoxButtons.OK,MessageBoxIcon.Error);return 1;}
 }
}
