using System;
using System.IO;
public class HD321 {
 public static void Build(string game,string pack,string tmp){
 byte[] pal=new byte[768];
 using(var d=File.OpenRead(Path.Combine(game,"Data.pak"))){
 d.Position=972256;
 int j=0;
 while(j<768){
 int flags=d.ReadByte();
 for(int k=0;k<8 && j<768;k++){
 int a=d.ReadByte();if(a<0)throw new EndOfStreamException();
 if((flags&(1<<k))==0){pal[j++]=(byte)a;continue;}
 int pair=a+(d.ReadByte()<<8);
 int dist=pair&4095;
 for(int n=(pair>>12)+2;n>0 && j<768;n--){pal[j]=pal[j-dist];j++;}
 }
 }
 }
 byte[] p=File.ReadAllBytes(Path.Combine(game,"patch104.pak")),q=File.ReadAllBytes(Path.Combine(game,"QuestScenes.sqa"));
 using(var r=new BinaryReader(File.OpenRead(pack)))
 using(var f=new BinaryWriter(File.Open(tmp,FileMode.CreateNew))){
 f.Write(r.ReadBytes(16));f.Write(pal);
 for(int i=0;i<616;i++){
 byte[] head=r.ReadBytes(24);f.Write(head);
 int size=BitConverter.ToInt32(head,0)*BitConverter.ToInt32(head,4);
 int ops=r.ReadInt32();
 byte[] frame=new byte[size];
 if(ops==-1)frame=r.ReadBytes(size);
 else if(ops==-2)Buffer.BlockCopy(q,r.ReadInt32(),frame,0,size);
 else for(int j=0;j<ops;j++){
 int a=r.ReadInt32(),b=r.ReadInt32(),n=r.ReadInt32();
 if(i!=0)Buffer.BlockCopy(p,a,frame,b,n);
 else for(int k=0;k<n;k++)if(p[a+k]!=0)frame[b+k]=p[a+k];
 }
 f.Write(frame);
 if(head[12]!=0)f.Write(r.ReadBytes(size*36));
 }
 byte[] mask=new byte[640*480*32];
 for(int j=r.ReadInt32();j>0;j--){
 int a=r.ReadInt32(),b=r.ReadInt32(),n=r.ReadInt32();
 for(int k=0;k<n;k++){int v=p[a+k];mask[(b+k)*32+(v>>3)]|=(byte)(1<<(v&7));}
 }
 f.Write(mask);
 }
 }
}