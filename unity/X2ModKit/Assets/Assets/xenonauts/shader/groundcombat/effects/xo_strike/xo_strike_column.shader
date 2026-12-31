// Standing column: ONE quad that always faces the camera and stands behind the middle of its tile, so whoever stands on the tile is drawn in front of it.
// Mesh: x -0.5..0.5, y 0..1. Height 1.45 m stays under the next floor (floors are 1.5 m apart).
Shader "XO/StrikeColumn" {
  Properties { _MainTex ("Texture", 2D) = "white" {} _Color ("Colour", Color) = (1,1,1,1) _Width ("Width m", Float) = 0.8 _Height ("Height m", Float) = 1.45 _Back ("Behind the middle m", Float) = 0.3 _Pulse ("Pulse depth", Range(0,1)) = 0.3 _Speed ("Pulses per second", Float) = 0.4 _Run ("Clock on", Float) = 1 _T ("Test time", Float) = 0 }
  SubShader { Tags { "Queue"="Transparent+10" "RenderType"="Transparent" "IgnoreProjector"="True" "DisableBatching"="True" }
    Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Off
    Pass { CGPROGRAM
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "UnityCG.cginc"
      sampler2D _MainTex; fixed4 _Color; float _Width, _Height, _Back, _Pulse, _Speed, _Run, _T;
      struct a { float4 v : POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
      struct f { float4 p : SV_POSITION; float2 uv : TEXCOORD0; float2 k : TEXCOORD1; UNITY_VERTEX_OUTPUT_STEREO };
      f vert (a i) { f o; UNITY_SETUP_INSTANCE_ID(i); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
        float3 w = mul(unity_ObjectToWorld, float4(0,0,0,1)).xyz; float3 fw = -UNITY_MATRIX_V[2].xyz; fw.y = 0; fw = normalize(fw); float3 rt = float3(fw.z, 0, -fw.x);
        w += rt * i.v.x * _Width + fw * _Back; w.y += i.v.y * _Height; o.p = mul(UNITY_MATRIX_VP, float4(w, 1)); o.uv = i.uv;
        float t = _Time.y * _Run + _T; o.k = float2(1 - _Pulse * (0.5 - 0.5 * cos(6.2831853 * t * _Speed)), t); return o; }
      fixed4 frag (f i) : SV_Target { fixed4 c = tex2D(_MainTex, i.uv); float d = frac(i.uv.y - i.k.y * 0.4) - 0.5; float band = exp(-d * d * 30); // one slow band climbs the column
        c.rgb = lerp(c.rgb, float3(0.86, 0.72, 1), band * 0.35); c.a *= i.k.x * (1 + band * 0.05); return c * _Color; }
      ENDCG } }
}
