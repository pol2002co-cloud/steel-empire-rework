using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Drawing;
using System.Linq;
using System.Text;
class ReworkRecovery : Form {
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static uint Read(byte[] b,int i){return BitConverter.ToUInt32(b,i);}
    static uint Crc(byte[] b,int start,int count){
        uint x=0xffffffffu;
        for(int i=start;i<start+count;i++){
            x ^= b[i];for(int j=0;j<8;j++)x=(x>>1)^((x&1)!=0?0xedb88320u:0u);
        }
        return ~x;
    }
    static byte[] Verify(string path){
        long n=new FileInfo(path).Length;
        if(n<1024+1336+32||n>64*1024*1024)throw new InvalidDataException("파일 크기 오류");
        byte[] b=File.ReadAllBytes(path);int f=b.Length-32;int len=(int)Read(b,f+12);
        if(Read(b,f)!=0x58504553u||Read(b,f+4)!=0x31564153u||Read(b,f+8)!=1||(len!=1336&&len!=2416&&len!=3456)||f<len+1024||Read(b,f+16)!=f-len||
           Read(b,f+20)!=Crc(b,0,16)||Read(b,f+24)!=Crc(b,f-len,len)||Read(b,f+28)!=Crc(b,f,28))
           throw new InvalidDataException("저장 헤더 또는 확장 기록 검사 실패");
        return b;
    }
    static string Source(int id){return Path.Combine(Root,"ReworkAuto"+id+".Sav");}
    static string Slot(int id){return Path.Combine(Root,"Steel"+id+".Sav");}
    static string CopySave(int src,int dst){
        if(src<1||src>5||dst<0||dst>2)throw new InvalidDataException();
        foreach(string name in new[]{"SteelEmpire","SteelRework","SteelReworkQHD","SteelCharacterEditor"})
          if(Process.GetProcessesByName(name).Length!=0)throw new Exception("게임과 런처, 에디터를 모두 종료해 주세요.");
        var data=Verify(Source(src));string dir=Path.Combine(Root,"ReworkBackups");
        Directory.CreateDirectory(dir);
        string path=Slot(dst),suffix=DateTime.Now.ToString("yyyyMMdd-HHmmss-fff");
        string bak=Path.Combine(dir,"BeforeRestore-"+suffix+"-Steel"+dst+".Sav");
        string tmp=Path.Combine(Root,"Restore-"+Guid.NewGuid().ToString("N")+".tmp");
        try{
            File.WriteAllBytes(tmp,data);
            if(!Verify(tmp).SequenceEqual(data))throw new IOException();
            if(File.Exists(path))File.Replace(tmp,path,bak);
            else File.Move(tmp,path);
            return "복원 완료. 게임에서 "+(dst+1)+"번 슬롯을 불러오세요."+(File.Exists(bak)?"\n이전 저장 백업\n"+bak:"");
        } finally {if(File.Exists(tmp))File.Delete(tmp);}
    }
    ReworkRecovery(){
        Text="강철제국 리워크  |  자동 저장 복원"; ClientSize=new Size(536,365);
        StartPosition=FormStartPosition.CenterScreen;FormBorderStyle=FormBorderStyle.FixedDialog;
        MaximizeBox=false;Font=new Font("맑은 고딕",10);
        BackColor=Color.FromArgb(27,33,39);ForeColor=Color.Wheat;
        var list=new ListBox{Left=22,Top=60,Width=492,Height=150,ItemHeight=25,IntegralHeight=false,BackColor=Color.FromArgb(39,49,55),ForeColor=Color.White};
        var slot=new ComboBox{Left=22,Top=247,Width=300,DropDownStyle=ComboBoxStyle.DropDownList};
        var go=new Button{Left=340,Top=245,Height=35,Width=174,Text="선택한 저장 복원",Enabled=false};
        Controls.AddRange(new Control[]{new Label{Text="복원할 자동 저장을 선택하세요. 최근 기록부터 표시합니다.",Left=22,Top=23,Width=495,Height=30},
          list,new Label{Text="복원 대상",Left=22,Top=215,Width=200,Height=26},slot,go,
          new Label{Text="기존 슬롯은 ReworkBackups에 보관합니다.\n자동 저장은 포룸 → 지휘 본부 → 설정에서 켤 수 있습니다.",Left=22,Top=296,Height=60,Width=495}});
        for(int j=0;j<3;j++)slot.Items.Add((j+1)+"번 슬롯  "+(File.Exists(Slot(j))?File.GetLastWriteTime(Slot(j)).ToString("yyyy-MM-dd HH:mm"):"비어 있음"));
        var ids=Enumerable.Range(1,5).Where(i=>File.Exists(Source(i))).OrderByDescending(i=>File.GetLastWriteTime(Source(i))).ToArray();
        foreach(int i in ids){
          string label=File.GetLastWriteTime(Source(i)).ToString("yyyy-MM-dd HH:mm:ss")+"      자동 저장 "+i;
          try{Verify(Source(i));label+="   /   확인 완료";}catch{label+="   /   검사 실패";}
          list.Items.Add(label);
        }
        if(ids.Length==0)list.Items.Add("아직 자동 저장이 없습니다.");
        EventHandler update=delegate{go.Enabled=ids.Length>0&&slot.SelectedIndex>=0&&list.SelectedIndex>=0;};
        list.SelectedIndexChanged+=update;slot.SelectedIndexChanged+=update;
        go.Click+=delegate{
          int src=ids[list.SelectedIndex],dst=slot.SelectedIndex;
          if(MessageBox.Show(this,"자동 저장 "+src+"을 "+(dst+1)+"번 슬롯으로 복원할까요?",Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
          try{MessageBox.Show(this,CopySave(src,dst));Close();}catch(Exception e){MessageBox.Show(this,e.Message);}
        };
    }
    [STAThread] static int Main(string[] args){
        if(args.Length==2&&args[0]=="--check"){try{Verify(args[1]);return 0;}catch{return 2;}}
        Application.EnableVisualStyles();Application.Run(new ReworkRecovery());return 0;
    }
}