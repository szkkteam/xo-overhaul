// Projector material: writes the game's own "a unit is visible here" value (42, as xenonauts/DrawHidden/IncStencil) on fallen and living units.
// The projector ignores every layer but Corpse and Combatant, so a mark can tell a man from a cabbage. Draws no colour.
Shader "XO/StrikeBodies" {
  SubShader { Tags { "Queue"="Transparent-40" "RenderType"="Transparent" }
    Pass { ZWrite Off ColorMask 0 ZTest LEqual Offset -1,-1 Cull Off
      Stencil { Ref 42 Comp Always Pass Replace }
      CGPROGRAM
      #pragma vertex vert
      #pragma fragment frag
      #include "UnityCG.cginc"
      float4 vert (float4 v : POSITION) : SV_POSITION { return UnityObjectToClipPos(v); }
      fixed4 frag () : SV_Target { return 0; }
      ENDCG }
  }
}
