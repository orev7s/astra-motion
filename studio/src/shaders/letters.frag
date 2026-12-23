#version 330
// Daylight and starlight both illuminate the same freestanding lettering.
// The lake sees a second projection, bent by the waves in the terrain pass.
uniform sampler2D original;
uniform sampler2D heightmap;
uniform sampler2D surface;
uniform sampler2D depths;
uniform sampler2D waves;
uniform vec3 light;
uniform float time;
uniform float level;
uniform float distanceZ;
uniform float horizon;
uniform float upper;
uniform float amber;
uniform float birth;
uniform float wetness;
uniform float exposure;
in vec2 uv;
out vec4 color;
const vec2 res=vec2(1920.,1080.);
float bell(float x, float r){return exp(-abs(x)/r);}
float sat(float v){return clamp(v,0.,1.);}
float cover(vec2 p){return texture(heightmap,p/res).r;}
vec3 material(vec2 p){
    vec2 d=(p-light.xy);
    float h=(p.y-upper)/109.;
    float beam=bell(d.x,245.)*light.z;
    // In the front material the light moves with the sun. The lower edge
    // picks up the colour of the rippled water directly under each stroke.
    vec3 ivory=mix(vec3(.86,.917,.995),vec3(.99,.967,.877),amber);
    vec3 dusk=vec3(.905,.85,.985);
    vec3 foot=mix(vec3(.42,.80,.99),vec3(.86,.91,.92),amber);
    vec3 tint=mix(dusk,foot,.5+.48*cos(p.x*.009-time*.32));
    vec3 ink=mix(ivory,tint,.28*smoothstep(-.07,.59,h));
    ink+=beam*mix(vec3(.41,.72,1.),vec3(1.,.72,.34),amber)*(.19+.13*cos(time*.44));
    ink+=.045*(1.-smoothstep(-.39,.14,h));
    ink+=exposure*vec3(.046,.05,.024);
    return ink;
}
void main(){
    vec2 px=uv*res;
    vec3 image=texture(original,uv).rgb;
    float dy=px.y-level;
    vec4 depth=texture(depths,vec2(uv.x,1.-uv.y));
    float stone=depth.a;
    float distance=depth.r*12.;
    float front=stone*(1.-smoothstep(distanceZ-.21,distanceZ-.09,distance));
    float transmission=1.-front*birth;
    vec3 ink=material(px);
    vec2 hm=texture(heightmap,uv).rg;
    float mask=hm.r*transmission;
    float haze=hm.g*transmission;
    // Clip the reflection against the real coastline. Compression, deflection
    // and lensing increase below the water line.
    if(dy>=-32. && wetness>0.){
        vec2 st=(px-vec2(time*2.35,horizon-time))/vec2(1920.,496.);
        vec2 wave=texture(waves,st).rg*4.-2.;
        vec2 ripple=texture(waves,st*vec2(1.3,1.97)+vec2(.131,-.073)).rg*4.-2.;
        float squash=1.09+.00041*max(0.,dy);
        float chaos=wave.y*.81+wave.x*.31+.34*ripple.y;
        vec2 p=vec2(px.x+(4.+dy*.011)*wave.x,level-dy*squash+(6.+.069*dy)*chaos);
        float reflection=cover(p);
        float falloff=bell(dy,345.)*sat(.83+.44*wave.x-.28*ripple.y);
        float bleed=texture(surface,p/res).r;
        vec3 halo=material(p)*.18*bleed;
        vec3 lightRay=.388*reflection*material(p)+halo;
        image+=lightRay*falloff*wetness*(1.-stone)*smoothstep(-25.,21.,dy)*vec3(.85,.91,1.);
    }
    if(mask>0. || haze>.00001){
        float incident=sat(dot(image,vec3(.31,.56,.13)));
        float bloom=texture(surface,uv).r*transmission;
        vec3 reflected=vec3(.35,.68,.99)*(.08+.17*light.z);
        vec3 source=mix(vec3(.025,.051,.098),vec3(.058,.093,.119),amber);
        // Gentle backlight in the haze. Keep the edges clean against the snow.
        float shadow=sat(haze*1.83+bloom*.68)*smoothstep(.15,.83,incident);
        image=mix(image,source,shadow*.81);
        image+=reflected*bloom*(1.-incident)*.41;
        vec2 bevel=vec2(cover(px+vec2(1.,0.))-cover(px-vec2(1.,0.)),
                        cover(px+vec2(0.,1.))-cover(px-vec2(0.,1.)));
        float rim=dot(bevel,normalize(vec2(.001,-.43*sign(light.x-px.x))+vec2(.27,1.)));
        float shine=bell(px.x-time*112.+112.*223.-258.,132.);
        vec3 face=ink+vec3(.14,.14,.12)*rim+.16*shine;
        float contact=cover(px-vec2((px.x-960.)*.0018,2.1))*transmission;
        image=mix(image,vec3(.24,.37,.49),contact*.68*(1.-mask));
        image=mix(image,face,mask);
    }
    color=vec4(image,1.);
}
