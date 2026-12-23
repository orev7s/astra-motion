#version 330
uniform sampler2DArray web;
uniform float time;
in vec3 uv;
in vec3 n;
in vec3 light;
in vec2 size;
in vec3 view;
out vec4 color;

float sat(float v){return clamp(v,0.,1.);}
void main(){
    vec2 b = uv.xy;
    vec3 v = normalize(view);
    vec3 N = normalize(n);
    float ndv = dot(v,N);
    bool back = ndv<0.;
    if (back) N=-N;
    vec3 r = reflect(-v,N);
    // Browser corners and the bevel on the front of the glass.
    vec2 edge = (.5 - abs(b-.5))*size;
    float radius = min(size.x,size.y)*.064;
    vec2 q=radius-edge;
    float sdf=radius-length(max(q,0.))-min(max(q.x,q.y),0.);
    if(sdf<0.) discard;
    float lip = 1.-smoothstep(.2,.87,sdf);
    vec2 sampleUV = b;
    float i=uv.z;
    float clock=time+.86*light.x;
    if ((i>3.5 && i<7.5) || i>13.5){
        if(b.y>.15){
            sampleUV=(sampleUV-vec2(.5,.57))*(.9+.069*cos(.26*clock))+vec2(.5,.57);
        }
    }
    vec3 ink=texture(web,vec3(sampleUV,i)).rgb;
    // Search fields keep typing and the page loads during the fly-through.
    if(i>7.5 && i<10.5 && b.x>.26 && b.x<.765 && b.y>.71 && b.y<.815){
        float pen=.28+.38*fract(.042*clock);
        if(b.x>pen)ink=vec3(.99);
        if(abs(b.x-pen)<.0026)ink=vec3(.12);
    }
    if(b.y>.138 && b.y<.151 && b.x<fract(.024*clock+.63)){
        ink=vec3(.05,.61,.48);
    }
    float fresnel=pow(1.-abs(ndv),3.);
    vec3 lightDir=normalize(vec3(-.25,-.53,.81));
    float spec=pow(sat(dot(normalize(v+lightDir),N)),45.);
    float edgeLight=exp(-abs(r.x+.56*r.y-.35*sin(.24*time)) * 52.);
    float band=exp(-abs(r.x-.43*r.y+.28) * 11.);
    vec3 reflectance=vec3(.84,.9,1.)*(.23*spec+.21*band+.16*fresnel+.13*edgeLight);
    vec3 under=vec3(.5,.57,.67)*(.53+.16*cos(r.y*17.+r.x*13.));
    float shade = sat(dot(N,lightDir));
    ink *= .62+.42*shade;
    if(back)ink=under+.14*ink;
    ink=mix(ink,under,lip*.92);
    ink+=reflectance;
    float shine=exp(-abs(sdf-.8)*2.1);
    ink+=vec3(.72,.89,1.)*(shine*.28+.85*edgeLight*lip);
    float depth=light.y;
    if(depth>0.){
        vec3 steel=mix(vec3(.067,.10,.135),vec3(.07,.22,.33),.5+.5*cos(.7*depth+2.*r.x-r.y));
        ink=mix(ink*.28,steel,.74)+(.06+.31*edgeLight+.03*depth)*vec3(.62,.85,1.)*lip;
        ink+=.21*lip*vec3(.94,.91,.85)*pow(.5+.5*sin(.56*depth-.3*time+light.x),10.);
    }
    ink=mix(vec3(.935),ink,light.z);
    color=vec4(ink,1.);
}
