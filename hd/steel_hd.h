/* Local Steel Empire artwork layer for cnc-ddraw 7.1.0.0.
   Match two independent runs in the original indexed backbuffer. No changes to
   the game's drawing commands, palette, input, timing, or save data. */
#include <stdint.h>
#include "ship_hd.h"
#include "ui_hd.h"
#define SH_BUILTIN (SH_HULL_COUNT+SH_UI_COUNT)
#define SH_W 640
#define SH_H 480
#define SH_N (1024+SH_BUILTIN)
#define SH_HITS 96
typedef struct {
    int w,h,kind;
    const BYTE *ref,*rgba;
} SHImage;
typedef struct { uint32_t key,check,mask; int next,id,x,y; } SHAnchor;
typedef struct { int id,x,y,training; } SHHit;
static struct {
    int attempted,count,nhits,active;
    const BYTE *file,*menu,*training;
    GLuint tex[2];
    GLint enabled,art,mask;
    SHImage images[SH_N];
    SHAnchor keys[2*SH_N+1];
    int first[65536];
    SHHit hits[SH_HITS], last[SH_HITS];
    int nlast;
    BYTE coverage[SH_W*SH_H];
    BYTE palette[768];
    float gain;
    GLint gainLoc;
    GLint paperLoc, paper[SH_HITS][2];
    BYTE owner[SH_W*SH_H];
} sh;

static uint32_t sh32(const BYTE *p) { uint32_t v; memcpy(&v,p,4);return v; }
static unsigned sh_bucket(uint32_t v) {return (v*2654435761u)>>16;}
static const BYTE *sh_entries(const BYTE *p,const BYTE *limit,unsigned count){
    if(count>SH_N-sh.count)return NULL;
    int k=2*sh.count,end=sh.count+count;
    for(int i=sh.count;i<end;i++){
        if(limit-p<24)return 0;
        uint32_t w=sh32(p),h=sh32(p+4),kind=sh32(p+8),rgb=sh32(p+12);
        if(w<8||h<4||w>SH_W||h>SH_H||kind>5||rgb>1)return 0;
        size_t bytes=w*h*(1+36*rgb);
        if(limit-p<24+bytes)return 0;
        SHImage *im=&sh.images[i];
        im->w=w;im->h=h;im->kind=kind;im->ref=p+24;im->rgba=rgb?im->ref+w*h:NULL;
        if(kind==5){
            if(w!=SH_W||h!=443||rgb||sh.training)return 0;
            sh.training=im->ref;
            // Preserve the two keys per entry numbering. A background is
            // a compositing reference, not another surface to draw.
            k+=2;
            p+=24+bytes;
            continue;
        }
        for(int j=0;j<2;j++){
            unsigned off=sh32(p+16+j*4);
            if(off>=w*h || off%w+8>w)return 0;
            SHAnchor *a=&sh.keys[++k];
            a->key=sh32(im->ref+off);a->check=sh32(im->ref+off+4);
            a->mask=0xffffffffu;
            if(kind>=2)for(int byte=0;byte<4;byte++)
                if(!im->ref[off+4+byte])a->mask&=~(0xffu<<(8*byte));
            a->id=i;a->x=off%w;a->y=off/w;
            unsigned b=sh_bucket(a->key);
            a->next=sh.first[b];sh.first[b]=k;
        }
        p+=24+bytes;
    }
    sh.count=end;
    return p;
}
static int sh_read(void){
    WCHAR name[1024];
    DWORD n=GetModuleFileNameW(NULL,name,1000);
    if(!n||n>=1000)return 0;
    WCHAR *end=wcsrchr(name,L'\\');
    if(!end)return 0;
    wcscpy(end+1,L"SteelArt.hdp");
    HANDLE f=CreateFileW(name,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    // The fleet is built into the renderer and does not require the optional pack.
    if(f==INVALID_HANDLE_VALUE)return GetLastError()==ERROR_FILE_NOT_FOUND;
    LARGE_INTEGER len;
    HANDLE map=NULL;
    if(GetFileSizeEx(f,&len)&&len.QuadPart>=784&&len.QuadPart<=384*1024*1024)
        map=CreateFileMappingW(f,NULL,PAGE_READONLY,0,0,NULL);
    CloseHandle(f);
    if(!map)return 0;
    const BYTE *p=MapViewOfFile(map,FILE_MAP_READ,0,0,0);
    CloseHandle(map);
    if(!p)return 0;
    sh.file=p;
    const BYTE *limit=p+(size_t)len.QuadPart;
    if(memcmp(p,"STEELHD3",8)||sh32(p+12)!=len.QuadPart||sh32(p+8)>SH_N-SH_BUILTIN)return 0;
    memcpy(sh.palette,p+16,768);
    p=sh_entries(p+784,limit,sh32(p+8));
    if(!p||limit-p!=SH_W*SH_H*32)return 0;
    sh.menu=p;
    return 1;
}
static void sh_texture(GLuint name,int w,int h,int color){
    glBindTexture(GL_TEXTURE_2D,name);
    GLint filter=color?GL_LINEAR:GL_NEAREST;
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,filter);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,filter);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,0x812F);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,0x812F);
    glTexImage2D(GL_TEXTURE_2D,0,color?GL_RGBA:0x8229,w,h,0,color?GL_RGBA:GL_RED,GL_UNSIGNED_BYTE,NULL);
}
static int sh_init(GLuint prog){
    if(sh.attempted)return sh.tex[0]!=0;
    sh.attempted=1;
    sh.enabled=glGetUniformLocation(prog,"SteelLayer");
    sh.art=glGetUniformLocation(prog,"SteelArt");
    sh.mask=glGetUniformLocation(prog,"SteelMask");
    sh.gainLoc=glGetUniformLocation(prog,"SteelGain");
    sh.paperLoc=glGetUniformLocation(prog,"SteelPaper[0]");
    if(sh.enabled<0||sh.art<0||sh.mask<0||sh.gainLoc<0||!sh_read())return 0;
    const BYTE *end=sh_hulls+sizeof(sh_hulls);
    if(sh_entries(sh_hulls,end,SH_HULL_COUNT)!=end)return 0;
    end=sh_ui+sizeof(sh_ui);
    if(sh_entries(sh_ui,end,SH_UI_COUNT)!=end)return 0;
    glGenTextures(2,sh.tex);
    glActiveTexture(GL_TEXTURE0+2);
    sh_texture(sh.tex[0],SH_W*3,SH_H*3,1);
    glActiveTexture(GL_TEXTURE0+3);
    sh_texture(sh.tex[1],SH_W,SH_H,0);
    glActiveTexture(GL_TEXTURE0);
    return sh.tex[0]!=0;
}
static void sh_remove(void){
    if(sh.tex[0])glDeleteTextures(2,sh.tex);
    if(sh.file)UnmapViewOfFile(sh.file);
    memset(&sh,0,sizeof(sh));
}
static int sh_same(int kind,int pos,BYTE base,BYTE drawn){
    if(base==drawn)return 1;
    return kind==1 && (sh.menu[pos*32+(drawn>>3)]&(1<<(drawn&7)));
}
static void sh_match(int id,int x,int y,const BYTE *src,int pitch){
    SHImage *im=&sh.images[id];
    int w=im->w,h=im->h;
    if(sh.nhits>=SH_HITS)return;
    int l=max(0,-x),r=min(w,SH_W-x),t0=max(0,-y),b=min(h,SH_H-y);
    if((l||t0||r<w||b<h) && (im->kind!=3 || r-l<16 || b-t0<16))return;
    for(int t=0;t<sh.nhits;t++)
        if(sh.hits[t].x==x&&sh.hits[t].y==y)return;
    /* The pointer hides a large share of a 20 pixel glyph. Its two runs are
       distinctive, so ask less of what remains and keep it from blinking. */
    int tiny=im->kind==4&&w<=20;
    int ok=0,total=0,transparent=im->kind>=2;
    for(int j=1;j<=6;j++)for(int i=1;i<=7;i++){
        int u=i*w/8,v=j*h/7;
        if(u<l||u>=r||v<t0||v>=b)continue;
        BYTE a=im->ref[v*w+u];
        if(!a&&transparent)continue;
        total++;ok+=sh_same(im->kind,(y+v)*SH_W+x+u,a,src[(y+v)*pitch+x+u]);
    }
    // Thin swords and fallen combatants can intersect only three sample
    // points. Their unique 8-byte run still needs a dense silhouette match.
    if((total<4||ok*4<total*(tiny?2:3)) && !(im->kind==3 && w==72 && h==60))return;
    ok=total=0;
    for(int v=t0;v<b;v+=2)for(int u=l;u<r;u+=2){
        BYTE a=im->ref[v*w+u];if(!a&&transparent)continue;
        total++;ok+=sh_same(im->kind,(y+v)*SH_W+x+u,a,src[(y+v)*pitch+x+u]);
    }
    int required=84;
    if(im->kind==3)required=68;
    if(tiny)required=60;
    if(im->kind==2&&w>48)required=94;
    if(im->kind==0&&!im->rgba)required=97;
    if(!total||ok*100<total*required)return;
    int index=sh.nhits++,paper=-1;
    sh.hits[index]=(SHHit){id,x,y,0};
    if(im->kind==4 && im->rgba && sh.paperLoc>=0){
        // Sample only transparent runs. On patterned panels the original
        // silhouette is safer than attempting to reconstruct what it hid.
        int hist[256]={0},mode=0,n=0,matched=0;
        int candidate=sh.training && w==48 && h==48 && y+h<=443;
        for(int j=0;j<h;j++)for(int i=0;i<w;i++)if(!im->ref[j*w+i]){
            BYTE c=src[(y+j)*pitch+x+i]; n++;
            if(candidate && c==sh.training[(y+j)*SH_W+x+i])matched++;
            if(++hist[c]>hist[mode])mode=c;
        }
        if(n && candidate && matched*100>=n*90)sh.hits[index].training=1;
        else if(n && hist[mode]*100>=n*(tiny?75:95))paper=mode;
    }
    for(int j=t0;j<b;j++){
        int row=(y+j)*SH_W+x;
        const BYTE *ref=im->ref+j*w;
        for(int i=l;i<r;i++){
            BYTE shown=src[(y+j)*pitch+x+i];
            if(transparent&&!ref[i]){
                if(sh.coverage[row+i])continue;
                if(sh.hits[index].training){
                    if(shown!=sh.training[row+i])continue;
                }else{
                    if(shown!=paper)continue;
                    sh.paper[index][0]=x+i;sh.paper[index][1]=y+j;
                }
            }else if(!sh_same(im->kind,row+i,ref[i],shown))continue;
            /* Keep the native titleplate, version string, labels and hover pixels. */
            if(im->kind==1 && j<104 && i<318 && ref[i]!=63)continue;
            sh.coverage[row+i]=paper>=0?index+1:im->rgba&&(im->kind!=4||sh.hits[index].training||id>=sh.count-SH_BUILTIN)?255:128;
            sh.owner[row+i]=index;
        }
    }
}
// Composite over the indexed backing that the soldier originally obscured.
// Only the training panel uses this path. Other cells keep normal alpha.
static void sh_cell(BYTE *dst,const SHHit *hit,int x,int y,int count){
    const SHImage *im=&sh.images[hit->id];
    const BYTE *pixel=im->rgba+4*((y-hit->y*3)*im->w*3+x-hit->x*3);
    if(!hit->training){memcpy(dst,pixel,count*4);return;}
    const BYTE *ground=sh.training+(y/3)*SH_W;
    for(int j=0;j<count;j++,pixel+=4,dst+=4){
        const BYTE *bg=sh.palette+3*ground[(x+j)/3];
        int a=pixel[3];
        for(int k=0;k<3;k++)dst[k]=(pixel[k]*a+bg[k]*(255-a)+127)/255;
        dst[3]=255;
    }
}
// A later sprite's transparent padding can overlap another sprite. Rebuild
// only these intersections from the visible owners, including cursor moves.
static void sh_intersections(void){
    static BYTE tile[128*128*36];
    for(int i=1;i<sh.nhits;i++){
        SHHit a=sh.hits[i];
        if(!sh.images[a.id].rgba)continue;
        for(int j=0;j<i;j++){
            SHHit b=sh.hits[j];
            if(!sh.images[b.id].rgba)continue;
            int x0=max(0,max(a.x,b.x)),y0=max(0,max(a.y,b.y));
            int x1=min(SH_W,min(a.x+sh.images[a.id].w,b.x+sh.images[b.id].w));
            int y1=min(SH_H,min(a.y+sh.images[a.id].h,b.y+sh.images[b.id].h));
            for(int y=y0;y<y1;y+=128)for(int x=x0;x<x1;x+=128){
                int w=min(128,x1-x),h=min(128,y1-y);
                for(int v=0;v<h;v++)for(int u=0;u<w;u++){
                    int p=(y+v)*SH_W+x+u;
                    if(!sh.coverage[p]||sh.coverage[p]==128)continue;
                    SHHit own=sh.hits[sh.owner[p]];
                    for(int k=0;k<3;k++)
                        sh_cell(tile+((v*3+k)*w+u)*12,&own,(x+u)*3,(y+v)*3+k,3);
                }
                glTexSubImage2D(GL_TEXTURE_2D,0,x*3,y*3,w*3,h*3,GL_RGBA,GL_UNSIGNED_BYTE,tile);
            }
        }
    }
}
/* Invoked only on a changed, locked 8-bit primary. The matching pass scans
   native pixels once; texture data is uploaded only on region changes. */
static void sh_update(GLuint prog,const BYTE *src,int pitch,int w,int h){
    sh.active=0;
    if(w!=SH_W||h!=SH_H||!prog||pitch<w||!src||!sh_init(prog))return;
    sh.nhits=0;
    memset(sh.coverage,0,sizeof(sh.coverage));
    for(int y=0;y<h;y++){
        const BYTE *row=src+y*pitch;
        for(int x=0;x<=w-8;x++){
            uint32_t key=sh32(row+x);
            if(key==(key&255u)*0x01010101u)continue;
            for(int k=sh.first[sh_bucket(key)];k;k=sh.keys[k].next){
                SHAnchor *a=&sh.keys[k];
                if(key==a->key && (sh32(row+x+4)&a->mask)==a->check)
                    sh_match(a->id,x-a->x,y-a->y,src,pitch);
            }
        }
    }
    if(!sh.nhits){sh.nlast=0;return;}
    glActiveTexture(GL_TEXTURE0+2);
    glBindTexture(GL_TEXTURE_2D,sh.tex[0]);
    if(sh.nhits!=sh.nlast||memcmp(sh.hits,sh.last,sizeof(SHHit)*sh.nhits)){
        for(int i=0;i<sh.nhits;i++){
            SHHit hit=sh.hits[i];
            SHImage *im=&sh.images[hit.id];
            if(!im->rgba)continue;
            int x=max(hit.x,0),y=max(hit.y,0);
            int rw=min(w,hit.x+im->w)-x,rh=min(h,hit.y+im->h)-y;
            int start=(y-hit.y)*im->w*9+(x-hit.x)*3;
            glPixelStorei(GL_UNPACK_ROW_LENGTH,im->w*3);
            const BYTE *texture=im->rgba+start*4;
            if(hit.training){
                static BYTE tile[144*144*4];
                for(int j=0;j<144;j++)sh_cell(tile+144*j*4,&hit,x*3,y*3+j,144);
                texture=tile;
            }
            glTexSubImage2D(GL_TEXTURE_2D,0,x*3,y*3,rw*3,rh*3,GL_RGBA,GL_UNSIGNED_BYTE,texture);
        }
        glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
        memcpy(sh.last,sh.hits,sizeof(SHHit)*sh.nhits);sh.nlast=sh.nhits;
    }
    sh_intersections();
    glActiveTexture(GL_TEXTURE0+3);
    glBindTexture(GL_TEXTURE_2D,sh.tex[1]);
    glTexSubImage2D(GL_TEXTURE_2D,0,0,0,w,h,GL_RED,GL_UNSIGNED_BYTE,sh.coverage);
    glActiveTexture(GL_TEXTURE0);
    sh.active=1;
}
static void sh_palette(const int *pal){
    int base=0,cur=0;
    for(int i=16;i<224;i++){
        int v=pal[i];
        cur+=(v&255)+((v>>8)&255)+((v>>16)&255);
        base+=sh.palette[3*i]+sh.palette[3*i+1]+sh.palette[3*i+2];
    }
    if(!sh.file)base=SH_HULL_LUMA;
    sh.gain=base?min(1.f,(float)cur/base):1.f;
}
static void sh_draw(void){
    if(!sh.tex[0])return;
    glUniform1i(sh.enabled,sh.active);
    glUniform1i(sh.art,2); glUniform1i(sh.mask,3);
    if(sh.active){
        glUniform1f(sh.gainLoc,sh.gain);
        if(sh.paperLoc>=0)glUniform2iv(sh.paperLoc,sh.nhits,sh.paper[0]);
    }
}
