#version 330
// Paint the existing twin-pass lake mesh from Gemini with moving sunlight.
// Distant peaks take the colour of the air, nearby slopes hold the frost.
uniform sampler2D weather;
uniform vec3 camera;
uniform vec3 sun;
uniform float f;
uniform float cold;
uniform float spring;
uniform float dusk;
uniform float horizon;
in vec3 local;
in vec3 n;
in float detail;
out vec4 ink;

float sat(float x){return clamp(x,0.,1.);}
float bell(float x,float r){return exp(-abs(x)/r);}
vec3 field(vec3 morning,vec3 winter,vec3 vernal,vec3 sunset){
    return mix(mix(mix(morning,winter,cold),vernal,spring),sunset,dusk);
}
void main(){
    if(local.y<0.) discard;
    vec3 v=local-camera;
    vec2 projected=vec2(960.,horizon)+1170.*v.xy*vec2(1.,-1.)/v.z;
    vec3 from=normalize(vec3((sun.x-960.)/1170.,(horizon-sun.y)/1170.,1.));
    vec3 normal=normalize(n);
    vec2 st=(local.xy*vec2(.091,.141)+local.z*vec2(.067,.097));
    vec3 tex=texture(weather,st).rgb;
    vec3 inc=texture(weather,st*3.13+tex.bg*.019).rgb;
    float spot=dot(tex,vec3(.48,.28,.24));
    float diffuse=max(.0,dot(normal,from));
    float rim=1.-clamp(-dot(normal,normalize(v)),0.,1.);
    float speck=.46*inc.b+.54*tex.b;
    float altitude=local.y/local.z+.046*detail+.071*(spot-.5);
    float day=max(cold,spring)*(1.-dusk);
    float soft=cold*(1.-spring);
    float snow=smoothstep(.063-.26*soft,.199-.25*soft,altitude);
    snow*=smoothstep(.24-.47*soft,.63-.39*soft,normal.y+detail*.136+.54*(speck-.5));
    float leafing=spring*(1.-dusk);
    snow*=1.-.84*leafing*(1.-smoothstep(.072,.289,altitude));
    float forest=(1.-smoothstep(.041,.147+.039*leafing,altitude+.04*(tex.g-.5)))
                *sat(.9+normal.y*2.)*smoothstep(.001,.066,local.y);
    float ao=.68+.106*detail+.39*(tex.r-.5)+.22*(inc.r-.5);
    float trees=.51+.54*spot+.42*(inc.g-.5);
    vec3 granite=field(vec3(.061,.053,.124),vec3(.137,.209,.321),
                       vec3(.079,.28,.181),vec3(.052,.031,.088));
    vec3 needles=field(vec3(.207,.072,.054),vec3(.225,.318,.424),
                       vec3(.076,.444,.157),vec3(.102,.034,.033));
    vec3 ice=field(vec3(.313,.242,.427),vec3(.557,.742,.907),
                   vec3(.505,.66,.666),vec3(.27,.094,.212));
    vec3 bounce=field(vec3(.961,.481,.173),vec3(.725,.847,.983),
                      vec3(1.,.86,.525),vec3(.965,.264,.063));
    vec3 ground=mix(granite,needles*trees,forest);
    ground=mix(ground,ice,snow);
    ground*=max(.15,ao)*(.68+.57*normal.y)*(.74+.43*spot);
    ground+=bounce*(.14+.79*snow+.39*forest)*(diffuse+.27*rim*rim)*ao;
    float d=local.z;
    float depth=smoothstep(.92,9.3,d);
    float behind=bell(projected.x-sun.x,456.);
    float ray=behind*bell(projected.y-sun.y,264.);
    vec3 fog=field(vec3(.632,.269,.279),vec3(.507,.686,.864),
                   vec3(.292,.673,.478),vec3(.725,.177,.127));
    float rays=.76+.65*max(.0,dot(normal,from))+.16*spot;
    fog+=bounce*behind*(.64+.44*day)*rays;
    vec3 light=mix(ground,fog,sat(depth*(.65+.175*ray)));
    light+=bounce*(.028+.17*depth)*pow(behind,2.);
    light+=bounce*pow(ray,2.)*(.25+.29*dusk);
    // A shadow gap between overlapping ridges keeps the lettering readable.
    light*=1.-.31*bell(projected.y-621.,123.);
    light+=vec3(.085,.14,.006)*leafing*forest*spot;
    // Use the night treatment at the catch, before dawn reaches each peak.
    if(f<304.){
        vec3 lamp=normalize(vec3(-1.05,2.77,4.35)-local);
        float h=local.y/d;
        float frost=smoothstep(.11,.34,h+.066*detail)*smoothstep(.26,.65,normal.y+detail*.29);
        float lit=max(0.,dot(normal,lamp));
        float haze=smoothstep(1.3,9.3,d);
        vec3 base=mix(vec3(.021,.026,.057),vec3(.39,.54,.79),frost);
        vec3 night=base*clamp(.65+.13*detail+h,.3,1.)*(.12+lit*.55)*1.083;
        night+=vec3(.093,.157,.29)*(.19+.63*lit)*1.083*(.16+frost*.84);
        vec3 mist=mix(vec3(.19,.28,.65),vec3(.94,.38,.72),haze*.62);
        night=mix(night,mist*1.21,.56*haze);
        float gate=f-298.-length((projected-vec2(717.,278.))*vec2(.73,1.))*.00277;
        light=mix(night,light,smoothstep(-.14,1.98,gate));
    }
    float lamps=fract(78.231*sin(dot(floor(local.xz*vec2(184.,125.)),vec2(74.888,32.4))));
    float road=exp(-abs(local.y-.013)*119.)*smoothstep(.961,.998,lamps)*smoothstep(1.,3.,d);
    light+=vec3(1.,.53,.20)*road*(.78+detail*.17)*(1.-day);
    ink=vec4(light,.075+.62*gl_FragCoord.w);
}
