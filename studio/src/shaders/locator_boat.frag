in vec3 local;
in vec2 coords;
out vec4 ink;
uniform sampler2D deck;
float band(float x,float w){return 1.-smoothstep(w-fwidth(x),w+fwidth(x),abs(x));}
void main(){
    if(local.y<0.)discard;
    vec2 p=coords;
    vec3 d=normalize(eye-local);
    vec3 n=normalize(vec3(p.x*.64,sqrt(max(.0,1.-p.x*p.x)),.15*p.y));
    vec2 t=vec2(.5+25.*(local.x-boat.x),.5-p.y*2032./4096.);
    vec3 material=texture(deck,t).rgb;
    float gloss=smoothstep(.29,.83,material.r);
    vec3 view=material*(.862-.28*n.x+.095*n.y);
    vec3 trim=vec3(.016,.026,.042);
    view=mix(view,trim,smoothstep(.87,.914,abs(p.x)));
    view=mix(view,vec3(.87,.883,.873),band(abs(p.x)-.81,.011));
    float edge=pow(1.-sat(dot(n,d)),3.);
    view+=vec3(.78,.581,.39)*edge*.42*gloss;
    view+=vec3(.78,.601,.354)*pow(sat(dot(normalize(sunset()+d),n)),32.)*(.09+.83*gloss);
    ink=vec4(view,1.);
}
