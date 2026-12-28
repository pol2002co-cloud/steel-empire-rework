"""Run after build_art.py. Usage: python hd/test_hd_match.py [path/to/zig.exe]."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKS = HERE.parents[1] / 'checks'
OUT = CHECKS / 'match320'

# Keep the real pack reader, lookup, hit selection and mask writes. Only the
# executable directory and GL calls need stand-ins for this offline test.
HARNESS = r'''
#include <windows.h>
#include <stdio.h>
#include <GL/gl.h>
static int hulls_only;
#define GetModuleFileNameW(m,p,n) GetFullPathNameW(hulls_only?L"match.exe":L"../match.exe",n,p,NULL)
#define glGetUniformLocation(...) 1
#define glGenTextures(n,p) ((p)[0]=1,(p)[1]=2)
#define glActiveTexture(...)
#define glBindTexture(...)
#define glTexParameteri(...)
#define glTexImage2D(...)
static int stride;
static BYTE pixels[1440][1920][4];
#define glPixelStorei(k,n) (stride=(n))
static void upload(int x,int y,int w,int h,const BYTE *data){
    if(x<0||y<0||x+w>1920||y+h>1440||stride && stride<w)exit(11);
    for(int j=0;j<h;j++)memcpy(pixels[y+j][x],data+j*(stride?stride:w)*4,w*4);
}
#define glTexSubImage2D(t,l,x,y,w,h,f,k,d) do{if((f)==GL_RGBA)upload(x,y,w,h,d);}while(0)
#define glUniform2iv(...)
#define glDeleteTextures(...)
#define glUniform1i(...)
#define glUniform1f(...)
#include "steel_hd.h"

enum { PITCH = SH_W + 8 };
static BYTE frame[SH_H][PITCH];

static void check(int id, int cursor){
    SHImage *im=&sh.images[id];
    if(im->kind==5)return;  // compositor reference, never an independent hit
    // Art linked into the renderer deliberately covers older art of the same sprite.
    for(int i=sh.count-SH_BUILTIN;id<sh.count-SH_BUILTIN && i<sh.count;i++){
        SHImage *new=&sh.images[i];
        if(new->w!=im->w || new->h!=im->h)continue;
        // medal_patch.py redrew 18 pixels of item 56; the game no longer draws the old one.
        int changed=0;
        for(int k=0;k<im->w*im->h;k++)changed+=new->ref[k]!=im->ref[k];
        if(changed<=18)return;
    }
    int w=im->w, h=im->h, x=(SH_W-w)/2, y=(SH_H-h)/2;
    int transparent=im->kind>=2;
    memset(frame,94,sizeof(frame));
    for(int j=0;j<h;j++)for(int i=0;i<w;i++){
        BYTE p=im->ref[j*w+i];
        if(p || !transparent)frame[y+j][x+i]=p;
    }
    if(cursor){
        SHAnchor *a=&sh.keys[id*2+cursor];
        for(int j=0;j<9 && y+a->y+j<SH_H;j++)
            for(int i=0;i<=j/2;i++)frame[y+a->y+j][x+a->x+i]^=255;
    }
    sh_update(1,*frame,PITCH,SH_W,SH_H);
    // Some cards share the same HD painting under different native labels.
    int found=0;
    for(int t=0;t<sh.nhits;t++){
        SHHit hit=sh.hits[t];
        SHImage *other=&sh.images[hit.id];
        if(hit.x!=x || hit.y!=y || other->w!=w || other->h!=h)continue;
        if(!im->rgba ? !other->rgba : other->rgba && !memcmp(im->rgba,other->rgba,w*h*36))
            found++;
    }
    if(!sh.active || found!=1){
        printf("%d %d hit %d %d\n",id,cursor,sh.nhits,sh.nhits ? sh.hits[0].id : -1);
        return;
    }
    int covered=0, visible=0;
    for(int j=0;j<h;j++)for(int i=0;i<w;i++){
        int p=im->ref[j*w+i], mask=sh.coverage[(y+j)*SH_W+x+i];
        int native=im->kind==4 ? (p?p:94)!=frame[y+j][x+i] :
            (transparent && !p) || p!=frame[y+j][x+i] ||
            (im->kind==1 && j<104 && i<318 && p!=63);
        visible+=!native;
        if(!mask)continue;
        if(native || mask!=(im->kind==4?1:im->rgba?255:128)){
            printf("%d %d mask %d %d\n",id,cursor,i,j);
            return;
        }
        covered++;
    }
    if(!covered || covered*100<visible*97)
        printf("%d %d coverage %d %d\n",id,cursor,covered,visible);
}

static void place(SHImage *im,int x,int y){
    for(int j=0;j<im->h;j++)for(int i=0;i<im->w;i++){
        BYTE p=im->ref[j*im->w+i];
        if(p && (unsigned)(x+i)<SH_W && (unsigned)(y+j)<SH_H)frame[y+j][x+i]=p;
    }
}
static void raids(void){
    int count=sh.count-SH_BUILTIN;
    SHImage *a=&sh.images[count-8],*b=&sh.images[count-4];
    for(int mode=0;mode<5;mode++){
        int x=mode==1?-3:mode==2?SH_W-a->w+3:100;
        int y=mode==3?-3:mode==4?SH_H-a->h+3:100;
        memset(frame,94,sizeof(frame));
        place(a,x,y);
        if(!mode)place(b,x+64,y);
        sh_update(1,*frame,PITCH,SH_W,SH_H);
        if(sh.nhits!=(mode?1:2)||stride)exit(12+mode);
        for(int j=0;j<a->h;j++)for(int i=0;i<a->w;i++){
            if(!a->ref[j*a->w+i] || (unsigned)(x+i)>=SH_W || (unsigned)(y+j)>=SH_H)continue;
            if(sh.coverage[(y+j)*SH_W+x+i]!=255)exit(17);
            if(memcmp(pixels[(y+j)*3][(x+i)*3],a->rgba+(j*3*a->w+i)*12,12))exit(18);
        }
    }
}
static void ships(void){
    int ui=0,field=0;
    for(int i=sh.count-SH_BUILTIN;i<sh.count-SH_UI_COUNT;i++){
        SHImage *im=sh.images+i;
        if(!im->rgba || (im->kind!=3 && im->kind!=4))exit(40);
        if(im->kind==3)field++;else ui++;
        for(int pass=0;pass<2;pass++){
            int x=pass?(im->kind==3?-3:78):62,y=pass?134:118;
            // A sea or chart texture must remain visible through transparent pixels.
            for(int j=0;j<SH_H;j++)for(int k=0;k<SH_W;k++)frame[j][k]=78+(j+k)%7;
            place(im,x,y);
            SHAnchor *a=sh.keys+2*i+1;
            // Keep one anchor when the left viewport edge occludes the other.
            int cx=x<0?-1:x+a->x+3,cy=y+a->y;
            if(cx>=0)frame[cy][cx]^=255;
            sh_update(1,*frame,PITCH,SH_W,SH_H);
            if(!sh.active || sh.nhits!=1 || sh.hits[0].id!=i || stride){
                fprintf(stderr,"Hull %d %dx%d at %d,%d: %d hits, anchors %d,%d and %d,%d\n",
                        i,im->w,im->h,x,y,sh.nhits,a->x,a->y,a[1].x,a[1].y);
                exit(41);
            }
            for(int j=0;j<im->h;j++)for(int k=max(-x,0);k<im->w;k++){
                int p=(y+j)*SH_W+x+k;
                int visible=im->ref[j*im->w+k] && (x+k!=cx || y+j!=cy);
                if(sh.coverage[p]!=(visible?255:0))exit(42);
                if(visible && memcmp(pixels[(y+j)*3][(x+k)*3],im->rgba+(j*3*im->w+k)*12,12))exit(43);
            }
        }
        // An isolated eight-byte match under a dialog is not a ship.
        memset(frame,0,sizeof(frame));
        SHAnchor *a=sh.keys+2*i+1;
        memcpy(frame[60+a->y]+20+a->x,im->ref+a->y*im->w+a->x,8);
        sh_update(1,*frame,PITCH,SH_W,SH_H);
        if(sh.active || sh.nhits)exit(44);
    }
    if(ui<8 || field<6)exit(45);
}
static void inventory(void){
    SHImage *im=NULL;
    for(int i=0;i<sh.count;i++)if(sh.images[i].kind==4){im=&sh.images[i];break;}
    if(!im)exit(22);
    for(int pass=0;pass<2;pass++){
        memset(frame,94,sizeof(frame));
        for(int y=0;y<im->h;y++)for(int x=0;x<im->w;x++)
            frame[y+12][x+12]=pass?80+(x+y)%5:94;
        place(im,12,12);
        frame[12][12]=210;
        sh_update(1,*frame,PITCH,SH_W,SH_H);
        if(sh.nhits!=1 || sh.coverage[12*SH_W+12])exit(23);
        if(!pass && frame[sh.paper[0][1]][sh.paper[0][0]]!=94)exit(24);
        for(int y=0;y<im->h;y++)for(int x=0;x<im->w;x++){
            int c=sh.coverage[(12+y)*SH_W+12+x];
            if((x||y) && c!=(pass?(im->ref[y*im->w+x]?128:0):1))exit(25);
        }
    }
}
static void training(void){
    SHImage *armor=NULL;
    for(int i=0;i<sh.count;i++)
        if(sh.images[i].kind==4 && sh.images[i].w==48){armor=&sh.images[i+5];break;}
    if(!sh.training || !armor || armor->h!=48)exit(30);
    memset(frame,94,sizeof(frame));
    for(int y=0;y<443;y++)memcpy(frame[y],sh.training+y*640,640);
    // Dark and bright textures, beside the list and below the fourth label.
    int ox[]={70,385,242},oy[]={77,77,272};
    for(int i=0;i<3;i++)place(armor,ox[i],oy[i]);
    sh_update(1,*frame,PITCH,640,480);
    if(sh.nhits!=3)exit(31);
    for(int i=0;i<3;i++){
        int x=ox[i],y=oy[i];
        for(int j=0;j<144;j++)for(int k=0;k<144;k++){
            int p=(y+j/3)*640+x+k/3;
            if(sh.coverage[p]!=255)exit(32);
            const BYTE *art=armor->rgba+(j*144+k)*4;
            for(int c=0;c<3;c++){
                int bg=sh.palette[3*sh.training[p]+c];
                int expected=(art[c]*art[3]+bg*(255-art[3])+127)/255;
                if(pixels[y*3+j][x*3+k][c]!=expected)exit(33);
            }
        }
    }
    FILE *shot=fopen("../hd035/retraining.rgba","wb");
    if(!shot)exit(34);
    fwrite(pixels,1,sizeof(pixels),shot);
    fclose(shot);
    frame[101][409]^=255;
    sh_update(1,*frame,PITCH,640,480);
    if(sh.coverage[101*640+409])exit(35);
    // Same icon, same place. Changing the backdrop must invalidate cached uploads.
    memset(frame,94,sizeof(frame));
    for(int i=0;i<3;i++)place(armor,ox[i],oy[i]);
    sh_update(1,*frame,PITCH,640,480);
    if(sh.nhits!=3 || memcmp(pixels[77*3][385*3],armor->rgba,12))exit(36);
}
int main(void){
    if(!sh_init(1) || !sh.count)return 1;
    printf("%d %d %d\n",sh.count,SH_HULL_COUNT,SH_UI_COUNT);
    for(int i=0;i<sh.count;i++)for(int c=0;c<=2;c++)check(i,c);
    ships();
    raids();
    inventory();
    training();
    FILE *gallery=fopen("../gallery.raw","rb");
    if(!gallery)return 19;
    for(int y=0;y<SH_H;y++)if(fread(frame[y],1,SH_W,gallery)!=SH_W)return 20;
    fclose(gallery);
    sh_update(1,*frame,PITCH,SH_W,SH_H);
    if(sh.nhits!=85)return 21;
    FILE *hover=fopen("../hover.raw","rb");
    if(!hover)return 7;
    for(int y=0;y<SH_H;y++)if(fread(frame[y],1,SH_W,hover)!=SH_W)return 8;
    fclose(hover);
    sh_update(1,*frame,PITCH,SH_W,SH_H);
    for(int y=150;y<SH_H;y++)for(int x=0;x<SH_W;x++)
        if(sh.coverage[y*SH_W+x]!=255)return 9;
    FILE *demo=fopen("../display.raw","rb");
    if(!demo)return 2;
    for(int y=0;y<SH_H;y++)if(fread(frame[y],1,SH_W,demo)!=SH_W)return 3;
    fclose(demo);
    sh_update(1,*frame,PITCH,SH_W,SH_H);
    printf("demo %d\n",sh.nhits);
    // A popup clips the bottom of both cards without covering their anchors.
    for(int y=163;y<178;y++)for(int x=115;x<340;x++)frame[y][x]^=255;
    sh_update(1,*frame,PITCH,SH_W,SH_H);
    if(!sh.active || !sh.coverage[66*SH_W+100] || !sh.coverage[66*SH_W+300])return 4;
    for(int y=163;y<178;y++)for(int x=115;x<340;x++)
        if(sh.coverage[y*SH_W+x])return 5;
    memset(frame,94,sizeof(frame));
    sh_update(1,*frame,PITCH,SH_W,SH_H);
    if(sh.active || sh.nhits || sh.nlast)return 6;
    sh_remove();
    hulls_only=1;
    if(!sh_init(1) || sh.file || sh.count!=SH_BUILTIN)return 46;
    int pal[256]={0};
    sh_palette(pal);
    if(sh.gain!=0.f)return 47;
    memset(pal,255,sizeof(pal));sh_palette(pal);
    if(sh.gain!=1.f)return 48;
    ships();
    sh_remove();
    return 0;
}
'''


def main():
    OUT.mkdir(exist_ok=True)
    (CHECKS / 'hd035').mkdir(exist_ok=True)
    (OUT / 'match.c').write_text(HARNESS, encoding='ascii')
    compiler = sys.argv[1] if len(sys.argv) > 1 else 'zig'
    subprocess.run([compiler, 'cc', '-target', 'x86-windows-gnu', '-O2',
                    '-I', HERE, 'match.c', '-o', 'match.exe'], cwd=OUT, check=True)
    labels = json.loads((CHECKS / 'hd-scenes.json').read_text(encoding='utf-8'))
    run = subprocess.run([OUT / 'match.exe'], cwd=OUT, capture_output=True, text=True)
    if run.returncode:
        raise AssertionError(f'Matcher error {run.returncode}\n{run.stdout}{run.stderr}')
    result = run.stdout
    count, *errors, demo = result.splitlines()
    total, hulls, ui=map(int,count.split())
    labels.extend(('ship',i) for i in range(hulls))
    labels.extend(('ui',i) for i in range(ui))
    assert total == len(labels)
    for line in errors:
        ident, cursor, problem, a, b = line.split()
        name = labels[int(ident)][:2]
        print(f'{ident} {name} cursor={cursor} {problem} {a} {b}')
    assert demo == 'demo 18', demo
    assert not errors, f'{len(errors)} of {len(labels)*3} frames failed'
    print(f'PASS {len(labels)-1} clean frames, {2*(len(labels)-1)} cursor positions, textured retraining panels, '
          f'{hulls} ship and {ui} interface views with and without HD pack, fades, water and clipping, '
          '85 inventory cells, patterned background fallback, overlapping and clipped raids, popup mask and clearing')


if __name__ == '__main__':
    main()
