#version 130
// cnc-ddraw runs this pass after the indexed frame has been converted to RGB.
// InputSize is the active image, which can be smaller than the backing texture.
#ifdef VERTEX
in vec2 VertexCoord;
in vec2 TexCoord;
out vec2 uv;
void main() {
    gl_Position = vec4(VertexCoord, 0.0, 1.0);
    uv = TexCoord;
}
#endif

#ifdef FRAGMENT
uniform sampler2D Texture;
uniform sampler2D SteelArt;
uniform sampler2D SteelMask;
uniform int SteelLayer;
uniform float SteelGain;
uniform ivec2 SteelPaper[96];
uniform vec2 TextureSize;
uniform vec2 InputSize;
uniform vec2 OutputSize;
in vec2 uv;
out vec4 color;

vec3 pixel(ivec2 p) {
    return texelFetch(Texture, clamp(p, ivec2(0), ivec2(InputSize)-1), 0).rgb;
}

// Linear coverage of the original pixel by a screen pixel. At an integer
// multiple this preserves each texel exactly, including single-pixel strokes.
vec3 lerp4(vec3 a, vec3 b, vec3 c, vec3 d, vec2 f) {
    return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);
}

vec3 cubic(vec3 a, vec3 b, vec3 c, vec3 d, float t) {
    vec3 m = mix(b-a, c-b, t);
    vec3 n = mix(c-b, d-c, t);
    return mix(b,c,t) + 0.5*t*(1.0-t)*(m-n);
}

void main() {
    vec2 p = uv*TextureSize-0.5;
    ivec2 i = ivec2(floor(p));
    vec2 f = fract(p);
    vec3 a = pixel(i), b = pixel(i+ivec2(1,0));
    vec3 c = pixel(i+ivec2(0,1)), d = pixel(i+ivec2(1,1));
    vec3 lo = min(min(a,b),min(c,d)), hi = max(max(a,b),max(c,d));
    vec3 span = hi-lo;
    float contrast = max(max(span.r, span.g),span.b);
    vec2 coverage = clamp((f-0.5)*max(OutputSize/InputSize,vec2(1.0))+0.5,0.0,1.0);
    vec3 crisp = lerp4(a,b,c,d,coverage);
    // The owner-supplied art occupies its original logical rectangle even on
    // widescreen outputs. Respect the coverage of the cursor and popups.
    if (SteelLayer!=0) {
        vec2 coord = (p + vec2(0.5))/InputSize;
        float mark = texture(SteelMask,coord).r;
        // Repaint inventory silhouettes only on a proven flat background.
        // Use the current frame for the paper colour, including palette fades.
        int slot = int(mark*255.0+0.5)-1;
        if (slot>=0 && slot<96) {
            vec4 ink = texture(SteelArt,coord);
            color = vec4(mix(pixel(SteelPaper[slot]),ink.rgb*SteelGain,ink.a),1.0);
            return;
        }
        if (mark>0.90) {
            vec4 rgb = texture(SteelArt,coord);
            color = vec4(mix(crisp,rgb.rgb*SteelGain,rgb.a),1.0);
            return;
        }
        if (mark>0.20) {
            // Indexed-only art: estimate the local diagonal. Keep detail on
            // contours without inventing a new skin tone or smoothing labels.
            vec3 l = vec3(0.26,0.60,0.14);
            float ac = abs(dot(a-d,l));
            float bd = abs(dot(b-c,l));
            float r = f.x + f.y;
            vec3 mainDiag = mix(a,d,min(f.x,f.y)) +
                   max(f.x-f.y,0.)*(b-a) + max(f.y-f.x,0.)*(c-a);
            vec3 crossDiag = r<1.0 ? a + f.x*(b-a) + f.y*(c-a) :
                    d + (1.-f.x)*(c-d) + (1.-f.y)*(b-d);
            vec3 base = lerp4(a,b,c,d,f);
            float bias = smoothstep(0.025,0.4,abs(ac-bd))*0.8;
            vec3 painted = mix(base, ac<bd ? mainDiag : crossDiag, bias);
            color = vec4(mix(painted,crisp,0.27),1.0);
            return;
        }
    }
    // Keep type, reticles and UI outlines crisp. Smooth colour ramps only.
    if (contrast > 0.36 || contrast < 0.003) {
        color = vec4(crisp,1.0);
        return;
    }
    vec3 top = cubic(pixel(i+ivec2(-1,-1)),pixel(i+ivec2(0,-1)),
                     pixel(i+ivec2(1,-1)),pixel(i+ivec2(2,-1)),f.x);
    vec3 mid0 = cubic(pixel(i+ivec2(-1,0)),a,b,pixel(i+ivec2(2,0)),f.x);
    vec3 mid1 = cubic(pixel(i+ivec2(-1,1)),c,d,pixel(i+ivec2(2,1)),f.x);
    vec3 bottom = cubic(pixel(i+ivec2(-1,2)),pixel(i+ivec2(0,2)),
                        pixel(i+ivec2(1,2)),pixel(i+ivec2(2,2)),f.x);
    vec3 paint = clamp(cubic(top,mid0,mid1,bottom,f.y),lo,hi);
    color = vec4(mix(paint,crisp,smoothstep(0.07,0.36,contrast)),1.0);
}
#endif
