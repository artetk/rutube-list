import os
import re
import time
import requests
import subprocess  # === NEW ===
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# === НАСТРОЙКИ ===
CONFIG = {
    "output_file": os.path.join(BASE_DIR, "rutube_live.m3u"),
    "quality": None,
    "update_interval_hours": 3,
    "threads": 10,
    "include_keywords": [],
    "exclude_keywords": ["Телемагазин", "18+", "Радио", "КИОН", "Кинопоиск"],

    # === NEW: настройки git ===
    "git_enabled": True,                       # включить/выключить заливку на git
    "git_repo_dir": BASE_DIR,                  # путь к репозиторию (если репо не там же, где скрипт — укажите полный путь)
    "git_branch": "main",                      # ветка, куда пушим
    "commit_message": "Обновление плейлиста: {channels} каналов, {now}",  # шаблон сообщения
}

HOST = "rutube.ru"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Origin": f"https://{HOST}",
    "Referer": f"https://{HOST}/feeds/live/",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin"
}

def matches_filters(title):
    if not title:
        return True
    title_lower = title.lower()
    for bad_word in CONFIG["exclude_keywords"]:
        if bad_word.lower() in title_lower:
            return False
    if CONFIG["include_keywords"]:
        if not any(good_word.lower() in title_lower for good_word in CONFIG["include_keywords"]):
            return False
    return True

def get_channels_from_feed():
    """Извлекает все ID, названия и обложки каналов со страницы /feeds/live/."""
    channels = {}

    url = f"https://{HOST}/feeds/live/"
    resp = requests.get(url, headers={
        "User-Agent": HEADERS["User-Agent"],
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
    }, timeout=15)
    html = resp.text

    ids_from_links = re.findall(r'feeds/live/video/([a-f0-9]{32})', html)
    for vid in ids_from_links:
        channels[vid] = {"id": vid, "title": "", "category": "ТВ Онлайн", "logo": ""}

    api_paths = re.findall(r'(/api/[^\s"\'\\]+)', html)
    for path in set(api_paths):
        if any(k in path for k in ["widget", "feed", "tv", "video"]):
            try:
                api_url = f"https://{HOST}{path}".replace("\\u0026", "&")
                r = requests.get(api_url, headers=HEADERS, timeout=10)
                if "application/json" in r.headers.get("Content-Type", ""):
                    data = r.json()
                    results = data.get("results", [])
                    if isinstance(results, list):
                        for item in results:
                            vid = item.get("id")
                            if vid and len(str(vid)) == 32:
                                author = item.get("author", {}).get("name")
                                title = (author or item.get("title") or "").replace(",", " ").strip()
                                logo = item.get("thumbnail_url") or item.get("picture_url") or ""
                                category = item.get("category", {}).get("name") or "ТВ Онлайн"
                                channels[vid] = {
                                    "id": vid,
                                    "title": title,
                                    "category": category,
                                    "logo": logo
                                }
            except Exception:
                pass

    return list(channels.values())

def process_channel(ch):
    """Проверяет один канал и возвращает готовую строку для M3U, если эфир открыт."""
    if ch["title"] and not matches_filters(ch["title"]):
        return None

    video_id = ch["id"]
    options_url = f"https://{HOST}/api/play/options/{video_id}/?no_404=true&referer=https%3A%2F%2F{HOST}"
    try:
        r = requests.get(options_url, headers=HEADERS, timeout=10)
        if r.status_code != 200:
            return None

        data = r.json()

        if data.get("detail") or data.get("err_code"):
            return None

        title = ch["title"] or data.get("author", {}).get("name") or data.get("title") or f"Канал {video_id[:6]}"
        title = title.replace(",", " ").strip()

        if not matches_filters(title):
            return None

        logo = ch["logo"] or data.get("thumbnail_url") or ""

        hls_streams = data.get("live_streams", {}).get("hls", [])
        if not hls_streams:
            return None

        master_m3u8_url = hls_streams[0].get("url")
        if not master_m3u8_url:
            return None

        stream_url = master_m3u8_url
        preferred_quality = CONFIG["quality"]
        if preferred_quality:
            m3u8_content = requests.get(master_m3u8_url, headers=HEADERS, timeout=10).text
            for line in m3u8_content.splitlines():
                if f"{preferred_quality}_stream.m3u8" in line or (preferred_quality in line and line.endswith(".m3u8")):
                    if line.startswith("http"):
                        stream_url = line
                    else:
                        base_url = master_m3u8_url.rsplit("/", 1)[0]
                        stream_url = f"{base_url}/{line}"
                    break

        return {
            "title": title,
            "category": ch["category"],
            "logo": logo,
            "url": stream_url
        }
    except Exception:
        return None

# === NEW: заливка на git ===
def push_to_git(channels_count):
    """Коммитит и пушит файл плейлиста. Возвращает True при успехе."""
    if not CONFIG["git_enabled"]:
        return False

    repo = CONFIG["git_repo_dir"]

    def run_git(*args):
        return subprocess.run(["git", "-C", repo] + list(args),
                              capture_output=True, text=True)

    # 1. Есть ли изменения в файле? Если нет — пушить нечего.
    status = run_git("status", "--porcelain", CONFIG["output_file"])
    if not status.stdout.strip():
        print("[git] Плейлист не изменился, коммит не нужен")
        return True

    # 2. Добавляем файл в индекс
    add = run_git("add", CONFIG["output_file"])
    if add.returncode != 0:
        print(f"[git] Ошибка add: {add.stderr.strip()}")
        return False

    # 3. Коммит с датой и числом каналов
    msg = CONFIG["commit_message"].format(
        channels=channels_count,
        now=datetime.now().strftime("%Y-%m-%d %H:%M")
    )
    commit = run_git("commit", "-m", msg)
    if commit.returncode != 0:
        print(f"[git] Ошибка commit: {commit.stderr.strip()}")
        return False

    # 4. Пуш на сервер
    push = run_git("push", "origin", CONFIG["git_branch"])
    if push.returncode != 0:
        print(f"[git] Ошибка push: {push.stderr.strip()}")
        return False

    print(f"[git] Плейлист залит: {channels_count} каналов, {datetime.now().strftime('%H:%M:%S')}")
    return True

def build_m3u():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now}] Запуск обновления плейлиста...")

    channels = get_channels_from_feed()
    print(f"Найдено кандидатов: {len(channels)}. Собираем рабочие эфиры в {CONFIG['threads']} потоков...")

    valid_channels = []
    with ThreadPoolExecutor(max_workers=CONFIG["threads"]) as executor:
        futures = [executor.submit(process_channel, ch) for ch in channels]
        for future in as_completed(futures):
            res = future.result()
            if res:
                valid_channels.append(res)
                print(f"  [+] {res['title']}")

    valid_channels.sort(key=lambda x: x["title"].lower())

    m3u_lines = [
        "#EXTM3U",
        f'#EXTVLCOPT:http-user-agent={HEADERS["User-Agent"]}'
    ]
    for ch in valid_channels:
        m3u_lines.append(
            f'#EXTINF:-1 tvg-logo="{ch["logo"]}" group-title="{ch["category"]}",{ch["title"]}'
        )
        m3u_lines.append(ch["url"])

    with open(CONFIG["output_file"], "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines))

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Готово! Сохранено {len(valid_channels)} каналов в {CONFIG['output_file']}")

    # === NEW: заливаем на git после сохранения ===
    push_to_git(len(valid_channels))

def run_scheduler():
    interval_sec = CONFIG["update_interval_hours"] * 3600
    print(f"Скрипт запущен (обновление каждые {CONFIG['update_interval_hours']} ч.). Нажмите Ctrl+C для остановки.")
    while True:
        try:
            build_m3u()  # === NEW: ошибка парсинга/git не убивает цикл ===
        except Exception as e:
            print(f"[!] Ошибка цикла обновления: {e}")
        print(f"Следующее обновление через {CONFIG['update_interval_hours']} ч...")
        time.sleep(interval_sec)

if __name__ == "__main__":
    run_scheduler()
