#version 330
// xz are pinned when the browser clicks into place. The furrows of the
// landscape unfold out of the flat tab around its long hinge.
in vec3 position;
in vec3 normal;
in float ridges;
in vec2 tex;
in vec4 tile;     // center x, center z, width, length
in vec4 variation; // offset in frames, stagger, yaw, URL
uniform float f;
uniform vec3 camera;
uniform float horizon;
uniform float roll;
out vec3 local;
out vec3 n;
out float detail;
out vec2 uv;
out vec3 from;
out float flick;
flat out float layer;
out float turn;
out float landed;
out float catchlight;

mat2 rotation(float t) { return mat2(cos(t),sin(t),-sin(t),cos(t)); }
void main(){
    float x=tile.x, z=tile.y, w=tile.z;
    vec3 outpos=vec3(position.x,max(position.y,0.),position.z);
    float stagger=variation.y;
    float t=f-variation.x;
    float settled=smoothstep(-6.3,0.,t);
    float q=1.-settled;
    vec2 d=tex-.5;
    float inAir=1.-smoothstep(-11.,-2.,t);
    float swing=1.38+stagger*.32+.31*sin(.47*t+stagger*6.);
    // The top edge hinges away. Each photograph is printed on the reverse side.
    float beta=1.71*q+.61*sin(q*3.14159)+q*(swing-1.6)+.71*q*inAir;
    float span=mix(tile.w,w*.626,clamp(q*7.,0.,1.));
    float flex=.075*sin(d.y*3.141592)*sin(d.x*3.14159);
    vec3 panel=vec3(d.x*w*(1.-.065*q),flex*q*w,-d.y*span);
    panel.yz=rotation(beta)*panel.yz;
    panel.xz=rotation(variation.z*q+q*.17*sin(f*.38+stagger))*panel.xz;
    panel.xy=rotation(q*(.21*stagger+.31*sin(.34*t+variation.z)))*panel.xy;
    // The first pass of windows is above the floor, then the whole sheet
    // settles into the actual terrain. The camera moves through the valley.
    float rise=(.091+.043*stagger)*z+.054;
    float arch=sin(q*3.141592);
    float lift=inAir*(.26+.091*stagger)+rise*q+w*.34*arch;
    float splay=inAir*.114*sin(variation.z*1.41+f*.23);
    vec3 centre=vec3(x+z*splay,lift,z+.32*w*stagger*inAir-.05*inAir);
    vec3 moved=centre+panel;
    float unfurl=smoothstep(-3.,.0,t);
    moved.y+=max(0.,position.y)*smoothstep(-6.,-1.,t);
    vec3 finalPos=mix(moved,outpos,unfurl);
    vec3 v=finalPos-camera;
    vec2 px=1170.*v.xy;
    px.y+=(540.-horizon)*v.z;
    px=rotation(roll)*px;
    gl_Position=vec4(px/vec2(960.,540.),v.z-.015,v.z);
    local=position; n=normal; detail=ridges; uv=tex;
    from=v;
    turn=beta;
    flick=t;
    layer=variation.w;
    landed=unfurl;
    catchlight=.48+.51*sin(variation.y*13.+.19*f+beta*2.);
}
