/* WF133 vendor framebuffer text renderer. Original 5x7 bitmap font.
 * Fixed to measured 800x1280 RGB888 scanout, rotated for landscape.
 * Called only after sysfs validation; writes 3,072,000 bytes to fb0.
 */
#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define W 800
#define H 1280
#define STRIDE (W * 3)
#define FRAME (STRIDE * H)
#define SCALE 2
#define COLS ((H-16)/(6*SCALE))
#define ROWS ((W-16)/(8*SCALE))
static const uint8_t font[128][7] = {
    [48] = {14,17,19,21,25,17,14},
    [49] = {4,12,4,4,4,4,14},
    [50] = {14,17,1,2,4,8,31},
    [51] = {30,1,1,14,1,1,30},
    [52] = {2,6,10,18,31,2,2},
    [53] = {31,16,16,30,1,1,30},
    [54] = {14,16,16,30,17,17,14},
    [55] = {31,1,2,4,8,8,8},
    [56] = {14,17,17,14,17,17,14},
    [57] = {14,17,17,15,1,1,14},
    [65] = {14,17,17,31,17,17,17},
    [66] = {30,17,17,30,17,17,30},
    [67] = {14,17,16,16,16,17,14},
    [68] = {30,17,17,17,17,17,30},
    [69] = {31,16,16,30,16,16,31},
    [70] = {31,16,16,30,16,16,16},
    [71] = {14,17,16,23,17,17,15},
    [72] = {17,17,17,31,17,17,17},
    [73] = {14,4,4,4,4,4,14},
    [74] = {7,2,2,2,2,18,12},
    [75] = {17,18,20,24,20,18,17},
    [76] = {16,16,16,16,16,16,31},
    [77] = {17,27,21,21,17,17,17},
    [78] = {17,25,21,19,17,17,17},
    [79] = {14,17,17,17,17,17,14},
    [80] = {30,17,17,30,16,16,16},
    [81] = {14,17,17,17,21,18,13},
    [82] = {30,17,17,30,20,18,17},
    [83] = {15,16,16,14,1,1,30},
    [84] = {31,4,4,4,4,4,4},
    [85] = {17,17,17,17,17,17,14},
    [86] = {17,17,17,17,17,10,4},
    [87] = {17,17,17,21,21,21,10},
    [88] = {17,17,10,4,10,17,17},
    [89] = {17,17,10,4,4,4,4},
    [90] = {31,1,2,4,8,16,31},
    [32] = {0,0,0,0,0,0,0},
    [46] = {0,0,0,0,0,0,4},
    [44] = {0,0,0,0,0,4,8},
    [58] = {0,4,0,0,4,0,0},
    [59] = {0,4,0,0,4,4,8},
    [45] = {0,0,0,31,0,0,0},
    [95] = {0,0,0,0,0,0,31},
    [47] = {1,1,2,4,8,16,16},
    [92] = {16,16,8,4,2,1,1},
    [91] = {14,8,8,8,8,8,14},
    [93] = {14,2,2,2,2,2,14},
    [40] = {2,4,8,8,8,4,2},
    [41] = {8,4,2,2,2,4,8},
    [61] = {0,31,0,31,0,0,0},
    [43] = {0,4,4,31,4,4,0},
    [33] = {4,4,4,4,4,0,4},
    [63] = {14,17,1,2,4,0,4},
    [35] = {10,10,31,10,31,10,10},
    [64] = {14,17,23,21,23,16,14},
    [60] = {2,4,8,16,8,4,2},
    [62] = {8,4,2,1,2,4,8},
    [42] = {0,21,14,31,14,21,0},
    [39] = {4,4,8,0,0,0,0},
    [34] = {10,10,0,0,0,0,0},
    [124] = {4,4,4,4,4,4,4},
    [37] = {17,1,2,4,8,16,17},
    [38] = {12,18,20,8,21,18,13},
};
static uint8_t frame[FRAME];
static char lines[ROWS][COLS+1];
static void pixel(int x,int y,uint8_t c) {
    int nx = W-1-y, ny=x;
    if (nx<0 || nx>=W || ny<0 || ny>=H) return;
    size_t p=(size_t)ny*STRIDE+nx*3;
    frame[p]=frame[p+1]=frame[p+2]=c;
}
static void glyph(int x,int y,unsigned char c) {
    c=(unsigned char)toupper(c);
    if (c>=128 || (c!=' ' && !memcmp(font[c],font[' '],7))) c='?';
    for (int j=0;j<7;j++) for(int i=0;i<5;i++)
        if(font[c][j] & (1 << (4-i)))
            for(int dy=0;dy<SCALE;dy++) for(int dx=0;dx<SCALE;dx++)
                pixel(x+i*SCALE+dx,y+j*SCALE+dy,235);
}
int main(void) {
    int row=0,col=0,c;
    while((c=getchar())!=EOF) {
        if(c=='\r') continue;
        if(c=='\n' || col==COLS) {
            lines[row][col]=0;
            row++;
            if(row==ROWS) {
                memmove(lines,lines+1,(ROWS-1)*sizeof(lines[0]));
                row=ROWS-1;
                memset(lines[row],0,sizeof(lines[row]));
            }
            col=0;
            if(c=='\n') continue;
        }
        lines[row][col++]=(c>=32 && c<127)?c:' ';
    }
    for(int r=0;r<ROWS;r++)
        for(int k=0;lines[r][k] && k<COLS;k++)
            glyph(8+k*6*SCALE,8+r*8*SCALE,(unsigned char)lines[r][k]);
    int fd=open("/dev/fb0",O_WRONLY);
    if(fd<0){perror("fb0");return 1;}
    size_t off=0;
    while(off<sizeof(frame)){
        ssize_t n=write(fd,frame+off,sizeof(frame)-off);
        if(n<0 && errno==EINTR) continue;
        if(n<=0){perror("fb write");close(fd);return 1;}
        off+=(size_t)n;
    }
    close(fd);
    return 0;
}
