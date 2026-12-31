using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Boards;
using Common.Boards.System;
using Common.UI.Systems;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using Xenonauts.GroundCombat;
using Object = UnityEngine.Object;

namespace XoOverhaul.SquadMove
{
    // The planned tiles: a shape on the ground and the man's number from the portraits above it.
    //   he gets there in this turn   closed ring, the number alone       only part of the way   four corners, the number with an arrow: 7>
    //   the leader                   a second ring inside, the number dark on gold
    // Plain Unity objects, no entities: nothing of them can be saved, hit by a click or seen by the game. The number stands on a canvas under the mission's own,
    // so it always faces the player and night does not darken it. Made once per plan; each frame only the numbers are moved, and only if the camera did.
    internal sealed class SquadSigns
    {
        internal const string GROUND = "xo_sign_ground", NUMBER = "xo_sign_number", CANVAS = "xo_squadsigns";
        internal const string LATER = ">"; // narrow, so that neighbours do not cover each other from far
        private const int SORT = 10; // the mission's own is 20
        private const float LIFT = 0.05f, FULL = 46f, HEIGHT = 22f, FONT = 17f; // FULL = a tile this wide on the screen has the number in full size

        private static readonly Color32 Dark = new Color32(8, 10, 12, 235), There = new Color32(120, 255, 130, 255), Part = new Color32(255, 170, 40, 255), Gold = new Color32(255, 214, 70, 255);
        private static readonly Mesh[] Shapes = new Mesh[4];
        private static Material _paint, _letters;
        private static TMP_FontAsset _lettersOf;

        private sealed class Sign { public GameObject Ground; public RectTransform Number; public TextMeshProUGUI Text; public Vector3 At; public int Floor; public Vector2 Place; public float Size; }

        // After everything that moves the camera.
        [DefaultExecutionOrder(20000)]
        private sealed class Turner : MonoBehaviour { public Action Do; private void LateUpdate() => Do?.Invoke(); }

        private readonly World _world;
        private readonly Dictionary<Entity, Sign> _signs = new Dictionary<Entity, Sign>();
        private readonly GameObject _root;
        private readonly Canvas _canvas;
        private readonly TMP_FontAsset _font;
        private readonly Action<Exception> _fault;
        private Camera _camera;

        internal static bool Fail; // for the test of the fallback

        internal SquadSigns(World world, TMP_FontAsset font, Action<Exception> fault)
        {
            _world = world;
            _font = font;
            _fault = fault;
            _root = UnityUIStateSystem.CreateCanvas(world.Name, CANVAS, SORT);
            try
            {
                _canvas = _root.GetComponent<Canvas>();
                _canvas.pixelPerfect = false;
                Object.DestroyImmediate(_root.GetComponent<GraphicRaycaster>()); // the mouse goes through
                _root.AddComponent<Turner>().Do = Turn;
            }
            catch { Destroy(); throw; }
        }

        internal int Count => _signs.Count;
        internal string TextOf(Entity man) => _signs.TryGetValue(man, out var s) ? s.Text.text : null;

        internal void Put(Entity man, Address tile, bool reached, bool leader)
        {
            if (Fail) throw new InvalidOperationException("test: no signs");
            Take(man);
            var sign = new Sign { At = tile.position + _world.GetSystem<BoardSystem>().Board.GetTotalMaxOffsetVector3(tile) + Vector3.up * LIFT, Floor = tile.floor };
            _signs[man] = sign;
            float width = (new Address(tile.floor, tile.i + 2, tile.j, tile.boardParam).position - tile.position).magnitude; // two slots further is the next tile
            sign.Ground = new GameObject(GROUND, typeof(MeshFilter), typeof(MeshRenderer));
            sign.Ground.transform.position = sign.At;
            sign.Ground.transform.localScale = Vector3.one * width;
            sign.Ground.GetComponent<MeshFilter>().sharedMesh = Shape(reached, leader);
            var look = sign.Ground.GetComponent<MeshRenderer>();
            look.sharedMaterial = Paint();
            look.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            look.receiveShadows = false;

            string text = (man.HasStrikeTeamHotKey() ? man.StrikeTeamHotKey().ToDisplayString() : "?") + (reached ? "" : LATER);
            Color32 edge = leader ? Gold : reached ? There : Part;
            sign.Number = Box(NUMBER, _root.transform, edge);
            sign.Number.sizeDelta = new Vector2(12 + 10 * text.Count(char.IsDigit) + (reached ? 0 : 9), HEIGHT);
            if (!leader)
            {
                var inside = Box("inside", sign.Number, Dark);
                inside.anchorMin = Vector2.zero; inside.anchorMax = Vector2.one;
                inside.offsetMin = Vector2.one * 2; inside.offsetMax = Vector2.one * -2;
            }
            var write = new GameObject("text", typeof(RectTransform)) { layer = _root.layer };
            write.transform.SetParent(sign.Number, false);
            sign.Text = write.AddComponent<TextMeshProUGUI>();
            if (_font != null) sign.Text.font = _font;
            sign.Text.fontSize = FONT;
            if (leader) sign.Text.fontSharedMaterial = Plain(sign.Text.font);
            else sign.Text.fontStyle = FontStyles.Bold;
            sign.Text.color = leader ? Dark : new Color32(255, 255, 255, 255);
            sign.Text.enableWordWrapping = false;
            sign.Text.raycastTarget = false;
            sign.Text.alignment = TextAlignmentOptions.Center;
            sign.Text.text = text;
            var all = sign.Text.rectTransform;
            all.anchorMin = Vector2.zero; all.anchorMax = Vector2.one;
            all.offsetMin = all.offsetMax = Vector2.zero;
            sign.Size = -1;
            Move(sign, Top());
        }

        internal void Take(Entity man)
        {
            if (!_signs.TryGetValue(man, out var sign)) return;
            _signs.Remove(man);
            Drop(sign);
        }

        internal void Clear()
        {
            foreach (var sign in _signs.Values) Drop(sign);
            _signs.Clear();
        }

        internal void Destroy()
        {
            Clear();
            if (_root != null) Object.Destroy(_root);
        }

        // Gone at once, not only at the end of the frame.
        private static void Drop(Sign sign)
        {
            if (sign.Ground != null) { sign.Ground.SetActive(false); Object.Destroy(sign.Ground); }
            if (sign.Number != null) { sign.Number.gameObject.SetActive(false); Object.Destroy(sign.Number.gameObject); }
        }

        private void Turn()
        {
            if (_signs.Count == 0) return;
            try
            {
                int top = Top();
                foreach (var sign in _signs.Values) Move(sign, top);
            }
            catch (Exception e) { _fault(e); }
        }

        // A storey the player has cut away shows no signs either.
        private int Top()
        {
            Entity board = _world.FindTagged<BoardTag>();
            return board != null && board.HasUpperVisibleFloor() ? board.UpperVisibleFloor().value : int.MaxValue;
        }

        private void Move(Sign sign, int top)
        {
            if (_camera == null || !_camera.isActiveAndEnabled) _camera = _world.GetSystem<GroundCombatCameraSystem>().ActiveUnityCamera;
            if (_camera == null) return;
            bool shown = sign.Floor <= top;
            if (sign.Ground.activeSelf != shown) sign.Ground.SetActive(shown);
            Vector3 at = _camera.WorldToScreenPoint(sign.At);
            shown &= at.z > 0;
            if (sign.Number.gameObject.activeSelf != shown) sign.Number.gameObject.SetActive(shown);
            if (!shown || !RectTransformUtility.ScreenPointToLocalPointInRectangle((RectTransform)_root.transform, at, _canvas.worldCamera, out Vector2 place)) return;
            Vector2 beside = _camera.WorldToScreenPoint(sign.At + _camera.transform.right * sign.Ground.transform.localScale.x);
            float size = Mathf.Clamp((beside - (Vector2)at).magnitude / _canvas.scaleFactor / FULL, 0.68f, 1.2f);
            if ((place - sign.Place).sqrMagnitude < 0.05f && Mathf.Abs(size - sign.Size) < 0.01f) return;
            sign.Place = place;
            sign.Size = size;
            sign.Number.localPosition = place;
            sign.Number.localScale = new Vector3(size, size, 1);
        }

        private static RectTransform Box(string name, Transform parent, Color32 colour)
        {
            var box = new GameObject(name, typeof(RectTransform), typeof(Image)) { layer = parent.gameObject.layer };
            box.transform.SetParent(parent, false);
            var image = box.GetComponent<Image>();
            image.color = colour;
            image.raycastTarget = false;
            return (RectTransform)box.transform;
        }

        // The game's letters have a dark edge. Dark letters would run together with it: 16 looked like 18.
        private static Material Plain(TMP_FontAsset font)
        {
            if (_letters != null && _lettersOf == font) return _letters;
            if (_letters != null) Object.Destroy(_letters);
            _lettersOf = font;
            _letters = new Material(font.material) { name = "xo_sign_text", hideFlags = HideFlags.DontUnloadUnusedAsset };
            _letters.DisableKeyword("OUTLINE_ON");
            _letters.DisableKeyword("UNDERLAY_ON");
            if (_letters.HasProperty("_OutlineWidth")) _letters.SetFloat("_OutlineWidth", 0);
            return _letters;
        }

        // Not lit, and it takes the colours of the mesh.
        private static Material Paint()
        {
            if (_paint != null) return _paint;
            var shader = Shader.Find("Sprites/Default") ?? throw new InvalidOperationException("no shader Sprites/Default");
            return _paint = new Material(shader) { name = "xo_sign", hideFlags = HideFlags.DontUnloadUnusedAsset };
        }

        // A tile has the width 1. The dark edge comes first, so the bright line lies on it: seen on snow as well as on earth.
        private static Mesh Shape(bool reached, bool leader)
        {
            int n = (reached ? 0 : 1) + (leader ? 2 : 0);
            if (Shapes[n] != null) return Shapes[n];
            var points = new List<Vector3>();
            var colours = new List<Color32>();
            var corners = new List<int>();
            void Quad(float x0, float z0, float x1, float z1, Color32 colour)
            {
                int at = points.Count;
                points.AddRange(new[] { new Vector3(x0, 0, z0), new Vector3(x0, 0, z1), new Vector3(x1, 0, z1), new Vector3(x1, 0, z0) });
                colours.AddRange(new[] { colour, colour, colour, colour });
                corners.AddRange(new[] { at, at + 1, at + 2, at, at + 2, at + 3 });
            }
            // From half to half - thick; length = how much of each side counted from the corners, 1 = closed.
            void Ring(float half, float thick, float length, Color32 colour)
            {
                float side = half * length;
                foreach (int sx in new[] { -1, 1 })
                    foreach (int sz in new[] { -1, 1 })
                    {
                        Quad(sx * half, sz * half, sx * (half - side), sz * (half - thick), colour);
                        Quad(sx * half, sz * (half - thick), sx * (half - thick), sz * (half - side), colour);
                    }
            }
            Color32 line = leader ? Gold : reached ? There : Part;
            float open = reached ? 1f : 0.45f;
            Ring(0.48f, 0.15f, open, Dark);
            Ring(0.45f, 0.09f, reached ? 1f : 0.42f, line);
            if (leader)
            {
                Ring(0.29f, 0.12f, open, Dark);
                Ring(0.265f, 0.07f, reached ? 1f : 0.4f, line);
            }
            var mesh = new Mesh { name = "xo_sign", hideFlags = HideFlags.DontUnloadUnusedAsset };
            mesh.SetVertices(points);
            mesh.SetColors(colours);
            mesh.SetTriangles(corners, 0);
            mesh.RecalculateBounds();
            return Shapes[n] = mesh;
        }

        // For the tests: what is really in the scene, whoever holds it.
        internal static int InScene(string what) => Object.FindObjectsOfType<Transform>(true).Count(t => what == "canvas" ? t.name.Contains(CANVAS) : t.name == (what == "ground" ? GROUND : what == "number" ? NUMBER : what == "bar" ? "xo_squad" : throw new ArgumentException("ground, number, canvas or bar")) && t.gameObject.activeInHierarchy);
    }
}
