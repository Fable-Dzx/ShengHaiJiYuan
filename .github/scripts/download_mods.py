import json
import os
import shutil
import urllib.request
import concurrent.futures

pack_dir = "extracted_pack"
target_dir = "server"

with open(os.path.join(pack_dir, "modrinth.index.json"), "r", encoding="utf-8") as f:
    index = json.load(f)

files = []
skipped = []
for fi in index.get("files", []):
    env = fi.get("env", {})
    if env.get("server") == "unsupported":
        skipped.append(fi["path"])
    else:
        files.append(fi)

print(f"[B] 服务端需要下载 {len(files)} 个文件，跳过仅客户端模组 {len(skipped)} 个")
for p in skipped:
    print("    [skip client-only]", p)


def download(fi):
    url = fi["downloads"][0]
    dest = os.path.join(target_dir, fi["path"])
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for attempt in range(3):
        try:
            urllib.request.urlretrieve(url, dest)
            size_ok = True
            expected = fi.get("fileSize")
            if expected and os.path.getsize(dest) != expected:
                size_ok = False
            if not size_ok:
                raise ValueError(f"size mismatch: {os.path.getsize(dest)} != {expected}")
            print("    [ok]", fi["path"])
            return True
        except Exception as e:
            if attempt == 2:
                print("    [FAIL]", fi["path"], e)
    return False


with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
    results = list(ex.map(download, files))

failed = results.count(False)
print(f"[B] 模组下载完成，失败 {failed} 个")
if failed:
    raise SystemExit(1)

overrides = os.path.join(pack_dir, "overrides")
if os.path.exists(overrides):
    for item in os.listdir(overrides):
        s = os.path.join(overrides, item)
        d = os.path.join(target_dir, item)
        if os.path.isdir(s):
            shutil.copytree(s, d, dirs_exist_ok=True)
        else:
            shutil.copy2(s, d)
    print("[B] overrides 已复制（config / kubejs / paxi datapacks 等）")

shutil.rmtree(pack_dir, ignore_errors=True)
print("[B] 模组与配置准备完成")