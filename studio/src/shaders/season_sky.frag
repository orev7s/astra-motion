#version 330
// The angular distance texture stores the outer radius of each mark for
// every azimuth. Unfold four white tips into the twelve orange sunbeams.
uniform sampler2D contours;
uniform sampler2D weather;
uniform sampler2D aurora;
uniform sampler2D stars;
uniform vec3 sun;
uniform float angle;
uniform float f;
uniform float horizon;
uniform float cold;
uniform float spring;
uniform float dusk;
in vec2 uv;
out vec4 frag;

const vec2 res = vec2(1920.,1080.);
float bell(float x, float r) {return exp(-abs(x)/r);}
float sat(float x) {return clamp(x,0.,1.);}
vec3 field(vec3 morning,vec3 winter,vec3 vernal,vec3 sunset){
    return mix(mix(mix(morning,winter,cold),vernal,spring),sunset,dusk);
}

// Layered cloud banks in perspective. A glance up sees the undersides of
// the moving clouds, while their sunstruck leading edges rake the horizon.
vec3 cloudLayer(vec2 coord, vec3 sky, float warm, float phase, float strength) {
    vec2 fly=vec2(phase,0.);
    vec3 n=texture(weather,coord+fly).rgb;
    float wisp=texture(weather,coord*vec2(.73,1.58)+.03*n.bg+fly*1.35+.19).b;
    float veil=.52*n.r+.28*n.g+.12*n.b+.22*wisp;
    float mask=smoothstep(.525,.757,veil);
    float silver=exp(-abs(veil-.56)*22.)*mask;
    float l=max(.0,n.b*1.43-.39);
    vec3 shade=field(vec3(.425,.281,.409),vec3(.50,.668,.86),
                    vec3(.34,.58,.73),vec3(.177,.065,.22));
    vec3 bright=field(vec3(1.,.646,.475),vec3(.975,1.,1.),
                      vec3(.99,1.,1.),vec3(.94,.24,.254));
    vec3 tops=mix(shade,bright,sat(.73*l+.32*warm));
    tops+=vec3(.95,.60,.38)*silver*warm;
    return mix(sky,tops,mask*strength);
}

void main(){
    vec2 px=uv*res;
    float alt=max(.0,(horizon-px.y)/768.);
    vec2 to=px-sun.xy;
    float dist=length(to);
    float east=(px.x-960.+.14*(960.-sun.x))/960.;
    float solar=bell(dist,301.);
    float limb=bell(to.x,682.);
    vec3 zenith=field(vec3(.044,.075,.245),vec3(.057,.189,.44),
                      vec3(.048,.243,.39),vec3(.041,.032,.144));
    vec3 middle=field(vec3(.72,.255,.40),vec3(.29,.576,.85),
                      vec3(.19,.62,.807),vec3(.551,.105,.265));
    vec3 ground=field(vec3(.99,.623,.345),vec3(.942,.942,.99),
                      vec3(.993,.96,.80),vec3(.996,.37,.09));
    float evening=smoothstep(324.,336.,f);
    float day=max(cold,spring)*(1.-dusk);
    float grad=alt*(1.+.245*evening)+.235*(1.-limb);
    vec3 sky=mix(ground,middle,smoothstep(.03,.54,grad));
    sky=mix(sky,zenith,smoothstep(.39,1.09,grad));
    vec2 coord=vec2(east*.072,.09)/(alt+.193);
    coord+=vec2(.26+sun.x*.000031,.12);
    float drift=(f-297.)*.009;
    vec3 wisps = texture(weather,coord*vec2(.81,3.8)+vec2(.12+drift,0.)).rgb;
    sky+=vec3(.088,.046,.048)*pow(wisps.b,2.)*(1.-day);
    sky+=texture(stars,uv*vec2(.87,.86)+vec2(drift*.34,.02)).rgb
           *smoothstep(.41,.97,alt)*(1.-day)*.81;
    sky=cloudLayer(coord*vec2(1.11,4.0)+vec2(.43,.11),sky,limb,drift*.7,
                   (.34+.05*day)*smoothstep(.06,.32,alt));
    sky=cloudLayer(coord*vec2(.88,1.61),sky,limb,drift*.53,
                   (.78+.17*day)*smoothstep(.02,.33,alt));
    // Long bands of warm air in the lower atmosphere.
    float strand=texture(weather,vec2(coord.x*.67+drift,coord.y*9.39)).b;
    sky+=vec3(.43,.17,.1)*pow(strand,3.)*bell(alt-.23,.16)*(1.-day)*limb;
    vec3 horizonLight=field(vec3(.50,.26,.131),vec3(.29,.36,.48),
                            vec3(.65,.55,.31),vec3(.97,.34,.081));
    sky+=horizonLight*limb*bell(alt-.13,.177)*.85;
    sky+=horizonLight*solar*(.16+.63*dusk);
    sky+=vec3(.21,.117,.037)*bell(to.x,569.)*bell(to.y,129.)*dusk;
    // The old aurora peels back as the cursor starts pulling the light.
    float pulse=smoothstep(297.8,302.,f);
    if(f<304.){
        float pressure=length((px-vec2(717.,278.))*vec2(.73,1.));
        vec2 shift=mix(vec2(.0),to/res,pulse*.073);
        vec2 old=uv-shift+((vec2(772.,274.)-sun.xy)/res)*bell(dist,395.);
        vec3 prev=texture(aurora,clamp(old,.0,1.)).rgb;
        float gate=f-298.-pressure*.00277+.59*(wisps.g-.5);
        float revealed=smoothstep(-.14,1.98,gate);
        sky=mix(prev,sky,revealed);
        sky+=vec3(.48,.32,.17)*bell(gate-.85,.41)*(1.-pulse*.53);
    }
    // Bright core, warm umbra and the sharply defined spokes of the sun.
    float azimuth=atan(to.y,to.x)/6.283185-angle/360.;
    float morph=smoothstep(298.54,302.37,f);
    float r=2.*dist/sun.z;
    vec2 ray=texture(contours,vec2(azimuth,.5)).rg;
    float edge=r-mix(ray.r,ray.g,morph);
    float aa=clamp(.65*fwidth(edge),.004,.07);
    float body=1.-smoothstep(-aa,aa,edge);
    float start=bell(f-301.9,1.1);
    float rim=bell(edge,.03)*.74+bell(edge,.24)*.16;
    float corona=bell(r,.68);
    float amber=1.-.6*day;
    vec3 orange=vec3(1.,.312,.103);
    vec3 central=vec3(1.,.756,.316);
    float glint=bell(r,.245)*.87+sat(-to.y/sun.z+.42)*.34;
    vec3 star=mix(vec3(1.),mix(orange,central,glint),morph);
    float granules=(wisps.b-.5)*.084;
    float beam=pow(.5+.5*cos(azimuth*75.398),2.);
    star+=vec3(.05,.218,.14)*rim+vec3(.44,.48,.34)*(start+.25*dusk);
    star+=vec3(.54,.44,.33)*granules;
    // Directional atmospheric bloom scatters across the sky and onto the lake.
    sky+=vec3(.96,.43,.153)*corona*(.198+.22*amber+start*.4);
    sky+=vec3(.81,.248,.055)*morph*day*(.54+.53*beam)*bell(r,.85);
    sky+=vec3(.72,.288,.128)*rim*.27*sat(r*6.);
    sky=mix(sky,star,body);
    sky+=vec3(.53,.354,.175)*(bell(r,.16)+bell(r,.038))*1.12;
    float blade=bell(abs(to.x),342.)*bell(to.y,3.8);
    sky+=mix(vec3(.49,.82,.99),vec3(.99,.61,.215),morph)
            *blade*(.27+.62*start);
    // Thin cloud wisps occasionally pass across the feet of the sun.
    float occlude=smoothstep(.56,.92,strand)*bell(to.y-sun.z*.33,32.)*dusk;
    sky=mix(sky,vec3(.86,.206,.078),occlude*.44);
    frag=vec4(sky,1.);
}
