using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Web.Script.Serialization;

class UpdaterTests {
 static int checks;
 static void Check(bool condition,string name){checks++;if(!condition)throw new Exception(name);}
 static void Reject(Action action,string name){bool rejected=false;try{action();}catch(Exception){rejected=true;}Check(rejected,name);}
 static string Metadata(string tag,string zipUrl,long bytes) {
  return new JavaScriptSerializer().Serialize(new {tag_name=tag,draft=false,prerelease=false,assets=new[]{new {name="SteelEmpire-Rework-"+tag+"-PatchOnly.zip",browser_download_url=zipUrl,size=bytes},new {name="SHA256SUMS.txt",browser_download_url="https://github.com/"+UpdatePackage.Repository+"/releases/download/"+tag+"/SHA256SUMS.txt",size=200L}}});
 }
 static void Zip(string path,string extra,string version) {
  using(var a=ZipFile.Open(path,ZipArchiveMode.Create)){
   foreach(string name in new[]{"Install-Patch.ps1","PatchEngine.cs","Restore-Patch.ps1","patch-manifest.json",extra}){
    if(name==null)continue;using(var w=new StreamWriter(a.CreateEntry(name).Open(),Encoding.UTF8))w.Write(name=="patch-manifest.json"?"{\"version\":\""+version+"\"}":"fixture");
   }
  }
 }
 [STAThread] static int Main(string[] args) {
  if(args.Length==1 && args[0]=="--ui")return HangarTests.Run();
  if(Environment.GetEnvironmentVariable("STEEL_UPDATER_FIXTURE_CHILD")=="1"){File.WriteAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"restarted.txt"),"ok");return 0;}
  string root=Path.Combine(Path.GetTempPath(),"SteelUpdaterTest-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(root);
  try {
   string prefs=Path.Combine(root,"play.ini");
   var profile=PlayProfile.Read(prefs);
   Check(!profile.Quick&&profile.Mode==0&&profile.Shape==PlayProfile.FullHD,"initial launch preferences");
   string original="[ddraw]\r\nwidth=123\r\nrenderer=auto\r\nshader=Nearest neighbor\r\nd3d9_filter=1\r\n[other]\r\nwidth=7\r\n";
   var screen=new System.Drawing.Rectangle(0,0,1920,1080);
   var work=new System.Drawing.Rectangle(0,0,1920,1032);
   string cfg=profile.Configure(original,work,screen);
   Check(cfg.Contains("width=1920\r\nheight=1080")&&cfg.Contains("border=false")&&cfg.Contains("maintas=true"),"uncropped Full HD on 1080p monitor");
   Check(cfg.Contains("renderer=opengl")&&cfg.Contains("shader=SteelFullHD.glsl")&&cfg.Contains("d3d9_filter=0")&&!cfg.Contains("renderer=auto")&&!cfg.Contains("Nearest neighbor"),"Full HD shader replaces old filter");
   Check(profile.Configure(cfg,work,screen)==cfg,"Full HD configuration is idempotent");
   var qhd=new System.Drawing.Rectangle(0,0,2560,1440);
   cfg=profile.Configure(original,new System.Drawing.Rectangle(0,0,2560,1392),qhd);
   Check(cfg.Contains("width=1920\r\nheight=1080")&&cfg.Contains("border=true")&&cfg.Contains("posX=-32000")&&cfg.Contains("posY=-32000"),"centered Full HD window on QHD");
   var hd=new System.Drawing.Rectangle(0,0,1366,768);
   cfg=profile.Configure(original,hd,hd);
   Check(cfg.Contains("width=1360\r\nheight=765")&&cfg.Contains("maintas=true"),"small monitor fallback");
   profile.Shape=3;profile.Save(prefs);profile=PlayProfile.Read(prefs);
   cfg=profile.Configure(original,new System.Drawing.Rectangle(0,0,3840,2112),new System.Drawing.Rectangle(0,0,3840,2160));
   Check(cfg.Contains("width=2560\r\nheight=1440")&&cfg.Contains("maintas=false")&&cfg.Contains("shader=Nearest neighbor")&&cfg.Contains("d3d9_filter=1"),"legacy QHD and explicit filters remain available");
   profile.Mode=1;profile.Shape=0;profile.Quick=true;profile.Save(prefs);profile=PlayProfile.Read(prefs);
   Check(profile.Quick&&profile.Mode==1&&profile.Shape==0,"saved launch preferences");
   cfg=profile.Configure(original,work,screen);
   Check(cfg.Contains("fullscreen=true")&&cfg.Contains("windowed=true")&&cfg.Contains("maintas=true")&&cfg.Contains("[other]\r\nwidth=7")&&cfg.Contains("renderer=auto"),"borderless with original ratio");
   Check(profile.Configure(cfg,work,screen)==cfg,"configuration is idempotent");
   string classic=profile.Configure("[ddraw]\r\nrenderer=opengl\r\nshader=SteelFullHD.glsl\r\n",work,screen);
   Check(classic.Contains("renderer=opengl")&&classic.Contains("shader=Nearest neighbor")&&!classic.Contains("SteelFullHD.glsl"),"classic pixel filter with existing renderer");
   profile.Mode=2;Check(profile.Configure(original,work,screen).Contains("windowed=false"),"exclusive mode");
   profile.Mode=0;profile.Shape=1;cfg=profile.Configure(original,work,screen);Check(cfg.Contains("width=1280")&&cfg.Contains("height=720"),"window geometry");
   string name="SteelEmpire-Rework-v0.10.0-PatchOnly.zip",url="https://github.com/"+UpdatePackage.Repository+"/releases/download/v0.10.0/"+name;
   var r=UpdatePackage.ParseRelease(Metadata("v0.10.0",url,500));Check(r.Version==new Version("0.10.0")&&r.ZipName==name,"release metadata");
   Check(UpdatePackage.ParseRelease(Metadata("v0.10.0.1",url.Replace("v0.10.0","v0.10.0.1"),500)).Version>new Version("0.10.0"),"four-part hotfix version");
   Reject(delegate{UpdatePackage.ParseRelease(Metadata("v0.10.0","https://evil.invalid/patch.zip",500));},"foreign asset rejected");
   Reject(delegate{UpdatePackage.ParseRelease(Metadata("v0.10.0",url,0));},"zero size rejected");
   Reject(delegate{UpdatePackage.ParseRelease(Metadata("v0.10.0",url,UpdatePackage.MaxZipBytes+1L));},"oversize rejected");
   Reject(delegate{UpdatePackage.ParseRelease(Metadata("../../evil",url,500));},"tag traversal rejected");
   string zip=Path.Combine(root,"good.zip");Zip(zip,"payload/own.txt","0.10.0");string hash=UpdatePackage.Hash(zip);long size=new FileInfo(zip).Length;
   Check(UpdatePackage.ExpectedHash("\ufeff"+hash+"  "+name+"\n",name)==hash,"BOM checksum");
   Check(UpdatePackage.ExpectedHash(hash+" *"+name,name)==hash,"binary checksum");
   Reject(delegate{UpdatePackage.ExpectedHash(hash+"  "+name+"\n"+hash+"  "+name,name);},"duplicate checksum rejected");
   Reject(delegate{UpdatePackage.ExpectedHash("",name);},"missing checksum rejected");
   UpdatePackage.Verify(zip,size,hash);checks++;
   Reject(delegate{UpdatePackage.Verify(zip,size+1,hash);},"wrong size rejected");
   Reject(delegate{UpdatePackage.Verify(zip,size,new string('0',64));},"wrong hash rejected");
   string hdStage=Path.Combine(root,"hd-stage"),hdFile=Path.Combine(root,"SteelArt035.delta");
   Directory.CreateDirectory(hdStage);
   foreach(bool corrupt in new[]{false,true}){
    if(corrupt)File.WriteAllText(hdFile,"keep");
    bool requested=false;
    try {
     UpdateLauncher.HdDelta(root,hdStage,null,delegate(string source,string path,int limit,Action<int> progress){
      requested=source=="https://github.com/pol2002co-cloud/steel-empire-rework/releases/download/v0.40.0/SteelArt035.delta"&&
                path==Path.Combine(hdStage,"SteelArt035.delta")&&limit==HDUpgrade.DeltaSize;
      using(var file=File.Create(path))file.SetLength(corrupt?limit:10);
     });
     throw new Exception("invalid downloaded HD delta accepted");
    }catch(InvalidDataException){Check(requested,"missing or broken HD delta re-requested and verified");}
    Check(corrupt?File.ReadAllText(hdFile)=="keep":!File.Exists(hdFile),"local HD data untouched after rejection");
   }
   string dest=Path.Combine(root,"installed");UpdatePackage.Extract(zip,dest,"0.10.0");Check(File.ReadAllText(Path.Combine(dest,"payload/own.txt"))=="fixture","nested payload extracted");
   Reject(delegate{UpdatePackage.Extract(zip,dest,"0.10.0");},"existing folder untouched");
   Reject(delegate{UpdatePackage.Extract(zip,Path.Combine(root,"wrongversion"),"0.10.1");},"manifest version rejected");
   foreach(string bad in new[]{"../escape","/absolute","C:/escape","payload/../../escape","payload/own.txt","PAYLOAD/OWN.TXT"}){
    string badZip=Path.Combine(root,"bad"+checks+".zip");Zip(badZip,bad,"0.10.0");
    if(bad=="payload/own.txt"||bad=="PAYLOAD/OWN.TXT")using(var a=ZipFile.Open(badZip,ZipArchiveMode.Update)){using(var w=new StreamWriter(a.CreateEntry("payload/own.txt").Open()))w.Write("duplicate");}
    string badDest=Path.Combine(root,"reject"+checks);Reject(delegate{UpdatePackage.Extract(badZip,badDest,"0.10.0");},"unsafe path "+bad);Check(!Directory.Exists(badDest),"no files before archive path validation");
   }
   Check(UpdatePackage.Quote("C:\\Game Folder\\") == "\"C:\\Game Folder\\\\\"","quoted paths");
   Reject(delegate{UpdatePackage.Quote("bad\"path");},"quote injection rejected");
   // Download uses the actual bounded streaming path against a local HTTP fixture.
   using(var server=new System.Net.HttpListener()){
    int port;var socket=new System.Net.Sockets.TcpListener(System.Net.IPAddress.Loopback,0);socket.Start();port=((System.Net.IPEndPoint)socket.LocalEndpoint).Port;socket.Stop();
    server.Prefixes.Add("http://localhost:"+port+"/");server.Start();
    var thread=new System.Threading.Thread(delegate(){for(int i=0;i<2;i++){var c=server.GetContext();byte[] bytes=File.ReadAllBytes(zip);c.Response.ContentLength64=bytes.Length;c.Response.OutputStream.Write(bytes,0,bytes.Length);c.Response.Close();}});thread.Start();
    string downloaded=Path.Combine(root,"download.zip");UpdatePackage.Download("http://localhost:"+port+"/patch",downloaded,UpdatePackage.MaxZipBytes);UpdatePackage.Verify(downloaded,size,hash);checks++;
    Reject(delegate{UpdatePackage.Download("http://localhost:"+port+"/patch",Path.Combine(root,"oversize.zip"),1);},"bounded download rejected");thread.Join();server.Stop();
   }
   if(args.Length==1&&args[0]=="--live"){
    System.Net.ServicePointManager.SecurityProtocol=(System.Net.SecurityProtocolType)3072;
    string live=Path.Combine(root,"live.json");UpdatePackage.Download("https://api.github.com/repos/"+UpdatePackage.Repository+"/releases/latest",live,2*1024*1024);
    var info=UpdatePackage.ParseRelease(File.ReadAllText(live,Encoding.UTF8));Check(info.ZipUrl.StartsWith("https://github.com/"),"live GitHub metadata");Console.WriteLine("Live latest: "+info.Tag+" ("+info.ZipSize+" bytes)");
   }
   string applyStage=Path.Combine(Path.GetTempPath(),"SteelReworkUpdate-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(applyStage);
   try {
    string game=Path.Combine(root,"Game Folder");Directory.CreateDirectory(game);
    File.Copy(System.Reflection.Assembly.GetExecutingAssembly().Location,Path.Combine(game,"SteelReworkLauncher.exe"));
    string package=Path.Combine(applyStage,"patch.zip");Zip(package,null,"0.10.0");
    using(var a=ZipFile.Open(package,ZipArchiveMode.Update)){a.GetEntry("Install-Patch.ps1").Delete();using(var w=new StreamWriter(a.CreateEntry("Install-Patch.ps1").Open(),Encoding.UTF8))w.Write("param([string]$GamePath)\n[IO.File]::WriteAllText((Join-Path $GamePath 'applied.txt'),$GamePath)\n");}
    Environment.SetEnvironmentVariable("STEEL_UPDATER_FIXTURE_CHILD","1");
    try {Check(UpdatePackage.Apply(new[]{"--apply",applyStage,game,Int32.MaxValue.ToString(),UpdatePackage.Hash(package),"0.10.0",new FileInfo(package).Length.ToString()})==0,"apply worker succeeded");}
    finally {Environment.SetEnvironmentVariable("STEEL_UPDATER_FIXTURE_CHILD",null);}
    Check(File.ReadAllText(Path.Combine(game,"applied.txt"))==game,"installer receives literal game path");
    for(int i=0;i<100&&!File.Exists(Path.Combine(game,"restarted.txt"));i++)System.Threading.Thread.Sleep(20);
    Check(File.Exists(Path.Combine(game,"restarted.txt")),"new launcher restarted");
    Check(File.Exists(Path.Combine(applyStage,"install.log")),"installer log retained");
    File.Delete(Path.Combine(game,"restarted.txt"));
    string failStage=Path.Combine(Path.GetTempPath(),"SteelReworkUpdate-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(failStage);
    try {
     string failZip=Path.Combine(failStage,"patch.zip");Zip(failZip,null,"0.10.0");
     using(var a=ZipFile.Open(failZip,ZipArchiveMode.Update)){a.GetEntry("Install-Patch.ps1").Delete();using(var w=new StreamWriter(a.CreateEntry("Install-Patch.ps1").Open()))w.Write("throw 'fixture installation rejected'\n");}
     Reject(delegate{UpdatePackage.Apply(new[]{"--apply",failStage,game,Int32.MaxValue.ToString(),UpdatePackage.Hash(failZip),"0.10.0",new FileInfo(failZip).Length.ToString()});},"installer failure reported");
     Check(!File.Exists(Path.Combine(game,"restarted.txt")),"failed installer does not restart");
    }finally{Directory.Delete(failStage,true);}
   }finally{Directory.Delete(applyStage,true);}
   Console.WriteLine("PASS: "+checks+" updater checks; metadata, release ownership, checksums, bounded download, safe extraction, manifest, quoting, installer invocation, failure, restart");return 0;
  }catch(Exception e){Console.WriteLine("FAIL after "+checks+" checks: "+e.GetType().Name+" "+e.Message);return 1;}finally{Directory.Delete(root,true);}
 }
}
