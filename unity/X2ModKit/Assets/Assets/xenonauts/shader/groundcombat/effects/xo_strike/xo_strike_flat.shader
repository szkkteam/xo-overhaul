// Flat ground mark, real alpha blending (keeps its colour on snow). Slow pulse of brightness and fill; no script.
// Second pass: the mark also shows through LOW plants (crops, grass). The game's own path tiles do that with a ZTest Greater material that shines through
// everything; here the camera's depth texture (AboveShroudFilter switches it on) tells low plants from walls, covers, vehicles and units, which keep hiding the mark.
Shader "XO/StrikeFlat" {
  Properties { _MainTex ("Texture", 2D) = "white" {} _Color ("Colour", Color) = (1,1,1,1) _Pulse ("Pulse depth", Range(0,1)) = 0 _Speed ("Pulses per second", Float) = 0.4 _Run ("Clock on", Float) = 1 _T ("Test time", Float) = 0
    _Low ("Plants up to this height (m) do not hide the mark", Float) = 0.38 _Through ("Strength through plants", Range(0,1)) = 0.6 _Body ("Strength over a fallen body", Range(0,1)) = 0.12
    _Fog ("Lighter in the fog of war", Range(0,1)) = 0 }
  CGINCLUDE
    #pragma target 3.0
    #pragma multi_compile_instancing
    #include "UnityCG.cginc"
    sampler2D _MainTex; fixed4 _Color; float _Pulse, _Speed, _Run, _T, _Low, _Through, _Body, _Fog; sampler2D _GCShroudFowLight; UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
    struct a { float4 v : POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
    struct f { float4 p : SV_POSITION; float2 uv : TEXCOORD0; float k : TEXCOORD1; float3 w : TEXCOORD2; float4 s : TEXCOORD3; UNITY_VERTEX_OUTPUT_STEREO };
    f vert (a i) { f o; UNITY_SETUP_INSTANCE_ID(i); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o); o.p = UnityObjectToClipPos(i.v); o.w = mul(unity_ObjectToWorld, i.v).xyz; o.s = ComputeScreenPos(o.p); o.uv = i.uv; float t = _Time.y * _Run + _T; o.k = 1 - _Pulse * (0.5 - 0.5 * cos(6.2831853 * t * _Speed)); return o; }
    fixed4 mark (f i) { fixed4 c = tex2D(_MainTex, i.uv) * _Color; c.rgb *= i.k; c.a *= lerp(1, i.k, 0.5);
      // the game darkens the finished picture to 37 % in the fog; its last screen map (green = fogged) says where, and the bright part answers with a lighter tone
      UNITY_BRANCH if (_Fog > 0) { float g = tex2Dlod(_GCShroudFowLight, float4(i.s.xy / i.s.w, 0, 0)).g * _Fog; float b = smoothstep(.25, .6, c.r); c.rgb = lerp(c.rgb, fixed3(1, .86, .36), g * b); c.a = saturate(c.a * (1 + .25 * g)); }
      return c; }
    float eye (float3 w) { return -mul(UNITY_MATRIX_V, float4(w, 1)).z; }
    // distance of the visible surface at the screen point of w
    float scene (float3 w) { float4 s = ComputeScreenPos(mul(UNITY_MATRIX_VP, float4(w, 1))); float r = SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(s.xy / s.w, 0, 0));
      #if defined(UNITY_REVERSED_Z)
      float q = 1 - r;
      #else
      float q = r;
      #endif
      return lerp(LinearEyeDepth(r), lerp(_ProjectionParams.y, _ProjectionParams.z, q), unity_OrthoParams.w); }
    fixed4 fragOpen (f i) : SV_Target { return mark(i); }
    fixed4 covered (f i, float k) {
      float d = eye(i.w) - scene(i.w); clip(d - 0.01);                                     // nothing known in front: stay hidden
      float3 q = i.w + UNITY_MATRIX_V[2].xyz * d;                                          // the point that covers the mark (orthographic camera)
      clip(_Low - (q.y - i.w.y));                                                          // too high above the ground
      float3 u = float3(q.x, i.w.y + _Low + .04, q.z); clip(scene(u) - eye(u) - .10);      // it goes on upwards: wall, cover, barrel
      u.y = i.w.y + .72; clip(scene(u) - eye(u) - .45);                                    // something taller stands right behind it: legs over a boot
      fixed4 c = mark(i); c.a *= k; return c; }
    fixed4 fragPlants (f i) : SV_Target { return covered(i, _Through); }
    fixed4 fragBody (f i) : SV_Target { return covered(i, _Body); }
  ENDCG
  SubShader { Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" }
    Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Off Offset -1,-1
    Pass { ZTest LEqual
      CGPROGRAM
      #pragma vertex vert
      #pragma fragment fragOpen
      ENDCG }
    Pass { ZTest Greater Stencil { Ref 42 Comp NotEqual }
      CGPROGRAM
      #pragma vertex vert
      #pragma fragment fragPlants
      ENDCG }
    Pass { ZTest Greater Stencil { Ref 42 Comp Equal }                              // XO/StrikeBodies marks the bodies
      CGPROGRAM
      #pragma vertex vert
      #pragma fragment fragBody
      ENDCG }
  }
}
