// Builds a small brass gear for Explorer, the taskbar and Alt+Tab.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;

static class LauncherIcon {
 static byte[] Emblem(int size) {
  using(var image=new Bitmap(size,size))
  using(var g=Graphics.FromImage(image))
  using(var face=new SolidBrush(Color.FromArgb(10,28,41)))
  using(var gold=new LinearGradientBrush(new Rectangle(-30,-30,60,60),Color.FromArgb(255,241,179),Color.FromArgb(202,130,35),90f))
  using(var edge=new Pen(gold,2))
  using(var memory=new MemoryStream()){
   g.SmoothingMode=SmoothingMode.AntiAlias;
   g.ScaleTransform(size/64f,size/64f);g.TranslateTransform(32,32);
   g.FillEllipse(face,-31,-31,62,62);g.DrawEllipse(edge,-30,-30,60,60);
   var mark=new GraphicsPath();
   for(int i=0;i<8;i++){
    var m=new Matrix();m.Rotate(45*i);
    var teeth=new[]{new PointF(-4,-24),new PointF(4,-24),new PointF(4,-16),new PointF(-4,-16)};
    m.TransformPoints(teeth);mark.AddPolygon(teeth);m.Dispose();
   }
   g.FillPath(gold,mark);mark.Dispose();
   g.FillEllipse(gold,-19,-19,38,38);g.FillEllipse(face,-13,-13,26,26);
   g.FillPolygon(gold,new[]{new Point(0,-11),new Point(8,0),new Point(0,11),new Point(-8,0)});
   image.Save(memory,ImageFormat.Png);return memory.ToArray();
  }
 }
 public static void Main(string[] args){
  int[] sizes={16,24,32,48,64,128,256};
  using(var w=new BinaryWriter(File.Create(args[0]))){
   w.Write((short)0);w.Write((short)1);w.Write((short)sizes.Length);
   int start=6+16*sizes.Length;byte[][] frames=new byte[sizes.Length][];
   for(int i=0;i<sizes.Length;i++){
    frames[i]=Emblem(sizes[i]);w.Write((byte)sizes[i]);w.Write((byte)sizes[i]);w.Write((short)0);
    w.Write((short)1);w.Write((short)32);w.Write(frames[i].Length);w.Write(start);start+=frames[i].Length;
   }
   foreach(byte[] frame in frames)w.Write(frame);
  }
 }
}
