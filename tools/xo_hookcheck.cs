using System; using System.Collections; using System.Collections.Generic; using System.IO; using System.Linq; using System.Reflection; using System.Runtime.CompilerServices; using System.Runtime.InteropServices; using System.Runtime.Serialization; using HarmonyLib;
// Compiled and started by tools/xo_hookcheck.py, under the Mono of our Unity version. Arguments: the game's Managed folder, the mod folder,
// the mod's DLLs. It starts the mod's own entry point (IContentPackLifecycle.Create) with Harmony.Patch replaced by a comparison: does the
// method exist, do the hook's parameters fit it. There is no engine and no world: calls into Unity do nothing, OnWorldCreate is not called.
static class HookCheck {
  const BindingFlags B = BindingFlags.Static | BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
  static readonly HashSet<MethodBase> Seen = new HashSet<MethodBase>();
  static readonly List<string> Logged = new List<string>();
  static string managed;
  static int faults, hooks;
  static bool attributes;

  static int Main(string[] a) {
    managed = a[0];
    AppDomain.CurrentDomain.AssemblyResolve += (s, e) => { string f = Path.Combine(managed, new AssemblyName(e.Name).Name + ".dll"); return File.Exists(f) ? Assembly.LoadFrom(f) : null; };
    try { NoEngine(); Run(a[1], a.Skip(2)); } catch (Exception e) { Fault("the check itself: " + e); }
    Console.WriteLine("RESULT " + faults + " fault(s)"); Console.Out.Flush();
    TerminateProcess(GetCurrentProcess(), faults > 0 ? 1u : 0u); // a normal end crashes: Mono runs finalizers into the engine that is not there
    return 1;
  }

  [DllImport("kernel32")] static extern IntPtr GetCurrentProcess();
  [DllImport("kernel32")] static extern bool TerminateProcess(IntPtr process, uint code);

  // Without the player there is no engine behind the UnityEngine classes: every call into it does nothing and answers 0 or null,
  // and the folders of Application are the current one (a temporary folder).
  delegate IntPtr Call();
  static readonly GCHandle here = GCHandle.Alloc(Directory.GetCurrentDirectory().Replace('\\', '/'), GCHandleType.Pinned);
  static readonly Call nothing = () => IntPtr.Zero, folder = () => here.AddrOfPinnedObject() - RuntimeHelpers.OffsetToStringData;
  [DllImport("__Internal")] static extern void mono_add_internal_call(string name, IntPtr function);
  static void NoEngine() {
    IntPtr f = Marshal.GetFunctionPointerForDelegate(nothing), dir = Marshal.GetFunctionPointerForDelegate(folder); int n = 0;
    foreach (var file in Directory.GetFiles(managed, "UnityEngine*.dll")) {
      Type[] types; try { types = Assembly.LoadFrom(file).GetTypes(); } catch (ReflectionTypeLoadException e) { types = e.Types.Where(t => t != null).ToArray(); }
      foreach (var t in types) foreach (var m in t.GetMethods(B | BindingFlags.DeclaredOnly)) if ((m.GetMethodImplementationFlags() & MethodImplAttributes.InternalCall) != 0) { mono_add_internal_call(t.FullName.Replace('+', '/') + "::" + m.Name, t == typeof(UnityEngine.Application) && m.Name.EndsWith("Path") ? dir : f); n++; }
    }
    Console.WriteLine(n + " engine calls replaced");
  }

  static void Fault(string text) { faults++; Console.WriteLine("FAIL " + text); }

  static void Run(string mod, IEnumerable<string> files) {
    var dlls = files.Select(Assembly.LoadFrom).ToList();
    var types = new List<Type>();
    foreach (var d in dlls) {
      try { types.AddRange(d.GetTypes()); }
      catch (ReflectionTypeLoadException e) { foreach (var x in e.LoaderExceptions.Select(x => x.Message).Distinct()) Fault(d.GetName().Name + ": " + x); types.AddRange(e.Types.Where(t => t != null)); }
    }
    Compile(types);
    Systems(types);
    Hooks(mod, dlls, types);
  }

  // A member of the game that is gone or has changed shows here.
  static void Compile(List<Type> types) {
    int n = 0;
    foreach (var t in types) foreach (var m in t.GetMethods(B | BindingFlags.DeclaredOnly).Cast<MethodBase>().Concat(t.GetConstructors(B | BindingFlags.DeclaredOnly))) {
      if (m.IsAbstract || m.ContainsGenericParameters || t.ContainsGenericParameters) continue;
      try { if (m.GetMethodBody() == null) continue; RuntimeHelpers.PrepareMethod(m.MethodHandle); n++; }
      catch (Exception e) { Fault(t.Name + "." + m.Name + " cannot be compiled: " + Text(e)); }
    }
    Console.WriteLine(n + " methods compile");
  }

  // Every EventSystem goes through the game's own search for [Subscriber] methods, which is what its constructor does.
  static void Systems(List<Type> types) {
    Type attr = Game("Artitas.Utils.SubscriberAttribute"), sys = Game("Artitas.Systems.EventSystem");
    var search = attr.GetMethods().First(m => m.Name == "DiscoverApplicableMethods").MakeGenericMethod(sys, Game("Artitas.IEvent"), typeof(object));
    foreach (var t in types.Where(t => sys.IsAssignableFrom(t) && !t.IsAbstract)) {
      foreach (var m in t.GetMethods(B).Where(m => m.GetCustomAttributes(attr, true).Length > 0 && (!m.IsPublic || m.IsStatic))) Fault("system " + t.Name + ": " + m.Name + " is not a public instance method, the game does not see it");
      try { var d = (IDictionary)search.Invoke(null, new object[] { FormatterServices.GetUninitializedObject(t), false, false }); Console.WriteLine("ok   system " + t.Name + ", " + d.Count + " events"); }
      catch (Exception e) { Fault("system " + t.Name + ": " + Text(e)); }
    }
  }

  static void Hooks(string mod, List<Assembly> dlls, List<Type> types) {
    var self = new Harmony("xo.hookcheck");
    Quiet(self);
    self.Patch(AccessTools.Method("HarmonyLib.PatchFunctions:UpdateWrapper"), prefix: new HarmonyMethod(typeof(HookCheck), nameof(WrapperInstead)));
    self.Patch(typeof(Harmony).GetMethod("Patch"), prefix: new HarmonyMethod(typeof(HookCheck), nameof(PatchInstead)));
    attributes = true; // the loader does this before Create
    foreach (var d in dlls) { try { new Harmony("xo.attributes").PatchAll(d); } catch (Exception e) { Fault("PatchAll " + d.GetName().Name + ": " + Text(e)); } }
    attributes = false;
    var entry = Game("Common.Content.Lifecycle.IContentPackLifecycle");
    Type state = Game("Common.Content.DataStructures.ContentPackState");
    foreach (var t in types.Where(t => entry.IsAssignableFrom(t) && !t.IsAbstract)) {
      object pack = FormatterServices.GetUninitializedObject(state);
      state.GetField("path").SetValue(pack, mod.Replace('\\', '/'));
      try { t.GetMethod("Create").Invoke(Activator.CreateInstance(t), new[] { pack, new Harmony("xo.check." + t.Name) }); }
      catch (Exception e) { Fault(t.Name + ".Create: " + Text(e)); }
    }
    foreach (var l in Logged.Distinct()) if (l.Contains("Exception")) Fault("the mod reports: " + l); else Console.WriteLine("log  " + l);
    Console.WriteLine(hooks + " hooks compared");
    foreach (var t in types) foreach (var m in t.GetMethods(B | BindingFlags.DeclaredOnly)) if (LooksLikeHook(m) && !Seen.Contains(m)) Console.WriteLine("??   not checked, Create does not set it: " + t.Name + "." + m.Name);
  }

  static bool LooksLikeHook(MethodInfo m) => m.IsStatic && (m.GetParameters().Any(p => p.Name.StartsWith("__")) || m.GetParameters().Any(p => p.ParameterType == typeof(IEnumerable<CodeInstruction>)) || m.Name.EndsWith("Prefix") || m.Name.EndsWith("Postfix") || m.Name.EndsWith("Finalizer"));

  // Stand-ins for what the running game provides: the log, an empty mod list, components, coroutines.
  static void Quiet(Harmony self) {
    void Instead(MethodBase m, string by) => self.Patch(m, prefix: new HarmonyMethod(typeof(HookCheck), by));
    log4net.Util.LogLog.EmitInternalMessages = false;
    log4net.Config.BasicConfigurator.Configure(new Listen());
    UnityEngine.Debug.unityLogger.logHandler = new Listen();
    Type logger = Game("Common.Logging.GameLogger");
    Instead(logger.TypeInitializer, nameof(Skip));
    foreach (var m in logger.GetMethods(B).Where(m => m.Name == "GetLogger" && !m.ContainsGenericParameters)) Instead(m, nameof(LoggerInstead));
    Instead(AccessTools.Method(typeof(UnityEngine.GameObject), "AddComponent", new[] { typeof(Type) }), nameof(ComponentInstead));
    Instead(AccessTools.Method(typeof(UnityEngine.MonoBehaviour), "StartCoroutine", new[] { typeof(IEnumerator) }), nameof(Skip));
    AccessTools.Property(Game("Common.Constants"), "MainThread").SetValue(null, System.Threading.Thread.CurrentThread);
    var content = AccessTools.Field(Game("Common.Content.AssetReference"), "_contentManager");
    content.SetValue(null, new NoContent(content.FieldType).GetTransparentProxy());
  }
  static bool Skip() => false;
  static bool LoggerInstead(ref log4net.ILog __result) { __result = log4net.LogManager.GetLogger(typeof(HookCheck)); return false; }
  static bool ComponentInstead(Type componentType, ref UnityEngine.Component __result) { __result = (UnityEngine.Component)FormatterServices.GetUninitializedObject(componentType); return false; }

  class Listen : log4net.Appender.AppenderSkeleton, UnityEngine.ILogHandler {
    protected override void Append(log4net.Core.LoggingEvent e) => Logged.Add(e.RenderedMessage + (e.ExceptionObject == null ? "" : " " + e.ExceptionObject));
    public void LogFormat(UnityEngine.LogType type, UnityEngine.Object context, string format, params object[] args) => Logged.Add(string.Format(format, args));
    public void LogException(Exception e, UnityEngine.Object context) => Logged.Add(e.ToString());
  }

  class NoContent : System.Runtime.Remoting.Proxies.RealProxy {
    public NoContent(Type t) : base(t) { }
    public override System.Runtime.Remoting.Messaging.IMessage Invoke(System.Runtime.Remoting.Messaging.IMessage msg) {
      var call = (System.Runtime.Remoting.Messaging.IMethodCallMessage)msg;
      object answer = call.MethodName == "GetConfig" ? Activator.CreateInstance(((MethodInfo)call.MethodBase).ReturnType, true) : throw new Exception("ContentManager." + call.MethodName + " needs the running game");
      return new System.Runtime.Remoting.Messaging.ReturnMessage(answer, null, 0, call.LogicalCallContext, call);
    }
  }

  // Hooks set by [HarmonyPatch] attributes do not go through Harmony.Patch.
  static bool WrapperInstead(MethodBase original, PatchInfo patchInfo, ref MethodInfo __result) {
    if (!attributes) return true;
    HarmonyMethod New(Patch p) => new HarmonyMethod(p.PatchMethod);
    bool Ours(Patch p) => p.owner == "xo.attributes" && !Seen.Contains(p.PatchMethod);
    foreach (var p in patchInfo.prefixes.Where(Ours)) PatchInstead(original, New(p), null, null, null, ref __result);
    foreach (var p in patchInfo.postfixes.Where(Ours)) PatchInstead(original, null, New(p), null, null, ref __result);
    foreach (var p in patchInfo.transpilers.Where(Ours)) PatchInstead(original, null, null, New(p), null, ref __result);
    foreach (var p in patchInfo.finalizers.Where(Ours)) PatchInstead(original, null, null, null, New(p), ref __result);
    __result = typeof(HookCheck).GetMethod(nameof(Skip), B);
    return false;
  }

  static bool PatchInstead(MethodBase original, HarmonyMethod prefix, HarmonyMethod postfix, HarmonyMethod transpiler, HarmonyMethod finalizer, ref MethodInfo __result) {
    __result = null;
    string to = original == null ? "?" : original.DeclaringType.Name + "." + original.Name;
    foreach (var h in new[] { prefix, postfix, finalizer }) {
      if (h == null) continue;
      hooks++;
      if (h.method == null) { Fault("hook on " + to + ": our method was not found"); continue; }
      Seen.Add(h.method);
      string us = h.method.DeclaringType.Name + "." + h.method.Name, wrong = original == null ? " the game's method was not found" : "";
      if (original != null) foreach (var p in h.method.GetParameters()) wrong += Misfit(original, p);
      if (wrong == "") Console.WriteLine("ok   " + to + " <- " + us); else Fault("hook " + us + " on " + to + ":" + wrong);
    }
    if (transpiler != null) {
      hooks++; Seen.Add(transpiler.method);
      try {
        var gen = new System.Reflection.Emit.DynamicMethod("il", typeof(void), new Type[0]).GetILGenerator();
        var il = PatchProcessor.GetOriginalInstructions(original, gen);
        var args = transpiler.method.GetParameters().Select(p => p.ParameterType == typeof(MethodBase) ? original : p.ParameterType == typeof(System.Reflection.Emit.ILGenerator) ? gen : (object)il).ToArray();
        int n = ((IEnumerable<CodeInstruction>)transpiler.method.Invoke(null, args)).Count();
        Console.WriteLine("ok   " + to + " <= " + transpiler.method.Name + ", " + n + " instructions");
      } catch (Exception e) { Fault("transpiler " + transpiler.method.Name + " on " + to + ": " + Text(e)); }
    }
    return false;
  }

  static string Misfit(MethodBase original, ParameterInfo p) {
    Type t = p.ParameterType.IsByRef ? p.ParameterType.GetElementType() : p.ParameterType, want;
    if (p.Name == "__state" || p.Name == "__exception" || p.Name == "__originalMethod" || p.Name == "__runOriginal" || p.Name == "__args") return "";
    if (p.Name == "__instance") want = original.DeclaringType;
    else if (p.Name == "__result") want = original is MethodInfo m ? m.ReturnType : null;
    else if (p.Name.StartsWith("___")) want = AccessTools.Field(original.DeclaringType, p.Name.Substring(3)) == null ? null : AccessTools.Field(original.DeclaringType, p.Name.Substring(3)).FieldType;
    else if (p.Name.StartsWith("__") && int.TryParse(p.Name.Substring(2), out int k)) want = k < original.GetParameters().Length ? original.GetParameters()[k].ParameterType : null;
    else want = original.GetParameters().Where(o => o.Name == p.Name).Select(o => o.ParameterType).FirstOrDefault();
    if (want == null) return " it has no '" + p.Name + "';";
    if (want.IsByRef) want = want.GetElementType();
    return t == want || t.IsAssignableFrom(want) && !p.ParameterType.IsByRef ? "" : " '" + p.Name + "' is " + want + ", not " + t + ";";
  }

  static Type Game(string name) {
    var t = Assembly.Load("Assembly-CSharp").GetType(name);
    if (t != null) return t;
    foreach (var f in Directory.GetFiles(managed, "*.dll")) { try { t = Assembly.LoadFrom(f).GetType(name); } catch { } if (t != null) return t; }
    throw new Exception("the game has no type " + name);
  }

  static string Text(Exception e) { while (e.InnerException != null) e = e.InnerException; return e.GetType().Name + ": " + e.Message.Split('\n')[0] + " @ " + (e.StackTrace ?? "").Split('\n').FirstOrDefault(); }
}
