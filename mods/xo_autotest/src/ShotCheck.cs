using System;
using System.IO;
using Artitas;
using UnityEngine;

namespace XoAutoTest
{
    /// <summary>Screenshots for test runs, with a look at the pixels: a run must not pass while the player would see nothing.
    /// Call Grab/Save only after WaitForEndOfFrame.</summary>
    public static class ShotCheck
    {
        private static Color32[] _px; private static int _w, _h; private static ulong _lastHash; private static string _lastName;
        private static readonly System.Collections.Generic.Dictionary<ulong, string> _seen = new System.Collections.Generic.Dictionary<ulong, string>();
        internal static void Reset() => _seen.Clear();

        public static void Grab()
        {
            var t = ScreenCapture.CaptureScreenshotAsTexture();
            try { _px = t.GetPixels32(); _w = t.width; _h = t.height; } finally { UnityEngine.Object.Destroy(t); }
        }

        /// <summary>Returns the name of an earlier shot of this script that shows exactly the same, or null.</summary>
        internal static string Save(string path, string name)
        {
            var t = ScreenCapture.CaptureScreenshotAsTexture();
            try { _px = t.GetPixels32(); _w = t.width; _h = t.height;
                // without alpha: a black but transparent view would look white in an image viewer
                for (int i = 0; i < _px.Length; i++) _px[i].a = 255;
                t.SetPixels32(_px); File.WriteAllBytes(path, t.EncodeToPNG()); } finally { UnityEngine.Object.Destroy(t); }
            // the middle of the picture, without the HUD bars at the top and bottom
            Stats(0.03f, 0.97f, 0.20f, 0.86f, out float mean, out float dev, out float same);
            string s = "shot " + name + ": brightness " + mean.ToString("0.000") + ", variation " + dev.ToString("0.000") + ", one colour " + (same * 100).ToString("0") + "%";
            if (mean < 0.01f || dev < 0.01f || same > 0.97f) L.Warn("TEST", s + " -> almost EMPTY picture"); else L.Info("TEST", s);
            ulong h = 14695981039346656037UL;
            for (int i = 0; i < _px.Length; i += 7) { var c = _px[i]; h = (h ^ (uint)(c.r | c.g << 8 | c.b << 16)) * 1099511628211UL; }
            if (h == _lastHash) L.Warn("TEST", "shot " + name + " is IDENTICAL to " + _lastName);
            _lastHash = h; _lastName = name;
            _seen.TryGetValue(h, out string twin); if (twin == null && !name.StartsWith("fail_")) _seen[h] = name;
            return twin;
        }

        /// <summary>Why a player cannot read this text in the frame of the last Grab, or null when he can.</summary>
        internal static string TextHidden(TMPro.TMP_Text t)
        {
            if (_px == null) throw new UsageException("no frame grabbed (use it through assert in a script)");
            Canvas.ForceUpdateCanvases(); t.ForceMeshUpdate();
            float alpha = t.color.a * t.canvasRenderer.GetAlpha(); foreach (var g in t.GetComponentsInParent<CanvasGroup>()) alpha *= g.alpha;
            if (alpha < 0.2f || t.canvasRenderer.cull) return "the text is transparent or masked away";
            if (t.isTextTruncated || t.preferredHeight > t.rectTransform.rect.height + 1) return "the text is cut: needs " + t.preferredHeight.ToString("0") + ", has " + t.rectTransform.rect.height.ToString("0");
            Rect r = OnScreen(t.rectTransform, t.canvas), w = new Rect(0, 0, Screen.width, Screen.height);
            foreach (var m in t.GetComponentsInParent<UnityEngine.UI.ScrollRect>()) { var v = OnScreen(m.viewport != null ? m.viewport : (RectTransform)m.transform, t.canvas); w = Rect.MinMaxRect(Math.Max(w.xMin, v.xMin), Math.Max(w.yMin, v.yMin), Math.Min(w.xMax, v.xMax), Math.Min(w.yMax, v.yMax)); }
            if (r.width < 5 || r.height < 5) return "the text has no room at all";
            if (r.xMin < w.xMin - 2 || r.yMin < w.yMin - 2 || r.xMax > w.xMax + 2 || r.yMax > w.yMax + 2) return "the text reaches out of the visible part: it is at " + r + ", visible is " + w;
            Stats(r.xMin / Screen.width, r.xMax / Screen.width, r.yMin / Screen.height, r.yMax / Screen.height, out float mean, out float dev, out float same);
            L.Info("TEST", "text at " + r + " of " + Screen.width + " x " + Screen.height + ": brightness " + mean.ToString("0.000") + ", variation " + dev.ToString("0.000") + ", one colour " + (same * 100).ToString("0") + "%");
            return dev < 0.03f ? "no letters in the picture where the text should stand" : null;
        }
        private static Color32[] _before;
        /// <summary>The frame of the last Grab is the picture without the thing that is about to be shown.</summary>
        internal static void KeepBefore() => _before = _px;
        /// <summary>Letters over a map look like a map: is the picture behind this text another one than before? null = yes.</summary>
        internal static string Unchanged(TMPro.TMP_Text t)
        {
            if (_before == null || _before.Length != _px.Length) throw new UsageException("no picture from before (cmd tip as a step of a script takes it)");
            Rect r = OnScreen(t.rectTransform, t.canvas); int n = 0, other = 0;
            for (int y = Math.Max(0, (int)r.yMin); y < Math.Min(_h, r.yMax); y += 2)
                for (int x = Math.Max(0, (int)r.xMin); x < Math.Min(_w, r.xMax); x += 2)
                {
                    Color32 a = _px[y * _w + x], b = _before[y * _w + x]; n++;
                    if (Math.Abs(a.r - b.r) + Math.Abs(a.g - b.g) + Math.Abs(a.b - b.b) > 30) other++;
                }
            float share = n == 0 ? 0 : other / (float)n; L.Info("TEST", "changed since before: " + (share * 100).ToString("0") + "% of " + n + " points");
            return share < 0.5f ? "the picture there is still the one from before, only " + (share * 100).ToString("0") + "% of it changed" : null;
        }
        private static Rect OnScreen(RectTransform t, Canvas on)
        {
            var root = on.rootCanvas; Camera cam = root.renderMode == RenderMode.ScreenSpaceOverlay ? null : root.worldCamera; var c = new Vector3[4]; t.GetWorldCorners(c);
            Vector2 a = RectTransformUtility.WorldToScreenPoint(cam, c[0]), b = RectTransformUtility.WorldToScreenPoint(cam, c[2]); return Rect.MinMaxRect(Math.Min(a.x, b.x), Math.Min(a.y, b.y), Math.Max(a.x, b.x), Math.Max(a.y, b.y));
        }

        /// <summary>Region in screen fractions, y from the bottom. same = share of samples in the most common colour.</summary>
        private static void Stats(float x0, float x1, float y0, float y1, out float mean, out float dev, out float same)
        {
            int ax = Mathf.Clamp((int)(x0 * _w), 0, _w - 1), bx = Mathf.Clamp((int)(x1 * _w), 1, _w), ay = Mathf.Clamp((int)(y0 * _h), 0, _h - 1), by = Mathf.Clamp((int)(y1 * _h), 1, _h);
            int sx = Math.Max(1, (bx - ax) / 160), sy = Math.Max(1, (by - ay) / 90), n = 0, best = 0; double sum = 0, sq = 0;
            var bins = new int[4096];
            for (int y = ay; y < by; y += sy)
                for (int x = ax; x < bx; x += sx)
                {
                    var c = _px[y * _w + x]; float v = (c.r * 0.3f + c.g * 0.59f + c.b * 0.11f) / 255f;
                    sum += v; sq += v * v; n++;
                    best = Math.Max(best, ++bins[(c.r >> 4) << 8 | (c.g >> 4) << 4 | c.b >> 4]);
                }
            n = Math.Max(1, n); mean = (float)(sum / n); dev = (float)Math.Sqrt(Math.Max(0, sq / n - (sum / n) * (sum / n))); same = best / (float)n;
        }

        /// <summary>Change one value of the full-screen brightness/gamma effect on every game camera, for tests.</summary>
        internal static int SetEffect(string field, float v)
        {
            int n = 0;
            foreach (var c in UnityEngine.Object.FindObjectsOfType<Xenonauts.Common.Camera.XenonautsCamera>())
            {
                object fx = HarmonyLib.AccessTools.Field(c.GetType(), "_brightnessContrastGamma").GetValue(c);
                var f = fx == null ? null : HarmonyLib.AccessTools.Field(fx.GetType(), field);
                if (f == null) continue;
                f.SetValue(fx, v); n++;
            }
            return n;
        }

        /// <summary>Everything that decides whether the 3D scene reaches the screen.</summary>
        internal static void DumpView()
        {
            foreach (var c in UnityEngine.Object.FindObjectsOfType<UnityEngine.Camera>())
            {
                string fx = "";
                foreach (var b in c.GetComponents<MonoBehaviour>()) if (b != null) fx += " " + b.GetType().Name + (b.enabled ? "" : "(off)");
                var x = c.GetComponentInChildren<Xenonauts.Common.Camera.XenonautsCamera>();
                object g = x == null ? null : HarmonyLib.AccessTools.Field(x.GetType(), "_brightnessContrastGamma").GetValue(x);
                if (g != null) foreach (var n in new[] { "brightness", "contrast", "gamma", "redCoeff", "greenCoeff", "blueCoeff" }) fx += " " + n + "=" + HarmonyLib.AccessTools.Field(g.GetType(), n)?.GetValue(g);
                L.Info("VIEW", "camera " + c.name + " enabled=" + c.enabled + " depth=" + c.depth + " mask=" + c.cullingMask.ToString("X") + " clear=" + c.clearFlags + " target=" + (c.targetTexture == null ? "screen" : c.targetTexture.name)
                    + " pos=" + c.transform.position + " near=" + c.nearClipPlane + " far=" + c.farClipPlane + " size=" + c.orthographicSize + fx);
            }
            for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++) { var s = UnityEngine.SceneManagement.SceneManager.GetSceneAt(i); L.Info("VIEW", "scene " + s.name + " loaded=" + s.isLoaded); }
            var lights = UnityEngine.Object.FindObjectsOfType<Light>(); int on = 0; foreach (var l in lights) if (l.isActiveAndEnabled) on++;
            L.Info("VIEW", "lights " + on + "/" + lights.Length + " ambient=" + RenderSettings.ambientLight + " mode=" + RenderSettings.ambientMode + " quality=" + QualitySettings.GetQualityLevel() + " screen=" + Screen.width + "x" + Screen.height + " focused=" + Application.isFocused);
            foreach (var cv in UnityEngine.Object.FindObjectsOfType<Canvas>())
                if (cv.isRootCanvas && cv.isActiveAndEnabled) L.Info("VIEW", "canvas " + cv.name + " mode=" + cv.renderMode + " order=" + cv.sortingOrder);
        }

        internal static bool UnitVisible(Entity unit)
        {
            if (_px == null) throw new UsageException("no frame grabbed (use it through assert in a script)");
            var cam = Tac.MapCamera(); if (cam == null) throw new UsageException("no camera");
            Vector3 v = cam.WorldToViewportPoint(Closeup.Unit == unit ? Closeup.Pivot : unit.Address().value.position);
            bool on = v.z > 0 && v.x > 0.02f && v.x < 0.98f && v.y > 0.02f && v.y < 0.98f;
            float mean = 0, dev = 0, same = 1;
            if (on) Stats(v.x - 0.05f, v.x + 0.05f, v.y - 0.05f, v.y + 0.12f, out mean, out dev, out same);
            L.Info("TEST", Tac.Describe(unit) + " at screen " + v.x.ToString("0.00") + "," + v.y.ToString("0.00") + " brightness " + mean.ToString("0.000") + " variation " + dev.ToString("0.000"));
            if (!on) { Commands.Reason = "he is outside the picture"; return false; }
            bool drawn = Body(unit, out string body, out bool exists);
            Entity by = unit.Controller()?.Value.IsMemberOfLocalPlayers() == true ? unit : Tac.Watcher(unit);
            string state = unit.HasSightingState() ? unit.SightingState().value.ToString() : "none";
            L.Info("TEST", Tac.Describe(unit) + (by == null ? " is seen by NOBODY of ours" : by == unit ? " is ours" : " is seen by " + Tac.Describe(by)) + ", model state " + state + ", " + body);
            if (!exists) Commands.Reason = "NO BODY: the unit has no body model at all, " + body;
            else if (by == null) Commands.Reason = "none of our side sees him (fog of war), so the picture proves nothing: cmd face <soldier> <him> first";
            else if (!drawn) Commands.Reason = "BODY MISSING: he is seen (model state " + state + "), but no body is drawn, " + body;
            else if (mean <= 0.01f || dev <= 0.01f) Commands.Reason = "the picture is black or flat there";
            return Commands.Reason == null;
        }

        /// <summary>His own meshes, without what he holds, the drop shadow and flat rings. exists = there is one, whatever the fog says; result = one is drawn by a camera.</summary>
        internal static bool Body(Entity unit, out string say, out bool exists)
        {
            exists = false; var go = unit.HasGameObject() ? unit.GameObject().value : null;
            if (go == null) { say = "no game object"; return false; }
            var skip = new System.Collections.Generic.List<Transform>();
            Entity item = unit.HasActiveItem() ? unit.ActiveItem().Value : null;
            if (item != null && item.HasGameObject() && item.GameObject().value != null) skip.Add(item.GameObject().value.transform);
            var data = go.GetComponent<Xenonauts.GroundCombat.Scripts.AActorDataBehaviour>();
            if (data != null) foreach (var x in new[] { data.leftPalm, data.rightPalm, data.DropShadow }) if (x != null && x != go) skip.Add(x.transform);
            int have = 0, drawn = 0; var note = new System.Text.StringBuilder();
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                if (!(r is SkinnedMeshRenderer) && !(r is MeshRenderer)) continue;
                var mesh = r is SkinnedMeshRenderer s ? s.sharedMesh : r.GetComponent<MeshFilter>()?.sharedMesh;
                if (mesh == null || mesh.vertexCount == 0 || !r.gameObject.activeInHierarchy || r.bounds.size.y < 0.15f || skip.Exists(t => r.transform.IsChildOf(t))) continue;
                have++; bool ok = r.enabled && !r.forceRenderingOff && r.isVisible; if (ok) drawn++;
                if (have <= 6) note.Append(have > 1 ? ", " : "").Append(r.name).Append(ok ? " drawn" : !r.enabled ? " off" : r.forceRenderingOff ? " forced off" : " in no camera").Append(" h=").Append(r.bounds.size.y.ToString("0.00"));
            }
            exists = have > 0;
            say = go.name + ": " + drawn + " of " + have + " body mesh(es) drawn" + (have > 0 ? " (" + note + (have > 6 ? ", ..." : "") + ")" : "");
            return drawn > 0;
        }
    }
}
