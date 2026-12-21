/* Native, clipped sprites are also the keys for the Full HD renderer. */
#include "ship_rows.h"
static void ship_sprite(CmdPanel *p,int x,int y,int slot){
    const unsigned char *run=hulls_row+hulls_meta[slot].offset;
    for(int j=0;j<hulls_meta[slot].h;j++){
        int start=*run++,n=*run++;
        int yy=p->y+y+j,left=p->x+x+start;
        if(yy>=p->t&&yy<p->b){
            for(int k=0;k<n;k++){
                int xx=left+k;
                if(run[k]&&xx>=p->l&&xx<p->r)p->bits[yy*p->pitch+xx]=run[k];
            }
        }
        run+=n;
    }
}
static void hull_art(CmdPanel *p,int x,int y,int type,int scale){
    if(type>0&&type<=4&&scale>0&&scale<=3)ship_sprite(p,x,y,4*(scale-1)+type-1);
}
/* Trail the stern along the actual bearing. With no wind a moored hull
   still rides the swell, but leaves no wake or smoke trail. */
static void ship_wake(CmdPanel *p,int cx,int cy,int dx,int dy,int phase,int small){
    int stern=small?10:21;
    int x=cx-dx*stern,y=cy+(small?5:10);
    for(int k=0;k<9;k++){
        int t=(k*5+phase*2)%42;
        int along=small?t/4:t/2;
        int across=(small?1:2)+along/3;
        int ink=t<9?208:t<20?80:t<30?84:89;
        for(int side=-1;side<=1;side+=2){
            int a=x-dx*along+dy*side*across,b=y-dy*along+dx*side*across;
            cmd_box(p,a,b,small?2:4-t/15,1,ink);
        }
    }
}
static void sailing_art(CmdPanel *p,int cx,int cy,int type,int dx,int dy,int phase,int moving){
    if(type<1||type>3)return;
    int face=dx<0?-1:1;
    int y=cy+(phase==2||phase==3?1:phase==6||phase==7?-1:0);
    if(moving){
        ship_wake(p,cx,y,dx,dy,phase,0);
        for(int i=0;i<3;i++){
            int t=(phase+3*i)&7;
            int fx=cx-face*((type==1?23:type==2?14:9)+t);
            cmd_box(p,fx,y-9-t,3-(t>5),2,t<3?150:153);
        }
    }
    cmd_box(p,cx-19,y+11,38,1,92);
    ship_sprite(p,cx-28,y-16,12+type-1+(face<0?3:0));
    cmd_box(p,cx-14+(phase&3),y+12,9,1,84);
    cmd_box(p,cx+7-(phase&3),y+12,6,1,88);
    if(moving)cmd_box(p,cx+face*21-2,y+10,4,1,80);
}
static void ship_marker(CmdPanel *p,int cx,int cy,int type,int dx,int dy,int phase,int moving){
    if(type<1||type>3)return;
    if(moving)ship_wake(p,cx,cy,dx,dy,phase,1);
    ship_sprite(p,cx-14,cy-8,18+type-1+(dx<0?3:0));
}
