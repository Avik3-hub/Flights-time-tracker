"""Compare two APKs. Device mode is restricted to a disposable CI emulator."""
import argparse
import os
from pathlib import Path
import re
import secrets
from statistics import median
import subprocess
import time
import zipfile


def run(*args, timeout=90):
    return subprocess.check_output(args, text=True, timeout=timeout).strip()


def report(line, warning=False):
    print(("::warning::" if warning else "") + line, flush=True)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            print(("- ⚠️ " if warning else "- ") + line, file=out)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def inspect(path):
    tools = Path(os.environ["ANDROID_HOME"]) / "build-tools"
    tools = max((p for p in tools.iterdir() if re.fullmatch(r"\d+\.\d+\.\d+", p.name)
                 and (p / "apksigner").is_file() and (p / "aapt").is_file()),
                key=lambda p: tuple(map(int, p.name.split("."))))
    with zipfile.ZipFile(path) as apk:
        require(apk.testzip() is None, "Ошибка CRC в APK")
        require({"classes.dex", "AndroidManifest.xml"} <= set(apk.namelist()), "Неполный APK")
        abis = {p.split("/")[1] for p in apk.namelist() if p.startswith("lib/") and p.endswith(".so")}
    signed = run(tools / "apksigner", "verify", "--print-certs", path)
    certs = set(re.findall(r"^Signer #\d+ certificate SHA-256 digest: ([0-9a-fA-F]{64})$", signed, re.M))
    require(certs, "Не удалось определить подпись APK")
    info = run(tools / "aapt", "dump", "badging", path)
    def value(pattern):
        match = re.search(pattern, info, re.M)
        require(match, "Нет обязательного поля APK " + pattern)
        return match.group(1)
    return dict(package=value(r"^package: name='([\w.]+)'"), code=int(value(r"versionCode='(\d+)'")),
                sdk=int(value(r"^sdkVersion:'(\d+)'")), certs=certs, abis=abis,
                activity=value(r"^launchable-activity: name='([\w.$]+)'"),
                debug="application-debuggable" in info, size=Path(path).stat().st_size)


def compare(old, new, package):
    require(old["package"] == new["package"] == package, "Изменился идентификатор приложения")
    require(old["certs"] == new["certs"], "Изменился сертификат подписи")
    require(new["code"] >= old["code"], "Снизился versionCode")
    require(new["sdk"] <= old["sdk"], "Повысилась минимальная версия Android")
    if new["abis"]:
        require(old["abis"] and old["abis"] <= new["abis"], "Сократился список поддерживаемых ABI")
    report(f"{package} · versionCode {old['code']} → {new['code']} · подписи совпадают")
    growth = 100 * (new["size"] / old["size"] - 1)
    report(f"Размер APK {old['size']:,} → {new['size']:,} байт ({growth:+.2f}%)", growth > 5)


def exercise(old_path, new_path, old, new):
    require(os.getenv("GITHUB_ACTIONS") == "true", "Только для одноразового эмулятора CI")
    serial = run("adb", "get-serialno")
    require(re.fullmatch("emulator-[0-9]+", serial), "Ожидался эмулятор")
    def adb(*args):
        return run("adb", "-s", serial, *args)
    def shell(*args):
        return adb("shell", *args)
    require(shell("getprop", "ro.kernel.qemu") == "1", "Ожидался эмулятор Android")
    pkg = new["package"]
    require("package:" + pkg not in shell("pm", "list", "packages").splitlines(), "Нужен чистый эмулятор")
    marker = secrets.token_hex(16)
    def starts(app):
        times = []
        for i in range(4):
            shell("am", "force-stop", pkg)
            result = shell("am", "start", "-W", "-n", pkg + "/" + app["activity"])
            t = re.search(r"TotalTime:\s*(\d+)", result)
            require("Status: ok" in result and t, "Запуск не удался\n" + result)
            time.sleep(2)
            require(shell("pidof", pkg), "Процесс приложения завершился")
            if i:
                times.append(int(t.group(1)))
        return median(times)
    require("Success" in adb("install", old_path), "Ошибка установки исходной версии")
    before = starts(old)
    shell("run-as", pkg, "mkdir", "-p", "files")
    sentinel = "files/qa-" + marker
    shell("run-as", pkg, "touch", sentinel)
    require("Success" in adb("install", "-r", new_path), "Ошибка установки обновления")
    after = starts(new)
    shell("run-as", pkg, "ls", sentinel)
    report("Обновление поверх исходной версии прошло. Контрольный файл сохранился после запуска.")
    report(f"Запуск процесса, медиана трёх замеров после первого старта {before} → {after} мс",
           after > before * 1.2 and after > before + 100)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package")
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--emulator", action="store_true")
    args = parser.parse_args()
    old, new = inspect(args.before), inspect(args.after)
    compare(old, new, args.package)
    if args.emulator:
        require(old["debug"] and new["debug"], "Проверка данных требует отладочных APK")
        exercise(args.before, args.after, old, new)
    else:
        require(not new["debug"], "Релиз не должен быть отладочным")
