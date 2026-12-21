using System;
using System.IO;
using System.Text;
using System.Windows.Forms;
using System.Diagnostics;
internal sealed partial class UpdateLauncher : Form {
 readonly string dir;
 bool checking;
 readonly bool offline;
 string ProfilePath {get{return Path.Combine(dir,"SteelReworkLaunch.ini");}}
#if REWORK_RELEASE
 internal const string VersionLabel="v"+UpdatePackage.CurrentVersion;
#else
 internal const string VersionLabel="v"+UpdatePackage.CurrentVersion+"-dev";
#endif
 public UpdateLauncher():this(AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\'),false,0){}
 internal UpdateLauncher(string home,bool preview,float testScale) {
  dir=home;offline=preview;
  InitHangar(testScale);
  if(!offline)Shown+=delegate{Check();};
 }
 internal static bool Newer(Version official) {
  Version local=new Version(UpdatePackage.CurrentVersion);
  return official>local || (official==local && VersionLabel.EndsWith("-dev",StringComparison.Ordinal));
 }
 static void OpenUrl(string url) {
  try { Process.Start(new ProcessStartInfo(url){UseShellExecute=true}); }
  catch(Exception ex){MessageBox.Show("기본 브라우저를 열 수 없습니다.\r\n"+ex.Message,"강철제국 리워크");}
 }
 void OpenProjectPage(string path){if(!offline)OpenUrl("https://github.com/"+UpdatePackage.Repository+path);}
 internal static string CoffeeLink(string folder) {
  // An optional, explicitly configured public page. Never infer a destination from an account or handle.
  try {
   string file=Path.Combine(folder,"SteelReworkCoffee.ini");
   if(!File.Exists(file)||new FileInfo(file).Length>2048)return null;
   string line=File.ReadAllText(file,Encoding.UTF8).Trim();
   if(!line.StartsWith("url=",StringComparison.OrdinalIgnoreCase))return null;
   string value=line.Substring(4).Trim();
   Uri uri;
   if(value.Length>512||value.IndexOfAny(new[]{'\n','\r','\t','\\','"', ' '})>=0||
    !Uri.TryCreate(value,UriKind.Absolute,out uri)||uri.Scheme!=Uri.UriSchemeHttps||
    !uri.IsDefaultPort||uri.UserInfo.Length!=0||uri.HostNameType!=UriHostNameType.Dns||
    uri.IsLoopback||uri.AbsolutePath=="/")return null;
   string host=uri.DnsSafeHost.ToLowerInvariant();
   foreach(string domain in new[]{"buymeacoffee.com","ko-fi.com","toss.me","qr.kakaopay.com","pay.kakao.com","toss.im","toon.at","twip.kr","patreon.com","github.com"})
    if((host==domain||host=="www."+domain)&&(domain!="github.com"||uri.AbsolutePath.StartsWith("/sponsors/",StringComparison.Ordinal)))return uri.AbsoluteUri;
  }catch(IOException){}catch(UnauthorizedAccessException){}
  return null;
 }
 void VisitCoffee(){
  if(coffee==null||offline)return;
  if(coffee!=CoffeeLink(dir)){MessageBox.Show(this,"주소가 변경되었습니다. 런처를 다시 열어 확인하세요.","개발자 커피");return;}
  if(MessageBox.Show(this,"브라우저에서 아래 후원 페이지를 엽니다.\r\n\r\n"+coffee+"\r\n\r\n주소와 받는 사람을 확인한 뒤 진행해 주세요.","개발자 커피",MessageBoxButtons.OKCancel,MessageBoxIcon.Information,MessageBoxDefaultButton.Button2)==DialogResult.OK)OpenUrl(coffee);
 }
 void Editor(string file){
  try{
   string path=Path.Combine(dir,file);
   if(!File.Exists(path))throw new FileNotFoundException("게임 폴더에서 "+file+" 파일을 찾지 못했습니다.");
   if(!offline)using(Process.Start(new ProcessStartInfo(path){UseShellExecute=false,WorkingDirectory=dir})){}
  }catch(Exception e){MessageBox.Show(this,e.Message,"에디터 실행");}
 }
 void ResetProfile(){
  try{var p=new PlayProfile();p.Save(ProfilePath);ApplyProfile(p);}
  catch(Exception e){if(offline)throw;MessageBox.Show(this,e.Message,"설정 저장");}
 }
 void ApplyProfile(PlayProfile p){profile=p;SyncProfile();}
}
