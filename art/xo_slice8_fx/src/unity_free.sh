# waits until no Unity.exe runs (up to 40 min); exit 1 when still busy
for i in $(seq 1 1200); do
  n=$(timeout 20 tasklist //FI "IMAGENAME eq Unity.exe" //NH 2>/dev/null | grep -ci "^unity.exe")
  [ "$n" = "0" ] && [ ! -e C:/workspace/xenonauts-mods/unity/X2ModKit/Temp/UnityLockfile ] && exit 0
  sleep 1.5
done; exit 1
