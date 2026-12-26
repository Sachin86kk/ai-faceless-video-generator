#version 330
in vec2 uv;
uniform vec3 sky;
uniform vec3 horizon;
uniform vec2 shift;
uniform float aspect;
uniform bool skyOnly;
uniform sampler2D plate;
out vec4 color;
void main(){
    if(skyOnly){
        vec2 d=(uv-vec2(.76,.78))*vec2(aspect,1.);
        vec3 a=mix(horizon,sky,smoothstep(.29,1.03,uv.y));
        a+=.33*exp(-4.7*length(d))*vec3(1.,.71,.26);
        color=vec4(a,1.);
    }else{
        vec3 a=texture(plate,(uv-.5)*.955+.5+shift).rgb;
        color=vec4(a*(1.-.29*dot(uv-.5,uv-.5)),1.);
    }
}
