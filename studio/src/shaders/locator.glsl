#version 330
uniform vec3 eye, right, up, look, boat;
uniform float time, fl, mirror, chart;
uniform sampler2D relief, elevation, weather;
float sat(float v){return clamp(v,0.,1.);}
float peak(float v,float width){return exp(-abs(v)/width);}
vec2 atlas(vec2 p){return (p-vec2(-9.,-8.))/19.;}
vec3 sunset(){return normalize(mix(vec3(.012,.061,1.),vec3(-.351,.121,1.),smoothstep(3.,16.,time)));}
vec2 slope(vec3 v){return v.xy / max(.002, v.z);}
float beam(vec2 p){return peak(length(p-boat.xz) - .113*pow(max(0.,time-.46),2.52), .045);}
#ifndef VERTEX
// An active range return follows the valleys and narrows around the skiff.
vec3 crossing(vec2 p){
    vec2 g=abs(fract(p/.78125+.5)-.5);
    vec2 dp=max(fwidth(p/.78125),vec2(.0001));
    float graticule=peak(min(g.x/dp.x,g.y/dp.y),.495);
    float plus=peak(max(g.x/dp.x,g.y/dp.y),6.8);
    vec3 guide=vec3(.62,.834,.94)*graticule*(.257+1.31*plus);
    float distance=length(p-boat.xz);
    for(int k=0;k<2;k++){
        float age=time-17.45-float(k)*2.1;
        float radius=.231*pow(max(0.,age),1.32);
        float gap=radius-distance;
        float wave=peak(gap,.0067)+.42*peak(gap,.024)+.257*peak(gap,.14)*step(.0,gap);
        guide+=vec3(1.,.303,.1)*wave*(1.15-float(k)*.58)*smoothstep(.0,.48,age)*(1.-smoothstep(3.,7.,age));
    }
    return guide;
}
#endif
