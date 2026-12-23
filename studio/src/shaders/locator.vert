in vec3 position;
in vec2 param;
uniform bool isBoat;
out vec3 local;
out vec2 coords;
void main(){
    local=position+(isBoat?boat:vec3(0.));
    coords=param;
    vec3 d=local*vec3(1.,mirror,1.)-eye;
    float z=dot(d,look);
    gl_Position=vec4(fl*dot(d,right)/960.,fl*dot(d,up)/540.,z-.003,z);
}
