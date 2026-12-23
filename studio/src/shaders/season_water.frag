#version 330
// The draw order is sky, reversed camera, lake, real camera.
// Ice and refraction are sampled in lake coordinates and follow the dolly.
uniform sampler2D sky;
uniform sampler2D reflected;
uniform sampler2D foreground;
uniform sampler2D currents;
uniform sampler2D ice;
uniform sampler2D typeMask;
uniform vec3 camera;
uniform vec3 sun;
uniform float f;
uniform float horizon;
uniform float cold;
uniform float spring;
uniform float dusk;
in vec2 uv;
out vec4 frag;

const vec2 res=vec2(1920.,1080.);
float bell(float x,float r){return exp(-abs(x)/r);}
float sat(float x){return clamp(x,0.,1.);}
vec2 samplePt(vec2 p){return clamp(vec2(p.x/1920.,1.-p.y/1080.),.0,1.);}

// Inverse projection onto a freestanding line of type. Cast the same ray
// through the water with reversed elevation for the virtual image.
float distanceOf(float encoded){return .62/max(.001,encoded-.075);}
vec3 lettersAt(vec2 px,float flip) {
    vec2 ray=(px-vec2(960.,horizon))/1170.;
    const float slope=-.091;
    float z=(2.375-camera.z+slope*camera.x)/(1.-slope*ray.x);
    vec2 pos=vec2(camera.x+z*ray.x,(camera.y-z*ray.y)*flip);
    vec2 field=vec2(pos.x-.005,.302-pos.y)*643./res+.5;
    return vec3(clamp(field,.003,.997),z);
}

// Sample the white material in the light cast by the animated sky. The
// letter faces receive cooler bounced light from the frozen lake below.
vec3 typeLight(vec2 px,vec3 hit,vec3 mat) {
    vec2 q=hit.xy;
    float dx=px.x-sun.x;
    float warmth=bell(dx,359.);
    float edge=1.-mat.b;
    vec2 da=vec2(1.7,0.)/res;
    vec2 db=vec2(.0,1.7)/res;
    float du=texture(typeMask,q-da).b-texture(typeMask,q+da).b;
    float dv=texture(typeMask,q-db).b-texture(typeMask,q+db).b;
    vec3 n=normalize(vec3(du,dv,.49));
    vec3 l=normalize(vec3(sun.xy-px,255.));
    float high=sat(dot(n,l));
    float winter=cold*(1.-spring);
    float day=max(cold,spring)*(1.-dusk);
    float base=smoothstep(.43,.58,q.y);
    float dew=texture(ice,q*vec2(1.54,1.09)).r;
    vec3 tint=mix(vec3(1.,.945,.879),vec3(.85,.946,1.),day);
    vec3 bounce=mix(vec3(.94,.57,.425),vec3(.487,.8,.99),day);
    bounce=mix(bounce,vec3(.585,.865,.697),spring*(1.-dusk));
    vec3 face=mix(tint,bounce,base*.31);
    face+=vec3(.165,.102,-.043)*warmth*(1.-.64*day);
    face+=vec3(.092,.17,.23)*dew*winter;
    face+=vec3(.15,.12,.02)*warmth*day;
    face*=.957+.147*high-.141*edge;
    face+=edge*vec3(.31,.24,.135)*pow(high,3.);
    return face;
}
void main(){
    vec2 px=uv*res;
    float dy=px.y-horizon;
    float dx=px.x-sun.x;
    vec4 front=texture(foreground,vec2(uv.x,1.-uv.y));
    vec3 surface=texture(sky,vec2(uv.x,1.-uv.y)).rgb;
    if(dy>.0 && front.a<.01){
        float depth=sat(dy/423.);
        float z=1170.*camera.y/dy;
        vec2 plane=vec2((px.x-960.)*camera.y/dy+camera.x,z+camera.z);
        vec2 grain=texture(currents,vec2(uv.x+.003*f,dy/496.-.002*f)*.5).rg*2.-1.;
        vec2 chop=texture(currents,vec2(.037,.231)*plane+vec2(.006*f,.00155*f)).gr*2.-1.;
        vec2 wave=.63*grain+.51*chop;
        vec2 flow=wave*vec2(19.,69.)*depth;
        vec2 skyPt=vec2(px.x+flow.x,horizon-dy*(1.12+.91*depth)+flow.y);
        vec3 light=texture(sky,samplePt(skyPt)).rgb;
        vec4 cut=texture(reflected,samplePt(px+flow*.47));
        float day=max(cold,spring)*(1.-dusk);
        vec3 water=mix(light,cut.rgb,step(.01,cut.a))*(.62-.33*depth+.18*wave.x);
        water+=mix(vec3(.006,.009,.031),vec3(.008,.142,.19),day)*(.36+.77*depth);
        float leafing=spring*(1.-dusk);
        water+=vec3(.012,.091,.022)*leafing*(1.-.73*gl_FragCoord.y/1080.);
        // Long, intermittent beads of light climb out of the fading sun.
        float line=bell(dx+flow.y*.83,33.+149.*depth);
        float glint=smoothstep(.15,.83,grain.x+.66*chop.y);
        float shimmer=bell(dx,223.)*glint*.25+line*(.35+glint*3.2);
        vec3 sheen=mix(vec3(1.,.52,.185),vec3(1.,.857,.595),day);
        vec3 hot=vec3(.72,.76,1.);
        water+=mix(hot,sheen,smoothstep(298.5,303.,f))*shimmer
                    *(.12+.37*smoothstep(298.,305.,f)+.36*dusk);
        // Frost travels outwards from the reflection. The second rippled
        // wave is a true thaw, revealing the moving sky under the ice.
        if(f>307.9 && f<323.6){
            vec3 fissure=texture(ice,plane*vec2(.231,.489)+vec2(.537,.114)).rgb;
            float spread=length((px-vec2(846.,995.))*vec2(.00091,.0022));
            float cell=spread+.11*fissure.b+.042*fissure.r+.058*chop.x;
            float freeze=(f-308.1)*.233-cell;
            float melt=(f-317.4)*.249-cell*.82;
            float phase=min(freeze,-melt);
            float frost=smoothstep(-.013,.028,phase);
            vec3 ghost=texture(sky,samplePt(vec2(px.x,horizon-dy*1.76))).rgb;
            vec3 plate=mix(vec3(.016,.09,.19),vec3(.356,.761,.94),fissure.b);
            plate+=vec3(.35,.67,1.)*pow(fissure.r,2.);
            plate+=vec3(.72,.96,1.)*fissure.g*.64;
            plate+=.37*mix(ghost,cut.rgb,step(.01,cut.a));
            plate+=vec3(1.,.568,.34)*line*(.18+.71*fissure.g);
            water=mix(water,plate,frost);
            water+=mix(vec3(.57,.905,1.),vec3(.95,.86,.54),spring)
                    *bell(phase,.022)*(.58+.64*fissure.g);
        }
        vec3 mirror=lettersAt(vec2(px.x+flow.x*1.14,horizon+dy*1.23+flow.y*.91),-1.);
        vec3 label=texture(typeMask,mirror.xy).rgb;
        float gate=step(mirror.z,distanceOf(cut.a));
        float dry=1.-smoothstep(.0,.31,depth);
        float polish=(.164+.102*wave.x)*gate*(1.-dry);
        water+=mix(vec3(1.,.81,.68),vec3(.68,.84,.97),day)*label.r*polish;
        surface=water;
    }
    vec3 scene=mix(surface,front.rgb,step(.01,front.a));
    // Warm shafts in the fine spray above the mountains and in the mist.
    float behind=smoothstep(315.,328.,f);
    float lens=bell(dx,383.)*bell(px.y-sun.y,244.);
    scene+=vec3(.33,.145,.05)*lens*behind;
    vec3 hit=lettersAt(px,1.);
    vec3 material=texture(typeMask,hit.xy).rgb;
    float behindRidge=1.-smoothstep(-.008,.023,distanceOf(front.a)-hit.z);
    float waterline=smoothstep(-1.,14.,camera.y*1170./hit.z-dy);
    float visible=(1.-behindRidge)*waterline;
    vec2 uvBack=hit.xy+vec2(-.00245*tanh(dx/236.),-.0063);
    vec3 back=texture(typeMask,uvBack).rgb;
    float day=max(cold,spring)*(1.-dusk);
    scene*=1.-min(1.,material.g*1.13)*(.67+.212*day)*visible;
    vec3 edge=mix(vec3(.415,.167,.105),vec3(.13,.331,.478),day);
    scene=mix(scene,edge,back.r*visible*.711);
    if(material.r>.001) {
        vec3 face=typeLight(px,hit,material);
        scene=mix(scene,face,material.r*visible);
    }
    // Light scattered by air and snow in front of the word.
    float glow=bell(dx,141.)*bell(px.y-sun.y,264.);
    scene+=vec3(.164,.078,.018)*glow*material.g*(1.-.61*day);
    scene+=vec3(.047,.031,.009)*material.g*bell(dx,74.)*visible;
    frag=vec4(scene,1.);
}
