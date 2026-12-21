using System;
using System.IO;
using System.Drawing;
using System.Drawing.Imaging;
using System.Reflection;
using System.Windows.Forms;
internal static class HangarTests {
 static int checks;
 static void Check(bool ok,string note){if(!ok)throw new Exception(note);checks++;}
 static void Click(Form f,string id){((Button)f.Controls[id]).PerformClick();Application.DoEvents();}
 static void Mouse(Control key,string method){
  key.GetType().GetMethod(method,BindingFlags.Instance|BindingFlags.NonPublic).Invoke(key,new object[]{EventArgs.Empty});
 }
 static void PaintKey(Control key,Bitmap target){
  using(var g=Graphics.FromImage(target))
  using(var e=new PaintEventArgs(g,key.ClientRectangle))
   key.GetType().GetMethod("OnPaint",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(key,new object[]{e});
 }
 static bool SamePixels(Bitmap a,Bitmap b){
  for(int y=0;y<a.Height;y++)for(int x=0;x<a.Width;x++)
   if(a.GetPixel(x,y)!=b.GetPixel(x,y))return false;
  return true;
 }
 static void Hover(Control key){
  // Repaint into a reused buffer without a separate WM_ERASEBKGND.
  using(var before=new Bitmap(key.Width,key.Height))
  using(var reused=new Bitmap(key.Width,key.Height)){
   Mouse(key,"OnMouseLeave");
   PaintKey(key,before);
   using(var g=Graphics.FromImage(reused))g.Clear(Color.Magenta);
   Mouse(key,"OnMouseEnter");PaintKey(key,reused);
   Mouse(key,"OnMouseLeave");PaintKey(key,reused);
   Check(SamePixels(before,reused),"stale pixels on hover exit: "+key.Name);
  }
 }
 static void CyclePages(UpdateLauncher f){
  Click(f,"page0");Click(f,"art2");
  using(var first=new Bitmap(f.Width,f.Height))
  using(var last=new Bitmap(f.Width,f.Height)){
   f.DrawToBitmap(first,f.ClientRectangle);
   for(int i=0;i<4;i++){
    Control key=f.Controls[new[]{"news0","article2","copy","project"}[i]];
    Mouse(key,"OnMouseEnter");key.Update();
    Click(f,"page"+((i+1)%4));
   }
   f.DrawToBitmap(last,f.ClientRectangle);
   Check(SamePixels(first,last),"page transition left an old hover or page behind");
  }
  Click(f,"art0");
 }
 static void Snap(Form f,string name){
  using(var bmp=new Bitmap(f.Width,f.Height)){
   f.DrawToBitmap(bmp,new Rectangle(Point.Empty,bmp.Size));bmp.Save(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,name+".png"),ImageFormat.Png);
  }
 }
 public static int Run(){
  UpdateLauncher.SetProcessDPIAware();Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
  string tmp=Path.Combine(Path.GetTempPath(),"SteelHangar-"+Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(tmp);
  string prefs=Path.Combine(tmp,"SteelReworkLaunch.ini"),file=Path.Combine(tmp,"SteelReworkCoffee.ini");
  try{
   Check(UpdateLauncher.CoffeeLink(tmp)==null,"no donation link by default");
   foreach(string raw in new[]{"url=http://toss.me/no","url=https://ko-fi.com.fake.site/x","url=file:///a","url=https://foo@toss.me/id","url=https://toss.me/abc\nother=x","url=https://github.com/bad","url=1234567890"}){
    File.WriteAllText(file,raw);Check(UpdateLauncher.CoffeeLink(tmp)==null,"invalid link accepted");
   }
   File.Delete(file);
   Check(!UpdateLauncher.Newer(new Version("0.18.17.2")),"reject rollback");
   Check(UpdateLauncher.Newer(new Version(UpdatePackage.CurrentVersion))==UpdateLauncher.VersionLabel.EndsWith("-dev"),"upgrade dev to release only once");
   Check(!UpdateLauncher.Newer(new Version("0.35.0")),"reject previous release");
   Check(UpdateLauncher.Newer(new Version(UpdatePackage.CurrentVersion+".1")),"hotfix");
   foreach(int w in new[]{800,1024,1280,1920,2560,3840}){
    var r=new Rectangle(0,0,w,w*9/16);float z=UpdateLauncher.Fit(192,r);
    Check(z*968<=w && z*646<=r.Height,"screen fit");
   }
   foreach(float z in new[]{1f,1.25f,1.5f,.8f}){
    if(z!=1)new PlayProfile{Shape=3,Mode=1,Quick=true}.Save(prefs);
    using(var f=new UpdateLauncher(tmp,true,z)){
     f.StartPosition=FormStartPosition.Manual;f.Location=new Point(-32000,-32000);f.ShowInTaskbar=false;f.Show();Application.DoEvents();
     if(z==1)Check(f.profile.Shape==PlayProfile.FullHD&&f.profile.Mode==0&&!f.profile.Quick,"recommended profile");
     else Check(f.profile.Shape==3&&f.profile.Mode==1&&f.profile.Quick,"read legacy QHD profile");
     for(int p=0;p<4;p++){
      Click(f,"page"+p);Check(f.page==p,"navigation");
      foreach(Control c in f.Controls)if(c.Visible)Check(f.ClientRectangle.Contains(c.Bounds),"layout bounds "+c.Name);
      foreach(Control c in f.Controls)if(c.Visible && c is Button)Hover(c);
      if(z==1 || p==0 || p==3)Snap(f,"preview-"+(int)(z*100)+"-"+p);
     }
#if COFFEE_QR
     Check(f.HasCoffeeQr && !f.Controls["coffee"].Visible,"QR must suppress external links even when configured");
#else
     Check(!f.HasCoffeeQr && f.Controls["coffee"].Visible==(z!=1),"configured payment visibility");
#endif
     Check(f.Controls["project"].Visible,"project link available");
     CyclePages(f);
     for(int i=0;i<3;i++){
      Click(f,"page0");
      var news=f.Controls["news"+i];
      Check(news.Text.StartsWith("F"+(8-i)+" ")&&news.Text==f.Controls["article"+i].Text,"game shortcut labels");
      Click(f,news.Name);Check(f.page==1&&f.article==i,"news deep link");
     }
     Click(f,"article5");Check(f.article==5,"older article");
     Click(f,"page0");Click(f,"art1");Check(f.picture==1,"banner");
     if(z==1)Snap(f,"preview-night");
     foreach(string key in new[]{"mode","shape"}){
      bool isMode=key=="mode";
      using(var picker=f.MakePicker((Button)f.Controls[key],isMode)){
       int count=isMode?3:6;
       Check(picker.Items.Count==count,"all screen choices");
       for(int i=0;i<count;i++){
        picker.Items[i].PerformClick();
        Check((isMode?f.profile.Mode:f.profile.Shape)==i,"selected choice");
       }
      }
     }
     Click(f,"quick");Check(f.profile.Quick!=PlayProfile.Read(prefs).Quick,"quick toggle not yet saved");
     Click(f,"reset");Check(!f.profile.Quick&&f.profile.Mode==0&&PlayProfile.Read(prefs).Shape==PlayProfile.FullHD,"reset saved");
     if(z==1){
      foreach(string fileName in new[]{"SteelRework.exe","ddraw.dll","ddraw.ini"})File.WriteAllText(Path.Combine(tmp,fileName),"[ddraw]\r\nrenderer=auto");
      Click(f,"quick");Click(f,"run");Check(PlayProfile.Read(prefs).Quick,"save profile on launch");
      string cfg=Path.Combine(tmp,"SteelReworkDisplay.ini");
      Check(File.ReadAllText(cfg).Contains("renderer=opengl")&&File.ReadAllText(cfg).Contains("shader=SteelFullHD.glsl")&&File.ReadAllText(cfg).Contains("windowed=true"),"create display configuration");
      Check(File.ReadAllText(Path.Combine(tmp,"ddraw.ini"))=="[ddraw]\r\nrenderer=auto","original display settings unchanged");
      foreach(string fileName in new[]{"SteelRework.exe","ddraw.dll","ddraw.ini","SteelReworkDisplay.ini"})File.Delete(Path.Combine(tmp,fileName));
     }
     f.Close();
    }
    File.WriteAllText(file,"url=https://buymeacoffee.com/example");Check(UpdateLauncher.CoffeeLink(tmp)!=null,"known domain");
   }
   Console.WriteLine("PASS "+checks+" interface checks");return 0;
  }catch(Exception ex){Console.WriteLine(ex);return 1;}
  finally{File.Delete(file);File.Delete(prefs);Directory.Delete(tmp);}
 }
}
