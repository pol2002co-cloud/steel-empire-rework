using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.IO;
using System.Runtime.InteropServices;
using System.Reflection;
using System.Windows.Forms;

internal sealed partial class UpdateLauncher {
 const int W=968,H=646;
 const int Gold=0xF2C97C,Paper=0xF1F0E6,Muted=0xA8BEC8,Line=0x314753,Ink=0x091621;
 static Color C(int c){return Color.FromArgb(255,(c>>16)&255,(c>>8)&255,c&255);}
 static void Fill(Graphics g,int c,int x,int y,int w,int h){using(var b=new SolidBrush(C(c)))g.FillRectangle(b,x,y,w,h);}
 static void Rule(Graphics g,int c,int x,int y,int a,int b){using(var p=new Pen(C(c)))g.DrawLine(p,x,y,a,b);}
 static void Border(Graphics g,int c,int x,int y,int w,int h){using(var p=new Pen(C(c)))g.DrawRectangle(p,x,y,w-1,h-1);}
 static void Gloss(Graphics g,int a,int b,int x,int y,int w,int h){
  var r=new Rectangle(x,y,w,h);using(var brush=new LinearGradientBrush(r,C(a),C(b),90f)){brush.WrapMode=WrapMode.TileFlipXY;g.FillRectangle(brush,r);}
 }
 static void Gem(Graphics g,int x,int y,int r,int c){
  using(var b=new SolidBrush(C(c)))g.FillPolygon(b,new[]{new Point(x-r,y),new Point(x,y-r),new Point(x+r,y),new Point(x,y+r)});
 }
 static void Print(Graphics g,string text,int x,int y,int width,int size,int color,bool bold=false,int align=0,string face="Malgun Gothic"){
  using(var f=new Font(face,size,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel))
  using(var brush=new SolidBrush(C(color)))
  using(var sf=new StringFormat(StringFormat.GenericTypographic)){
   sf.Alignment=(StringAlignment)align;sf.LineAlignment=StringAlignment.Center;
   sf.FormatFlags=StringFormatFlags.NoWrap;
   sf.Trimming=StringTrimming.EllipsisCharacter;
   g.DrawString(text,f,brush,new RectangleF(x,y-size,width,2*size+1),sf);
  }
 }
 // Vector insignia, no icon-font or font download needed.
 static void Glyph(Graphics g,string kind,int x,int y,int col,float scale=1){
  var st=g.Save();g.TranslateTransform(x,y);g.ScaleTransform(scale,scale);g.SmoothingMode=SmoothingMode.AntiAlias;
  using(var p=new Pen(C(col),1.55f))using(var b=new SolidBrush(C(col))){
   p.LineJoin=LineJoin.Round;p.StartCap=p.EndCap=LineCap.Round;
   switch(kind){
    case "gear":case "wings":
     if(kind=="wings")for(int j=0;j<3;j++)foreach(int s in new[]{1,-1})
      g.FillPolygon(b,new[]{new Point(s*11,-3+4*j),new Point(s*(28-j*4),-7+5*j),new Point(s*(24-j*4),-3+5*j),new Point(s*11,-1+4*j)});
     for(int i=0;i<8;i++){g.FillRectangle(b,-1.4f,-9.4f,2.8f,3.1f);g.RotateTransform(45);}
     g.DrawEllipse(p,-7,-7,14,14);g.DrawEllipse(p,-3,-3,6,6);break;
    case "cup":
     g.DrawArc(p,-8,-3,12,10,0,180);g.DrawLine(p,-8,2,-8,-3);g.DrawLine(p,4,2,4,-3);g.DrawLine(p,-8,-3,4,-3);
     g.DrawArc(p,1,-3,7,6,-90,180);g.DrawLine(p,-9,9,8,9);
     g.DrawLine(p,-4,-6,-5,-9);g.DrawLine(p,0,-6,-1,-9);break;
    case "note":
     g.DrawRectangle(p,-7,-8,14,16);for(int j=-4;j<=4;j+=4)g.DrawLine(p,-3,j,j==4?1:4,j);break;
    case "bug":
     g.DrawEllipse(p,-5,-5,10,13);g.DrawArc(p,-3,-8,6,7,180,180);g.DrawLine(p,0,1,0,7);
     foreach(int s in new[]{-1,1})for(int n=-1;n<=1;n++)g.DrawLine(p,s*5,1+3*n,s*8,1+6*n);break;
    case "home":
     g.DrawLines(p,new[]{new Point(-9,0),new Point(0,-8),new Point(9,0)});
     g.DrawLine(p,-6,0,-6,7);g.DrawLine(p,6,0,6,7);g.DrawLine(p,-6,7,6,7);g.DrawLine(p,0,7,0,2);break;
    case "person":
     g.DrawEllipse(p,-4,-8,8,8);g.DrawArc(p,-8,2,16,12,180,180);break;
    case "tool":
     g.DrawArc(p,-2,-8,10,10,-10,280);g.DrawLine(p,3,-8,2,-3);g.DrawLine(p,2,-3,8,-3);
     g.DrawLine(p,-2,-2,-9,5);g.DrawLine(p,-9,5,-6,8);g.DrawLine(p,-6,8,1,1);break;
    case "sync":
     g.DrawArc(p,-7,-7,14,14,-49,300);g.DrawLine(p,5,-6,5,-1);g.DrawLine(p,5,-1,0,-2);break;
    case "arrow":g.DrawLine(p,-2,-4,2,0);g.DrawLine(p,2,0,-2,4);break;
    case "down":g.DrawLine(p,-4,-2,0,2);g.DrawLine(p,0,2,4,-2);break;
    case "min":g.DrawLine(p,-6,0,6,0);break;
    case "close":g.DrawLine(p,-5,-5,5,5);g.DrawLine(p,-5,5,5,-5);break;
    case "external":g.DrawLine(p,-5,5,5,-5);g.DrawLine(p,5,-5,5,3);g.DrawLine(p,5,-5,-3,-5);break;
    case "play":g.FillPolygon(b,new[]{new Point(-5,-8),new Point(8,0),new Point(-5,8)});break;
    case "tick":g.DrawLine(p,-5,0,-1,4);g.DrawLine(p,-1,4,6,-4);break;
   }
  }g.Restore(st);
 }
 sealed class Key:Button {
  public int Page,Kind,Idx,BW,BH;public string Symbol;public bool Hot,Down;public UpdateLauncher Host;
  public Key(){
   SetStyle(ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.AllPaintingInWmPaint|ControlStyles.Opaque,true);
   UseVisualStyleBackColor=false;FlatStyle=FlatStyle.Flat;FlatAppearance.BorderSize=0;
   BackColor=C(Ink);Cursor=Cursors.Hand;UseMnemonic=false;
  }
  protected override void OnMouseEnter(EventArgs e){base.OnMouseEnter(e);Hot=true;Invalidate();}
  protected override void OnMouseLeave(EventArgs e){base.OnMouseLeave(e);Hot=Down=false;Invalidate();}
  protected override void OnMouseDown(MouseEventArgs e){base.OnMouseDown(e);Down=true;Invalidate();}
  protected override void OnMouseUp(MouseEventArgs e){base.OnMouseUp(e);Down=false;Invalidate();}
  protected override void OnVisibleChanged(EventArgs e){
   if(!Visible)Hot=Down=false;
   base.OnVisibleChanged(e);
  }
  protected override void OnMouseCaptureChanged(EventArgs e){
   base.OnMouseCaptureChanged(e);
   if(!Capture&&Down){Down=false;Invalidate();}
  }
  protected override void OnPaint(PaintEventArgs e){
   var g=e.Graphics;var state=g.Save();
   // Restore the current page at device-pixel coordinates before painting any label.
   g.DrawImage(Host.Backdrop(),ClientRectangle,Bounds,GraphicsUnit.Pixel);
   g.ScaleTransform((float)Width/BW,(float)Height/BH);
   g.TextRenderingHint=TextRenderingHint.AntiAliasGridFit;
   Host.DrawKey(g,this);
   if(Focused&&ShowFocusCues){using(var p=new Pen(C(Kind==8?Ink:Gold))){p.DashStyle=DashStyle.Dot;g.DrawRectangle(p,3,3,BW-7,BH-7);}}
   g.Restore(state);
  }
 }
 readonly Dictionary<string,Bitmap> images=new Dictionary<string,Bitmap>();
 Bitmap backdrop;
 bool backdropDirty=true;
 byte[] coffeeGrid;
 internal bool HasCoffeeQr {get{return coffeeGrid!=null;}}
 readonly List<Key> keys=new List<Key>();
 readonly ToolTip tips=new ToolTip{AutoPopDelay=18000,InitialDelay=400,ReshowDelay=300};
 internal PlayProfile profile;
 internal int page,picture,article;
 float zoom;string coffee;string stateText="업데이트 확인 대기";bool online;
 Key mode,shape,skip,run,update,report,detail;
 TextBox subject,detailText;
 internal static float Fit(float dpi,Rectangle work){
  return Math.Min(Math.Max(1,dpi/96f),Math.Min((work.Width-16f)/W,(work.Height-16f)/H));
 }
 Rectangle ScaleBox(int x,int y,int w,int h){
  return Rectangle.FromLTRB((int)Math.Round(x*zoom),(int)Math.Round(y*zoom),(int)Math.Round((x+w)*zoom),(int)Math.Round((y+h)*zoom));
 }
 Key Add(string name,int pg,int kind,string text,string symbol,int x,int y,int w,int h,Action act,int idx=0) {
  var k=new Key{Host=this,BW=w,BH=h,Page=pg,Kind=kind,Text=text,Name=name,Symbol=symbol,Idx=idx,
    Bounds=ScaleBox(x,y,w,h),AccessibleName=text,TabIndex=keys.Count+10};
  k.Click+=delegate{act();};keys.Add(k);Controls.Add(k);return k;
 }
 static readonly string[] pages={"작전 본부","패치 노트","버그 제보","개발자 커피"};
 static readonly string[] planes={"sun","moon","iron"};
 static readonly string[] captions={"천둥매","밤까마귀","철왕"};
 static readonly string[] newsArt={"crown","shop","team","study","guards","medal"};
 static readonly string[] newsTitle={"F8 도시별 수비 기록","F7 항만과 해상 교역","F6 인사와 관심 인물","전승 전술과 특성 12종","용병단 잔당의 급습","개발자 커피"};
 static readonly string[] newsText={"최근 두 차례의 방어 결과와 탈환 조건을 확인하세요.","선박을 건조하고 월드맵에서 항해를 지켜보세요.","후보 카드에 별을 붙여 관심 인물을 먼저 찾으세요."};
 static readonly string[] versions={UpdatePackage.CurrentVersion,UpdatePackage.CurrentVersion,UpdatePackage.CurrentVersion,UpdatePackage.CurrentVersion,UpdatePackage.CurrentVersion,"0.29.1"};
 static readonly string[][] story={
  new[]{"수도 공략에서 지도를 열고 도시나 본거지를 선택하세요.","수비 기록을 누르면 최근 두 차례의 방어 결과가 보입니다.","함락된 곳은 기록을 눌러 탈환 조건을 확인하세요.","F8 › 다음 목표 › 제국 통치 › 수도 공략 › 수비 기록"},
  new[]{"항만·조선소에서 선박을 건조하고 항로를 미리 보세요.","화물선은 108개, 확장 선창을 달면 132개를 싣습니다.","출항 후 교역소를 닫으면 배가 바닷길을 따라갑니다.","월드맵 F8 › 3 › 1 › 5 내 선박 찾기 › 호선 선택"},
  new[]{"후보 카드의 별을 클릭하거나 표시된 번호 키를 누르세요.","임명과 영입 명단에서 관심 인물을 먼저 볼 수 있습니다.","이름이 같으면 카드 오른쪽의 인물 번호로 구분하세요.","포룸 F6 › 인사 또는 F7 › 전승 › 지휘관 영입"},
  new[]{"전승한 대원에게 액티브와 패시브를 하나씩 장착하세요.","군단장으로 임명하면 전투마다 새 전술을 한 번 쓸 수 있습니다.","전투 중 T로 효과를 보고 다시 T로 확정하세요. X는 취소입니다.","포룸 F7  ›  전승 / 레이드 / 영입  ›  전승 훈련  ›  전승 전술"},
  new[]{"본거지를 잃은 용병단의 잔당이 주변 도시를 노립니다.","약탈 뒤 옛 본거지를 급습하므로 수비대를 미리 보강하세요.","전투군단을 잔당 가까이 보내거나 목표 도시에서 출격하세요.","제국 작전 지도  ›  잔당 추적 · 본거지 급습"},
  new[]{"개발자 커피 탭을 열어 토스 앱으로 QR을 읽어 주세요.","송금 전 받는 분과 금액을 확인해 주세요.","후원 여부와 관계없이 모든 패치를 무료로 이용할 수 있습니다.","작전 본부  ›  개발자 커피"},
 };

 void InitHangar(float scale){
  AutoScaleMode=AutoScaleMode.None;FormBorderStyle=FormBorderStyle.None;MaximizeBox=false;
  StartPosition=FormStartPosition.CenterScreen;Text="강철제국 리워크  "+VersionLabel;
  DoubleBuffered=true;BackColor=C(Ink);
  if(!offline)Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
  using(var g=CreateGraphics())zoom=scale>0?scale:Fit(g.DpiX,Screen.FromControl(this).WorkingArea);
  ClientSize=ScaleBox(0,0,W,H).Size;
  Font=new Font("Malgun Gothic",14*zoom,GraphicsUnit.Pixel);
  foreach(string n in new[]{"sun","moon","iron","tavern","crown","team","guards","shop","medal","study"}){
   using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream(n+".png"))
   using(var src=new Bitmap(stream))images[n]=new Bitmap(src);
  }
  // A built-in QR is the only donation route on that build. Ignore local link overrides.
  using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("coffee.qr")){
   if(stream!=null)using(var reader=new BinaryReader(stream))coffeeGrid=reader.ReadBytes((int)stream.Length);
  }
  coffee=HasCoffeeQr?null:CoffeeLink(dir);profile=PlayProfile.Read(ProfilePath);
  string[] sym={"home","note","bug","cup"};
  for(int i=0;i<4;i++){
   int j=i;Add("page"+i,-1,0,pages[i],sym[i],239+i*142,2,142,55,delegate{ShowPage(j);},i);
  }
  Add("min",-1,1,"최소화","min",878,3,42,50,delegate{WindowState=FormWindowState.Minimized;});
  Add("close",-1,1,"닫기","close",920,3,44,50,Close);
  for(int i=0;i<3;i++){
   int j=i;var k=Add("art"+i,0,2,captions[i],"",833+36*i,254,36,34,delegate{picture=j;RefreshKeys(2);},i);
   tips.SetToolTip(k,captions[i]+" 일러스트");
  }
  Add("history",0,3,"전체 보기","arrow",406,310,94,34,delegate{ShowPage(1);});
  for(int i=0;i<3;i++){
   int j=i; Add("news"+i,0,4,newsTitle[i],"",29,350+66*i,473,65,delegate{article=j;ShowPage(1);},i);
  }
  Add("reset",0,3,"기본값 복원","sync",835,310,106,34,ResetProfile);
  mode=Add("mode",0,5,"화면 방식","down",663,364,271,42,delegate{Choose(mode,true);});
  shape=Add("shape",0,5,"화면 비율","down",663,419,271,42,delegate{Choose(shape,false);});
  skip=Add("quick",0,6,"오프닝 건너뛰기","tick",560,477,230,43,delegate{profile.Quick=!profile.Quick;SyncProfile();});
  skip.AccessibleRole=AccessibleRole.CheckButton;
  Add("hd",0,7,HdLabel(),"",790,477,144,43,InstallHd);
  FormClosing+=delegate(object sender,FormClosingEventArgs e){
   if(installingHd && e.CloseReason==CloseReason.UserClosing){e.Cancel=true;Status("HD 설치 중입니다",false);}
  };
  for(int i=0;i<6;i++){
   int j=i;Add("article"+i,1,9,newsTitle[i],"",33,135+i*59,315,56,delegate{article=j;Invalidate(true);},i);
  }
  Add("releases",1,7,"GitHub 전체 내역","external",33,502,315,40,delegate{OpenProjectPage("/releases");});
  subject=Input("subject","제보 제목",161,false);
  detailText=Input("body","발생 상황과 재현 순서",253,true);
  report=Add("submit",2,7,"GitHub에서 작성","external",717,492,216,45,ReportIssue);
  Add("copy",2,7,"내용 복사","",553,492,149,45,CopyIssue);
  Add("existing",2,7,"기존 제보 보기","external",32,491,302,46,delegate{OpenProjectPage("/issues");});
  detail=Add("coffee",3,7,"후원 페이지 열기","external",483,408,259,51,VisitCoffee);
  Add("project",3,7,coffee==null?"GitHub 프로젝트 보기":"프로젝트 보기","external",HasCoffeeQr?351:coffee==null?483:758,HasCoffeeQr?407:408,coffee==null?259:176,51,delegate{OpenProjectPage("");});
  update=Add("update",-1,3,"업데이트 확인","sync",231,583,132,46,Check);
  Add("character",-1,7,"인물 에디터","person",391,582,132,46,delegate{Editor("SteelCharacterEditor.exe");});
  Add("equipment",-1,7,"장비 에디터","tool",533,582,132,46,delegate{Editor("SteelEquipmentEditor.exe");});
  run=Add("run",-1,8,"게임 실행","play",688,574,251,62,Launch);
  SyncProfile();ShowPage(0);
 }
 TextBox Input(string name,string hint,int y,bool multi){
  var box=new TextBox{AccessibleName=hint,Name=name,Multiline=multi,MaxLength=multi?520:65,
   BorderStyle=BorderStyle.None,BackColor=C(0x08141F),ForeColor=C(Paper),TabIndex=multi?39:38,
   Bounds=ScaleBox(392,y,525,multi?150:27),ScrollBars=ScrollBars.None};
  if(multi)box.TextChanged+=delegate{Invalidate(ScaleBox(774,199,166,38));};
  box.GotFocus+=delegate{Invalidate();};box.LostFocus+=delegate{Invalidate();};Controls.Add(box);return box;
 }
 string ReportBody(){
  return "게임 버전  "+VersionLabel+"\r\n화면 설정  "+PlayProfile.Modes[profile.Mode]+" / "+PlayProfile.Shapes[profile.Shape]+
   "\r\n빠른 시작  "+(profile.Quick?"켬":"끔")+"\r\n\r\n"+(detailText.Text.Trim().Length==0?
     "발생한 도시 또는 화면\r\n\r\n재현 순서\r\n1. \r\n\r\n기대한 결과\r\n\r\n실제 결과 및 오류 문구\r\n":detailText.Text.Trim());
 }
 void CopyIssue(){
  try{Clipboard.SetText("[버그] "+subject.Text.Trim()+"\r\n"+ReportBody());tips.Show("제보 내용을 복사했습니다.",this,Width/2,Height/2,1800);}
  catch(Exception ex){MessageBox.Show(this,ex.Message,"복사 실패");}
 }
 void ReportIssue(){
  string link="/issues/new?title="+Uri.EscapeDataString("[버그] "+subject.Text.Trim())+"&body="+Uri.EscapeDataString(ReportBody());
  if(link.Length>1830){
   if(MessageBox.Show(this,"글이 길어 주소에 다 담을 수 없습니다. 제보 내용을 복사하고 GitHub를 열까요?\r\n열린 페이지 본문에 붙여넣으세요.","버그 제보",MessageBoxButtons.OKCancel)!=DialogResult.OK)return;
   CopyIssue();link="/issues/new";
  }
  OpenProjectPage(link);
 }
 internal void ShowPage(int p){
  page=p;foreach(Key k in keys)k.Visible=(k.Page<0||k.Page==p)&&(k!=detail||coffee!=null);
  subject.Visible=detailText.Visible=p==2;
  if(p==2 && subject.IsHandleCreated)SetCue(subject.Handle,0x1501,IntPtr.Zero,"예) 포룸에서 군단 편성 창이 닫혀요");
  AcceptButton=p==0?run:null;
  Invalidate(true);
 }
 void Status(string msg,bool ok,string error=null){
  stateText=msg;online=ok;tips.SetToolTip(update,error??"GitHub 정식 릴리스를 확인합니다.");
  tips.SetToolTip(this,error??"");Invalidate();
 }
 void RefreshKeys(int group){foreach(Key k in keys)if(k.Kind==group)k.Invalidate();Invalidate();}
 void SyncProfile(){
  Controls["hd"].Text=Controls["hd"].AccessibleName=HdLabel();
  Controls["hd"].Invalidate();
  mode.Text=PlayProfile.Modes[profile.Mode];shape.Text=PlayProfile.Shapes[profile.Shape];
  mode.AccessibleName="화면 방식 "+mode.Text;shape.AccessibleName="화면 비율 "+shape.Text;
  skip.AccessibleName=skip.Text+(profile.Quick?" 켬":" 끔");
  mode.Invalidate();shape.Invalidate();skip.Invalidate();Invalidate();
 }
 void Choose(Key owner,bool modes){
  var menu=MakePicker(owner,modes);
  menu.Closed+=delegate{if(!IsDisposed&&IsHandleCreated)BeginInvoke((Action)delegate{menu.Dispose();});};
  menu.Show(owner,new Point(0,owner.Height));
 }
 internal ContextMenuStrip MakePicker(Button owner,bool modes){
  var menu=new ContextMenuStrip{Font=Font,ShowImageMargin=false,ShowCheckMargin=true,AutoSize=true,BackColor=C(0x122734),ForeColor=C(Paper),Renderer=new PickerRenderer()};
  var options=modes?PlayProfile.Modes:PlayProfile.Shapes;
  for(int i=0;i<options.Length;i++){
   int j=i;var item=new ToolStripMenuItem(options[i]){AutoSize=false,Size=new Size(owner.Width-32,(int)(34*zoom)),Checked=i==(modes?profile.Mode:profile.Shape)};
   item.Click+=delegate{if(modes)profile.Mode=j;else profile.Shape=j;SyncProfile();};
   menu.Items.Add(item);
  }
  return menu;
 }
 sealed class PickerRenderer:ToolStripSystemRenderer {
  protected override void OnRenderMenuItemBackground(ToolStripItemRenderEventArgs e){
   using(var b=new SolidBrush(C(e.Item.Selected?0x325065:0x122734)))e.Graphics.FillRectangle(b,new Rectangle(Point.Empty,e.Item.Size));
  }
  protected override void OnRenderItemText(ToolStripItemTextRenderEventArgs e){e.TextColor=C(Paper);base.OnRenderItemText(e);}
  protected override void OnRenderItemCheck(ToolStripItemImageRenderEventArgs e){Glyph(e.Graphics,"tick",e.ImageRectangle.X+e.ImageRectangle.Width/2,e.Item.Height/2,Gold);}
 }
 protected override bool ProcessCmdKey(ref Message m,Keys k){
  if(k==Keys.Escape&&page!=0){ShowPage(0);keys[0].Focus();return true;}
  if(k==(Keys.Control|Keys.Tab)){ShowPage((page+1)%4);keys[page].Focus();return true;}
  if((k==Keys.Down||k==(Keys.Alt|Keys.Down))&&(ActiveControl==mode||ActiveControl==shape)){
   ((Key)ActiveControl).PerformClick();return true;
  }
  return base.ProcessCmdKey(ref m,k);
 }
 [DllImport("user32.dll", EntryPoint="SendMessageW",CharSet=CharSet.Unicode)] static extern IntPtr SetCue(IntPtr hwnd,int msg,IntPtr wp,string lp);
 [DllImport("user32.dll")] static extern bool ReleaseCapture();
 [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr hwnd,int msg,IntPtr wp,IntPtr lp);
 protected override void OnMouseDown(MouseEventArgs e){
  if(e.Button==MouseButtons.Left&&(e.Y<58*zoom||(page==0&&e.Y<290*zoom))){
   ReleaseCapture();SendMessage(Handle,0xA1,(IntPtr)2,IntPtr.Zero);
  }else base.OnMouseDown(e);
 }
 protected override CreateParams CreateParams{get{var cp=base.CreateParams;cp.Style|=0x20000;return cp;}}
 protected override void Dispose(bool disposing){
  if(disposing){if(backdrop!=null){backdrop.Dispose();backdrop=null;}foreach(var b in images.Values)b.Dispose();images.Clear();tips.Dispose();}
  base.Dispose(disposing);
 }

 void DrawKey(Graphics g,Key k){
  int w=k.BW,h=k.BH,m=h/2,fg=k.Enabled?(k.Hot?Gold:Paper):Muted;
  bool lit=k.Hot||k.Down;
  if(k.Kind==0){
   bool active=k.Idx==page;
   if(active||lit)Gloss(g,0x10202C,active?0x263337:0x172D3D,0,0,w,h);
   fg=active||lit?Gold:Muted;
   if(active){Fill(g,Gold,9,h-3,w-18,2);Gem(g,w/2,h-3,4,Gold);}
   int x=k.Idx==3?17:23;
   Glyph(g,k.Symbol,x,m-1,fg,.91f);
   Print(g,k.Text,x+18,m-1,w-x-18,15,fg,true);
  }else if(k.Kind==1){
   if(lit)Fill(g,k.Symbol=="close"?0x913D36:0x293F4E,0,0,w,h);
   Glyph(g,k.Symbol,w/2,m,lit?Paper:Muted);
  }else if(k.Kind==2){
   Fill(g,picture==k.Idx?Gold:lit?Paper:0x8299A7,3,m-2,w-6,4);
  }else if(k.Kind==3){
   fg=lit?Gold:!k.Enabled?0x7F959E:0xC0D1D9;
   if(k.Symbol=="sync"){Glyph(g,k.Symbol,14,m,fg,.81f);Print(g,k.Text,30,m,w-30,k==update?14:13,fg,true);}
   else{Print(g,k.Text,0,m,w-24,13,fg,true,2);Glyph(g,k.Symbol,w-9,m,fg);}
  }else if(k.Kind==4){
   int i=k.Idx;
   if(lit)Fill(g,0x192F3C,0,1,w,h-1);
   if(i!=0)Rule(g,0x253D48,0,0,w,0);
   g.InterpolationMode=InterpolationMode.HighQualityBicubic;Picture(g,newsArt[i],3,10,81,46);
   Border(g,lit?Gold:0x6F7061,2,9,83,48);
   Fill(g,0x071B23,103,9,34,23);Border(g,lit?Gold:0x8A734D,103,9,34,23);
   Print(g,k.Text.Substring(0,2),103,20,34,14,Gold,true,1,"Segoe UI");
   Print(g,k.Text.Substring(3),147,20,w-180,16,fg,true);
   Print(g,newsText[i],103,44,w-130,13,Muted);
   Glyph(g,"arrow",w-13,m,lit?Gold:0x829DAF);
  }else if(k.Kind==5){
   Fill(g,lit?0x152B3C:0x08151F,0,0,w,h);
   Border(g,lit?Gold:0x405A68,0,0,w,h);
   Print(g,k.Text,15,m,w-44,15,fg,true);
   Glyph(g,"down",w-21,m,Gold);
  }else if(k.Kind==6){
   Fill(g,profile.Quick?Gold:0x09131C,0,m-9,19,19);Border(g,profile.Quick||lit?Gold:Muted,0,m-9,19,19);
   if(profile.Quick)Glyph(g,"tick",9,m,Ink);
   Print(g,k.Text,31,m,w-31,15,fg,true);
  }else if(k.Kind==7){
   Gloss(g,lit?0x2F4E5C:0x213947,k.Down?0x2E4855:0x10212E,0,0,w,h);Border(g,lit?Gold:0x526875,0,0,w,h);
   Rule(g,0x34505E,1,1,w-2,1);
   if(k.Symbol=="external"){
    Print(g,k.Text,1,m,w-20,15,fg,true,1);Glyph(g,k.Symbol,w-22,m,Gold);
   }else{
    if(k.Symbol!="")Glyph(g,k.Symbol,21,m,Gold,.87f);
    Print(g,k.Text,k.Symbol!=""?25:0,m,w-(k.Symbol!=""?25:0),14,fg,true,1);
   }
  }else if(k.Kind==8){
   Fill(g,0x553318,0,0,w,h);
   Gloss(g,k.Down?0xAC7630:lit?0xFFF0AE:0xFFE5A4,lit?0xEAB859:0xD59A3F,2,2,w-4,h-4);
   Border(g,0xFCD38A,0,0,w,h);Border(g,0xAC7630,5,5,w-10,h-10);
   Rule(g,0xFFF0A6,3,2,w-4,2);
   Gem(g,15,m,3,0x9D6C2A);Gem(g,w-15,m,3,0x9D6C2A);
   Glyph(g,"play",66,m,0x231C17,1.17f);
   Print(g,k.Text,36,m-1,w-36,22,0x211B16,true,1);
  }else if(k.Kind==9){
   bool current=article==k.Idx;
   Fill(g,current?0x26383B:lit?0x203747:0x0E202D,0,0,w,h);
   if(current)Fill(g,Gold,0,0,3,h);
   Print(g,"v"+versions[k.Idx],14,m,72,13,current?Gold:Muted,true,0,"Segoe UI");
   Print(g,k.Text,88,m,w-108,15,current?Gold:fg,true);
   Glyph(g,"arrow",w-15,m,Muted);
  }
 }
 void Picture(Graphics g,string name,int x,int y,int w,int h,float vertical=.5f){
  var im=images[name];float ratio=Math.Max((float)w/im.Width,(float)h/im.Height);
  float sw=w/ratio,sh=h/ratio;
  g.DrawImage(im,new Rectangle(x,y,w,h),(int)((im.Width-sw)/2),(int)((im.Height-sh)*vertical),(int)sw,(int)sh,GraphicsUnit.Pixel);
 }
 static void Fade(Graphics g,Rectangle r,int col,int from,int to,bool vertical=false){
  using(var brush=new LinearGradientBrush(r,Color.FromArgb(from,C(col)),Color.FromArgb(to,C(col)),vertical?90f:0f)){brush.WrapMode=WrapMode.TileFlipXY;g.FillRectangle(brush,r);}
 }
 static void Compass(Graphics g,int x,int y,int radius){
  var st=g.Save();g.TranslateTransform(x,y);g.SmoothingMode=SmoothingMode.AntiAlias;
  using(var p=new Pen(Color.FromArgb(32,C(0x87BCCA)))){
   foreach(int r in new[]{radius,radius-7,radius-26,radius/2})g.DrawEllipse(p,-r,-r,2*r,2*r);
   for(int j=0;j<120;j++){g.DrawLine(p,0,-radius,0,-radius+(j%5==0?15:5));if(j%15==0)g.DrawLine(p,0,0,0,radius);g.RotateTransform(3);}
  }g.Restore(st);
 }
 void Banner(Graphics g){
  var save=g.Save();g.SetClip(new Rectangle(1,58,W-2,240));
  Fill(g,0x071724,0,58,W,241);
  Picture(g,planes[picture],321,57,647,242,picture==2?.42f:.38f);
  Fade(g,new Rectangle(320,57,131,242),0x071724,255,174);
  Fade(g,new Rectangle(451,57,128,242),0x071724,174,0);
  Fade(g,new Rectangle(1,199,967,100),0x07121D,0,219,true);
  Fade(g,new Rectangle(1,57,967,38),0x07121D,90,0,true);
  for(int x=0;x<369;x+=29)Rule(g,0x102431,x,57,x,298);
  for(int y=62;y<298;y+=29)Rule(g,0x102431,1,y,369,y);
  Compass(g,221,181,184);
  Glyph(g,"wings",221,105,Gold,1.42f);
  Rule(g,0x887146,69,104,173,104);Rule(g,0x887146,269,104,373,104);
  Gem(g,67,104,3,Gold);Gem(g,375,104,3,Gold);
  // Lettering is a path so the brass edge stays sharp across DPI settings.
  g.SmoothingMode=SmoothingMode.AntiAlias;
  using(var path=new GraphicsPath())
  using(var face=new Font("Batang",68,FontStyle.Bold,GraphicsUnit.Pixel)){
   path.AddString("강철제국",face.FontFamily,(int)FontStyle.Bold,68,new Point(0,0),StringFormat.GenericTypographic);
   var box=path.GetBounds();
   using(var t=new Matrix(294/box.Width,0,0,65/box.Height,74-box.X*294/box.Width,131-box.Y*65/box.Height))path.Transform(t);
   using(var p=new Pen(C(0x040D16),7)){p.LineJoin=LineJoin.Round;g.DrawPath(p,path);}
   using(var p=new Pen(C(0x90632B),2))g.DrawPath(p,path);
   using(var fill=new LinearGradientBrush(new Rectangle(74,128,294,72),C(0xFFFADE),C(0xE5B45D),90f))g.FillPath(fill,path);
  }
  Print(g,"R  E  W  O  R  K",50,228,342,20,Gold,true,1,"Georgia");
  foreach(int i in new[]{90,352}){Rule(g,0x887146,i-25,228,i+25,228);Gem(g,i,228,4,Gold);}
  g.Restore(save);
  Rule(g,0x988052,1,298,W-1,298);Rule(g,0x030A10,1,299,W-1,299);
 }
 void Band(Graphics g,int left,int top,int width,string title,string sym){
  Glyph(g,sym,left+11,top,Gold,.91f);Print(g,title,left+32,top,width-32,17,Gold,true);
  Rule(g,Line,left,top+22,left+width,top+22);
 }
 void Home(Graphics g){
  Banner(g);
  Band(g,31,327,469,"게임 단축키와 새 기능","note");Band(g,558,327,377,"화면 설정","gear");
  Rule(g,Line,530,318,530,542);
  Print(g,"화면 방식",560,385,96,15,Muted,true);
  Print(g,"해상도",560,440,96,15,Muted,true);
  Print(g,profile.Mode!=0?"모니터 해상도에 맞춰 선택한 비율로 표시합니다.":profile.Shape==PlayProfile.FullHD?"Full HD 출력 시 양옆에 여백을 두고 원본 비율을 유지합니다.":"창 크기는 모니터 작업 영역에 맞춰 조정됩니다.",560,531,389,13,Muted);
 }

 void Journal(Graphics g){
  Print(g,"패치 노트",32,98,289,24,Gold,true);
  Rule(g,Line,366,90,366,542);
  Picture(g,newsArt[article],390,86,545,207,.32f);
  Fade(g,new Rectangle(390,187,545,106),0x06111C,5,239,true);
  Border(g,0x67634D,390,86,545,207);
  Print(g,"v"+versions[article],409,231,180,15,Gold,true,0,"Segoe UI");
  Print(g,newsTitle[article],407,265,489,23,Paper,true);
  var row=story[article];
  for(int i=0;i<3;i++){Gem(g,396,334+i*43,3,Gold);Print(g,row[i],411,334+i*43,527,15,Paper);}
  Fill(g,0x172D38,390,467,545,63);
  Fill(g,Gold,390,467,3,63);
  Print(g,row[3],410,498,507,15,Gold,true);
 }
 void Bugs(Graphics g){
  Print(g,"버그 제보",32,98,290,24,Gold,true);
  Picture(g,"shop",32,134,302,160);Border(g,0x716348,32,134,302,160);
  Print(g,"어떤 상황이었나요?",32,328,301,18,Paper,true);
  string[] lines={"도시 이름과 직전에 한 행동을 적어 주세요.","게임 버전과 화면 설정은 자동으로 붙습니다.","","GitHub에서 확인 후 직접 등록하세요.","이름과 개인정보는 지워 주세요."};
  for(int i=0;i<lines.Length;i++)Print(g,lines[i],32,365+23*i,307,14,Muted);
  Rule(g,Line,358,92,358,538);
  Print(g,"제목",379,125,520,15,Paper,true);
  Print(g,"발생 상황과 재현 순서",379,218,520,15,Paper,true);
  Print(g,detailText.TextLength+" / 520",786,218,147,13,Muted,false,2);
  Fill(g,0x08141F,379,147,554,48);Border(g,subject.Focused?Gold:Line,379,147,554,48);
  Fill(g,0x08141F,379,238,554,182);Border(g,detailText.Focused?Gold:Line,379,238,554,182);
  Print(g,"현재 설정   "+VersionLabel+"   /   "+PlayProfile.Modes[profile.Mode]+"   /   "+PlayProfile.Shapes[profile.Shape],379,451,556,13,Muted);
 }
 void TossCoffee(Graphics g){
  Picture(g,"tavern",1,58,358,504);
  Fade(g,new Rectangle(1,345,358,217),0x07141D,0,219,true);
  Fade(g,new Rectangle(215,58,145,504),0x0C1B27,0,255);
  Glyph(g,"cup",371,161,Gold,1.9f);
  Rule(g,0x786849,411,164,605,164);Gem(g,609,164,4,Gold);
  Print(g,"개발자에게 커피 한 잔",349,222,305,27,Paper,true);
  Print(g,"함께 플레이해 주셔서 감사합니다.",351,279,306,16,Gold,true);
  Print(g,"후원은 자유입니다. 모든 패치는",351,329,301,16,Paper);
  Print(g,"후원 여부와 관계없이 무료입니다.",351,356,301,16,Paper);

  int cx=792,cy=275;
  Fill(g,0x182C38,cx-132,cy-132,265,265);
  Border(g,0x937646,cx-132,cy-132,265,265);
  foreach(int dx in new[]{-1,1})foreach(int dy in new[]{-1,1}){
   int x=cx+dx*132,y=cy+dy*132;
   Rule(g,Gold,x,y,x-dx*19,y);Rule(g,Gold,x,y,x,y-dy*19);
  }
  // Draw whole device pixels and keep at least four white modules on all sides.
  var save=g.Save();g.ResetTransform();g.SmoothingMode=SmoothingMode.None;
  int side=(int)Math.Sqrt(coffeeGrid.Length);
  int pitch=Math.Max(1,(int)(246*zoom/(side+8)));
  int edge=Math.Max((int)(246*zoom),pitch*(side+8));
  int left=(int)Math.Round(cx*zoom)-edge/2,top=(int)Math.Round(cy*zoom)-edge/2;
  g.FillRectangle(Brushes.White,left,top,edge,edge);
  int pad=(edge-pitch*side)/2;
  for(int i=0;i<coffeeGrid.Length;i++)if(coffeeGrid[i]==0)
   g.FillRectangle(Brushes.Black,left+pad+i%side*pitch,top+pad+i/side*pitch,pitch,pitch);
  g.Restore(save);
  Print(g,"토스 앱으로 QR을 스캔하세요",cx-145,441,290,16,Gold,true,1);
  Print(g,"송금 전 받는 분과 금액을 확인해 주세요.",cx-150,470,300,14,Muted,false,1);
 }
 void Coffee(Graphics g){
  if(HasCoffeeQr){TossCoffee(g);return;}
  Picture(g,"tavern",1,58,443,504);
  Fade(g,new Rectangle(1,345,443,217),0x07141D,0,219,true);
  Fade(g,new Rectangle(285,58,160,504),0x0C1B27,0,255);
  Glyph(g,"cup",506,154,Gold,2);
  Rule(g,0x786849,548,157,910,157);Gem(g,914,157,4,Gold);
  Print(g,"개발자에게 커피 한 잔",481,220,460,30,Paper,true);
  Print(g,"강철제국을 다시 즐겨 주셔서 감사합니다.",484,276,445,17,Gold,true);
  Print(g,"리워크의 모든 패치는 후원 여부와 관계없이 무료입니다.",484,311,460,15,Paper);
  Print(g,coffee==null?"공식 후원 주소를 준비 중입니다.":"후원처   "+new Uri(coffee).DnsSafeHost,484,367,455,15,Muted);
  Print(g,coffee==null?"GitHub에서 별을 남기거나 플레이 경험을 들려주세요.":"금액과 결제는 외부 후원 페이지에서 직접 결정합니다.",484,488,455,14,Muted);
 }
 protected override void OnInvalidated(InvalidateEventArgs e){
  backdropDirty=true;
  base.OnInvalidated(e);
 }
 // One clean, button-free frame shared by the form and all its owner-drawn buttons.
 Bitmap Backdrop(){
  var size=ScaleBox(0,0,W,H).Size;
  if(backdrop==null||backdrop.Size!=size){
   if(backdrop!=null)backdrop.Dispose();
   backdrop=new Bitmap(size.Width,size.Height);
   backdropDirty=true;
  }
  if(backdropDirty){
   using(var g=Graphics.FromImage(backdrop))PaintPage(g);
   backdropDirty=false;
  }
  return backdrop;
 }
 protected override void OnPaint(PaintEventArgs e){
  e.Graphics.DrawImageUnscaled(Backdrop(),0,0);
  base.OnPaint(e);
 }
 void PaintPage(Graphics g){
  g.ScaleTransform(zoom,zoom);g.TextRenderingHint=TextRenderingHint.AntiAliasGridFit;
  Fill(g,0x0C1B27,0,0,W,H);
  Gloss(g,0x162C39,0x091621,0,0,W,58);
  Glyph(g,"wings",43,28,Gold,1.08f);
  Print(g,"STEEL EMPIRE",81,29,160,16,Paper,true,0,"Georgia");
  Rule(g,Line,223,16,223,41);Rule(g,0x746449,1,57,W-2,57);
  if(page==0)Home(g);else if(page==1)Journal(g);else if(page==2)Bugs(g);else Coffee(g);
  Gloss(g,0x12232E,0x07121C,1,563,W-2,83);
  Rule(g,0x3D5661,1,562,W-2,562);
  Gem(g,37,594,5,online?0x6CDAB6:Gold);
  Print(g,VersionLabel,53,593,176,16,Paper,true,0,"Segoe UI");
  Print(g,stateText,32,618,200,13,Muted);
  Rule(g,Line,218,588,218,622);
  Border(g,0x546068,0,0,W,H);Border(g,0x07111A,1,1,W-2,H-2);
 }
}
