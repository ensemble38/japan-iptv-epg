from __future__ import annotations

import copy
import csv
import gzip
import json
import os
import re
import shutil
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"
MAPPING = ROOT / "channels.csv"
KODI_MAPPING = ROOT / "kodi_channels.csv"
KODI_PLAYLIST = ROOT / "kodi_playlist.m3u"

SOURCES = [
    ("japanterebi", "https://animenosekai.github.io/japanterebi-xmltv/guide.xml"),
    ("karenda", "https://raw.githubusercontent.com/karenda-jp/etc/refs/heads/main/guides.xml"),
    ("epgshare-jp1", "https://epgshare01.online/epgshare01/epg_ripper_JP1.xml.gz"),
    ("epgshare-jp2", "https://epgshare01.online/epgshare01/epg_ripper_JP2.xml.gz"),
    ("epgshare-kr1", "https://epgshare01.online/epgshare01/epg_ripper_KR1.xml.gz"),
    ("epgshare-sg1", "https://epgshare01.online/epgshare01/epg_ripper_SG1.xml.gz"),
    (
        "bs10-premium",
        "https://raw.githubusercontent.com/Thibi-kuro-Sanboooo/Japan-IPTV-EPG/main/bs10premium.xml",
    ),
    (
        "xumo-us",
        "https://raw.githubusercontent.com/BuddyChewChew/xumo-playlist-generator/refs/heads/main/playlists/xumo_epg.xml.gz",
    ),
    (
        "lg-channels-us",
        "https://raw.githubusercontent.com/JulioCesarXY/EPG-LG-Channels/refs/heads/main/lg_epg_us.xml",
    ),
    # The former Taiwan aggregate mirror kept returning a large but expired
    # January/February 2026 guide.  Pull the live per-channel XMLTV endpoints
    # instead so a high programme count cannot hide stale data.
    ("epgpw-tw-456834", "https://epg.pw/api/epg.xml?channel_id=456834"),
    ("epgpw-tw-456835", "https://epg.pw/api/epg.xml?channel_id=456835"),
    ("epgpw-tw-456836", "https://epg.pw/api/epg.xml?channel_id=456836"),
    ("epgpw-tw-456838", "https://epg.pw/api/epg.xml?channel_id=456838"),
    ("epgpw-tw-456841", "https://epg.pw/api/epg.xml?channel_id=456841"),
    ("epgpw-tw-456842", "https://epg.pw/api/epg.xml?channel_id=456842"),
    ("epgpw-tw-456632", "https://epg.pw/api/epg.xml?channel_id=456632"),
    ("epgpw-tw-456622", "https://epg.pw/api/epg.xml?channel_id=456622"),
    ("epgpw-tw-370249", "https://epg.pw/api/epg.xml?channel_id=370249"),
    ("epgpw-tw-370248", "https://epg.pw/api/epg.xml?channel_id=370248"),
    ("epgpw-tw-543802", "https://epg.pw/api/epg.xml?channel_id=543802"),
    ("epgpw-tw-456640", "https://epg.pw/api/epg.xml?channel_id=456640"),
    ("epgpw-kbs-world", "https://epg.pw/api/epg.xml?channel_id=410289"),
    ("epgpw-tw-ftv-news-hd", "https://epg.pw/api/epg.xml?channel_id=456553"),
    ("epgpw-tw-ttv-hd", "https://epg.pw/api/epg.xml?channel_id=456505"),
    ("epgpw-tw-set-taiwan", "https://epg.pw/api/epg.xml?channel_id=456529"),
    ("epgpw-tw-cinemax", "https://epg.pw/api/epg.xml?channel_id=456574"),
    ("epgshare-uk1", "https://epgshare01.online/epgshare01/epg_ripper_UK1.xml.gz"),
    ("epgshare-cz1", "https://epgshare01.online/epgshare01/epg_ripper_CZ1.xml.gz"),
    ("epgpw-tw-discovery-asia-hd", "https://epg.pw/api/epg.xml?channel_id=456671"),
    ("epgpw-tw-videoland-sports", "https://epg.pw/api/epg.xml?channel_id=456575"),
    ("epgpw-tw-tvbs-news", "https://epg.pw/api/epg.xml?channel_id=456556"),
    ("epgpw-tw-tvbs", "https://epg.pw/api/epg.xml?channel_id=456557"),
    ("epgpw-tw-set-news", "https://epg.pw/api/epg.xml?channel_id=456555"),
    ("epgpw-tw-pts-hd", "https://epg.pw/api/epg.xml?channel_id=456511"),
    ("epgpw-tw-cnni-hd", "https://epg.pw/api/epg.xml?channel_id=456502"),
    ("epgpw-tw-cartoon-network", "https://epg.pw/api/epg.xml?channel_id=456522"),
    ("epgpw-tw-cti-entertainment", "https://epg.pw/api/epg.xml?channel_id=456539"),
    ("epgpw-tw-tvbs-g", "https://epg.pw/api/epg.xml?channel_id=456543"),
    ("epgpw-tw-ctv-hd", "https://epg.pw/api/epg.xml?channel_id=456508"),
    ("epgpw-cnn-international", "https://epg.pw/api/epg.xml?channel_id=76797"),
    ("epgpw-jimjam", "https://epg.pw/api/epg.xml?channel_id=7218"),
    ("epgpw-adult-brazzers", "https://epg.pw/api/epg.xml?channel_id=6926"),
    ("epgpw-adult-extasy", "https://epg.pw/api/epg.xml?channel_id=6009"),
    ("epgpw-adult-eroxxx", "https://epg.pw/api/epg.xml?channel_id=7767"),
    ("epgpw-adult-dorcel", "https://epg.pw/api/epg.xml?channel_id=7461"),
    ("epgpw-adult-leo", "https://epg.pw/api/epg.xml?channel_id=390419"),
    ("epgpw-adult-reality-kings", "https://epg.pw/api/epg.xml?channel_id=390425"),
    ("epgpw-adult-private", "https://epg.pw/api/epg.xml?channel_id=41290"),
]

REFERENCE_IDS = [
    "VParadise.jp",
    "PlayboyChannel.jp",
    "MidnightBlue.jp",
    "ParadiseTV.jp",
    "RedCherry.jp",
]

TAIWAN_SOURCE_IDS = {
    "456834",
    "456835",
    "456836",
    "456838",
    "456841",
    "456842",
    "456632",
    "456622",
    "370249",
    "370248",
    "543802",
    "456640",
}

FRESHNESS_REQUIRED_SOURCE_IDS = TAIWAN_SOURCE_IDS | {
    "410289",
    "456553",
    "456505",
    "456529",
    "456574",
    "CNBC.HD.uk",
    "HBO.cz",
    "456671",
    "456575",
    "456556",
    "456557",
    "456555",
    "456511",
    "456502",
    "456522",
    "456539",
    "456543",
    "456508",
}

TAIWAN_PERFORMER_SOURCE_IDS = {"456834", "456835", "456836", "456841", "456842"}
VISIBLE_TITLE_MAX_CHARS = 30
VISIBLE_TITLE_MIN_PROGRAM_CHARS = 12
TRANSLATION_CACHE = Path(
    os.environ.get("EPG_TRANSLATION_CACHE", ROOT / ".translation-cache" / "title_zh_ja.json")
)


def load_translation_cache() -> dict[str, str]:
    try:
        data = json.loads(TRANSLATION_CACHE.read_text(encoding="utf-8"))
        return {str(key): str(value) for key, value in data.items() if key and value}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


TITLE_TRANSLATIONS = load_translation_cache()


def translation_key(source_id: str, title: str) -> str:
    return f"{source_id}\t{title.strip()}"


def fetch_japanese_translation(title: str) -> str | None:
    """Translate one Traditional-Chinese title; failure must never drop EPG."""
    query = urllib.parse.urlencode(
        {
            "q": title,
            "langpair": "zh-TW|ja",
        }
    )
    request = urllib.request.Request(
        f"https://api.mymemory.translated.net/get?{query}",
        headers={"User-Agent": "japan-iptv-epg-builder/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if int(payload.get("responseStatus", 0)) != 200:
            return None
        translated = str(payload.get("responseData", {}).get("translatedText", "")).strip()
        return translated if translated and translated != title else None
    except (OSError, ValueError, TypeError, KeyError, IndexError, json.JSONDecodeError):
        return None


def populate_translation_cache(programmes: dict[str, list[ET.Element]]) -> int:
    """Translate only unseen Taiwan titles, concurrently, then persist the cache."""
    pending: dict[str, str] = {}
    for source_id in TAIWAN_SOURCE_IDS:
        for programme in programmes.get(source_id, []):
            title = programme.findtext("title", default="").strip()
            key = translation_key(source_id, title)
            if title and key not in TITLE_TRANSLATIONS:
                pending[key] = title

    if pending:
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(fetch_japanese_translation, title): key for key, title in pending.items()}
            for future in as_completed(futures):
                translated = future.result()
                if translated:
                    TITLE_TRANSLATIONS[futures[future]] = translated

        TRANSLATION_CACHE.parent.mkdir(parents=True, exist_ok=True)
        TRANSLATION_CACHE.write_text(
            json.dumps(TITLE_TRANSLATIONS, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
    return len(pending)


def clean_performer_name(value: str) -> str | None:
    """Return a conservative performer name, or None for labels/garbled text."""
    name = value.strip(" \t\r\n-－—:：;；,，、/。.")
    name = re.sub(r"\s+", " ", name)
    if not name or "?" in name or "�" in name:
        return None
    if name in {"素人", "素人太太"}:
        return None
    if any(marker in name for marker in ("潘朵啦", "歡迎來到", "成人娛樂", "AV女優")):
        return None
    if re.fullmatch(r"[A-Za-z]", name):
        return None
    if not (re.search(r"[\u3400-\u9fff々ぁ-んァ-ヶ]", name) or re.search(r"[A-Za-z]{2}", name)):
        return None
    return name if len(name) <= 80 else None


def split_performer_names(value: str) -> list[str]:
    names: list[str] = []
    for part in re.split(r"[,，、/]", value):
        name = clean_performer_name(part)
        if name and name not in names:
            names.append(name)
    return names


def first_match(desc: str, patterns: tuple[str, ...]) -> list[str]:
    for pattern in patterns:
        match = re.search(pattern, desc)
        if match:
            name = clean_performer_name(match.group("name"))
            if name:
                return [name]
    return []


def extract_performers(source_id: str, programme: ET.Element) -> tuple[list[str], str | None]:
    """Extract only performer names exposed by the Taiwan guide itself."""
    desc = programme.findtext("desc", default="").strip()
    title = programme.findtext("title", default="").strip()
    if not desc or source_id not in TAIWAN_PERFORMER_SOURCE_IDS:
        return [], None

    if source_id in {"456834", "456836"}:
        leading = re.split(r"[。.]", desc, maxsplit=1)[0].strip()
        actors = split_performer_names(leading)
        return actors, leading if actors else None

    if source_id == "456835":
        leading = desc.split("......", 1)[0].strip(" .")
        # A comma is the only reliable person boundary in this source. Keep
        # space-only cast strings visible without inventing actor boundaries.
        actors = split_performer_names(leading) if re.search(r"[,，]", leading) else []
        return actors, leading or None

    if source_id == "456841":
        actors = first_match(
            desc,
            (
                r"(?:獨家|新人)?女優(?P<name>[\u3400-\u9fff々]{2,8})",
                r"^(?P<name>[\u3400-\u9fff々]{2,8})在丈夫",
                r"^(?P<name>[\u3400-\u9fff々]{2,8})是(?:名|某名)",
                r"^(?P<name>[\u3400-\u9fff々]{2,8})決定與",
                r"一下(?P<name>[\u3400-\u9fff々]{2,8})的親密私語",
                r"更加狂野的(?P<name>[\u3400-\u9fff々]{2,8})[，,]在絕頂",
                r"暗戀對象(?P<name>[\u3400-\u9fff々]{2,8})坐在",
                r"人妻(?P<name>[\u3400-\u9fff々]{2,8})竟淪為",
                r"美容師(?P<name>[\u3400-\u9fff々]{2,8})是一位",
                r"風俗妹(?P<name>[\u3400-\u9fff々]{2,8})在",
            ),
        )
        return actors, "、".join(actors) if actors else None

    # Banana descriptions use a handful of recurring editorial templates.
    actors = first_match(
        desc,
        (
            r"情色偶像\s*[-－—]\s*(?P<name>[\u3400-\u9fff々]{2,8})(?=[。！!，,])",
            r"淫亂少女\s*[-－—]\s*(?P<name>[\u3400-\u9fff々]{2,8})(?=非常)",
            r"超人氣熟女偶像\s*[-－—]\s*(?P<name>[\u3400-\u9fff々]{2,8})(?=終於)",
            r"美爆乳\s*[-－—]\s*(?P<name>[\u3400-\u9fff々]{2,8})(?=自從)",
            r"素人辣妹\s*[-－—]\s*(?P<name>[\u3400-\u9fff々]{2,8})(?=與您)",
            r"美女模特兒\s*[-－—]\s*(?P<name>[\u3400-\u9fff々]{2,8})(?=終於)",
            r"模特兒美少女\s*[-－—]\s*(?P<name>[\u3400-\u9fff々]{2,8})(?=在無碼)",
            r"\](?P<name>[\u3400-\u9fff々]{2,10})所演出",
            r"新婚妻子(?P<name>[\u3400-\u9fff々]{2,8})與丈夫",
            r"擔任服務生的(?P<name>[\u3400-\u9fff々]{2,8})",
            r"女人[，,]她是(?P<name>[\u3400-\u9fff々]{2,8})",
        ),
    )
    if not actors:
        title_match = re.search(r"[-－—](?P<name>[\u3400-\u9fff々]{2,10})(?:\(|$)", title)
        if title_match:
            name = clean_performer_name(title_match.group("name"))
            actors = [name] if name else []
    return actors, "、".join(actors) if actors else None


def add_performer_metadata(programme: ET.Element, source_id: str) -> tuple[int, str | None]:
    actors, display_names = extract_performers(source_id, programme)
    if not display_names:
        return 0, None

    if programme.find("sub-title") is None:
        subtitle = ET.Element("sub-title", {"lang": "zh"})
        subtitle.text = f"出演：{display_names}"
        children = list(programme)
        title_positions = [index for index, child in enumerate(children) if child.tag == "title"]
        programme.insert((title_positions[-1] + 1) if title_positions else 0, subtitle)

    if actors:
        credits = programme.find("credits")
        if credits is None:
            credits = ET.Element("credits")
            children = list(programme)
            desc_positions = [index for index, child in enumerate(children) if child.tag == "desc"]
            programme.insert((desc_positions[-1] + 1) if desc_positions else len(children), credits)
        existing = {node.text for node in credits.findall("actor") if node.text}
        for actor_name in actors:
            if actor_name not in existing:
                ET.SubElement(credits, "actor").text = actor_name
                existing.add(actor_name)
    return len(actors), display_names


def shorten_visible_performers(performers: str, max_chars: int) -> str:
    """Keep cast useful in narrow guide cells without silently cutting a name."""
    names = [part.strip() for part in re.split(r"[,，、/]", performers) if part.strip()]
    if len(names) > 1:
        first = names[0]
        compact = f"{first}ほか{len(names) - 1}名"
        if len(compact) <= max_chars:
            return compact
    if len(performers) <= max_chars:
        return performers
    if max_chars <= 1:
        return "…"
    return performers[: max_chars - 1].rstrip() + "…"


def shorten_visible_program_title(title: str, max_chars: int) -> tuple[str, bool]:
    """Return an explicit summary instead of letting the client clip invisibly."""
    compact = re.sub(r"\s+", " ", title).strip()
    if len(compact) <= max_chars:
        return compact, False
    if max_chars <= 1:
        return "…", True
    return compact[: max_chars - 1].rstrip(" 、,，。.!！?？｜|-") + "…", True


def localize_taiwan_title(
    programme: ET.Element, source_id: str, performers: str | None
) -> tuple[bool, bool]:
    """Make one compact title both clients render; retain complete text in desc."""
    if source_id not in TAIWAN_SOURCE_IDS:
        return False, False
    title_nodes = programme.findall("title")
    if not title_nodes:
        return False, False

    original = (title_nodes[0].text or "").strip()
    if not original:
        return False, False
    translated = TITLE_TRANSLATIONS.get(translation_key(source_id, original), original).strip() or original
    performer_label = None
    if performers:
        performer_budget = max(
            6,
            VISIBLE_TITLE_MAX_CHARS - VISIBLE_TITLE_MIN_PROGRAM_CHARS - 2,
        )
        performer_label = shorten_visible_performers(performers, performer_budget)
    prefix = f"【{performer_label}】" if performer_label else ""
    title_budget = max(8, VISIBLE_TITLE_MAX_CHARS - len(prefix))
    compact_title, shortened = shorten_visible_program_title(translated, title_budget)
    visible_title = f"{prefix}{compact_title}"

    # Both clients reliably render the first/only title. Lume concatenates
    # multiple language variants, so keep exactly one title in this feed.
    title_nodes[0].text = visible_title
    title_nodes[0].set("lang", "ja")
    for extra in title_nodes[1:]:
        programme.remove(extra)

    desc = programme.find("desc")
    if desc is None:
        desc = ET.Element("desc", {"lang": "ja"})
        children = list(programme)
        title_index = children.index(title_nodes[0])
        programme.insert(title_index + 1, desc)
    existing = (desc.text or "").strip()
    details = []
    if shortened:
        details.append(f"番組名：{translated}")
    if translated != original:
        details.append(f"原題：{original}")
    if details:
        desc.text = "\n".join(details) + (f"\n{existing}" if existing else "")
    return translated != original, shortened


def download_xml(name: str, url: str) -> ET.Element:
    """Download a complete XMLTV source; transient timeouts must not erase guide coverage."""
    cache_candidates = (
        ROOT / f".source-cache-{name}.xml.gz",
        ROOT / f".source-cache-{name}.xml",
    )
    for cache_path in cache_candidates:
        if cache_path.exists():
            payload = cache_path.read_bytes()
            if cache_path.suffix == ".gz":
                payload = gzip.decompress(payload)
            root = ET.fromstring(payload)
            if root.tag != "tv":
                raise RuntimeError(f"{name}: cached XMLTV root is {root.tag!r}, expected 'tv'")
            print(f"source={name} mode=cache channels={len(root.findall('channel'))}", flush=True)
            return root
    request = urllib.request.Request(url, headers={"User-Agent": "japan-iptv-epg-builder/1.0"})
    last_error = None
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                payload = response.read()
            break
        except OSError as error:
            last_error = error
            if attempt == 3:
                raise RuntimeError(f"{name}: download failed after {attempt} attempts: {error}") from error
            time.sleep(attempt * 3)
    else:  # pragma: no cover - defensive; the loop either succeeds or raises.
        raise RuntimeError(f"{name}: download failed: {last_error}")
    if url.endswith(".gz"):
        payload = gzip.decompress(payload)
    root = ET.fromstring(payload)
    if root.tag != "tv":
        raise RuntimeError(f"{name}: XMLTV root is {root.tag!r}, expected 'tv'")
    print(f"source={name} mode=network channels={len(root.findall('channel'))}", flush=True)
    return root


def programme_key(programme: ET.Element) -> tuple[str, str, str, str]:
    return (
        programme.get("channel", ""),
        programme.get("start", ""),
        programme.get("stop", ""),
        programme.findtext("title", default=""),
    )


def xmltv_timestamp(value: str) -> datetime:
    """Parse the timestamp forms used by the configured XMLTV sources."""
    compact = value.strip()
    for pattern in ("%Y%m%d%H%M%S %z", "%Y%m%d%H%M %z"):
        try:
            return datetime.strptime(compact, pattern)
        except ValueError:
            pass
    raise ValueError(f"Unsupported XMLTV timestamp: {value!r}")


def write_xmltv(root: ET.Element, stem: str) -> None:
    if hasattr(ET, "indent"):
        ET.indent(root, space="  ")
    xml_path = PUBLIC / f"{stem}.xml"
    ET.ElementTree(root).write(xml_path, encoding="utf-8", xml_declaration=True)
    with xml_path.open("rb") as source, gzip.open(PUBLIC / f"{stem}.xml.gz", "wb", compresslevel=9) as target:
        target.write(source.read())


def main() -> None:
    PUBLIC.mkdir(parents=True, exist_ok=True)
    channels: dict[str, ET.Element] = {}
    programmes: dict[str, list[ET.Element]] = defaultdict(list)
    seen_programmes: set[tuple[str, str, str, str]] = set()
    source_stats: list[dict[str, object]] = []

    for name, url in SOURCES:
        root = download_xml(name, url)
        source_channels = root.findall("channel")
        source_programmes = root.findall("programme")
        if name == "bs10-premium":
            for channel in source_channels:
                channel.set("id", "StarBS10.jp")
                display_names = channel.findall("display-name")
                if display_names:
                    display_names[0].text = "BS10プレミアム"
                else:
                    ET.SubElement(channel, "display-name", {"lang": "ja"}).text = "BS10プレミアム"
            for programme in source_programmes:
                programme.set("channel", "StarBS10.jp")
        source_stats.append(
            {"name": name, "url": url, "channels": len(source_channels), "programmes": len(source_programmes)}
        )
        for channel in source_channels:
            channel_id = channel.get("id", "")
            if channel_id and (channel_id not in channels or name == "bs10-premium"):
                channels[channel_id] = channel
        for programme in source_programmes:
            channel_id = programme.get("channel", "")
            key = programme_key(programme)
            if channel_id and key not in seen_programmes:
                programmes[channel_id].append(programme)
                seen_programmes.add(key)

    requested: dict[str, str] = {}
    display_names: dict[str, str] = {}
    fallback_titles: dict[str, str] = {}
    with MAPPING.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            playlist_id = row.get("tvg_id", "").strip()
            source_id = row.get("source_id", "").strip()
            if not playlist_id:
                continue
            requested.setdefault(playlist_id, source_id)
            display_name = row.get("display_name", "").strip()
            fallback_title = row.get("fallback_title", "").strip()
            if display_name:
                display_names.setdefault(playlist_id, display_name)
            if fallback_title:
                fallback_titles.setdefault(playlist_id, fallback_title)
    for reference_id in REFERENCE_IDS:
        requested.setdefault(reference_id, reference_id)

    now = datetime.now(timezone.utc)
    stale_source_ids: list[dict[str, str]] = []
    for source_id in sorted(FRESHNESS_REQUIRED_SOURCE_IDS):
        source_programmes = programmes.get(source_id, [])
        latest_stop = max(
            (xmltv_timestamp(item.get("stop", "")) for item in source_programmes if item.get("stop")),
            default=None,
        )
        if latest_stop is None or latest_stop <= now:
            stale_source_ids.append(
                {
                    "source_id": source_id,
                    "latest_stop": latest_stop.isoformat() if latest_stop else "missing",
                }
            )
            # Never publish expired rows, but let only this channel fall back to its
            # name: one dead source must not freeze the guide of every channel.
            programmes[source_id] = []
    if stale_source_ids:
        print(f"::warning::Channels without a current guide: {stale_source_ids}", flush=True)

    translation_requests = populate_translation_cache(programmes)

    output = ET.Element(
        "tv",
        {
            "generator-info-name": "Japan IPTV EPG cloud builder",
            "generator-info-url": "https://github.com/iptv-org/epg",
        },
    )
    missing_source_ids: list[dict[str, str]] = []
    programme_total = 0
    performer_programmes = 0
    performer_credits = 0
    translated_programmes = 0
    shortened_visible_titles = 0
    for playlist_id, source_id in requested.items():
        source_channel = channels.get(source_id) if source_id else None
        if source_channel is None:
            if source_id:
                missing_source_ids.append({"tvg_id": playlist_id, "source_id": source_id})
            channel = ET.Element("channel", {"id": playlist_id})
            ET.SubElement(channel, "display-name", {"lang": "ja"}).text = display_names.get(
                playlist_id, playlist_id
            )
        else:
            channel = copy.deepcopy(source_channel)
        channel.set("id", playlist_id)
        output.append(channel)
    fallback_channels: list[str] = []
    fallback_programmes = 0
    for playlist_id, source_id in requested.items():
        source_programmes = programmes.get(source_id, []) if source_id in channels else []
        for source_programme in source_programmes:
            programme = copy.deepcopy(source_programme)
            programme.set("channel", playlist_id)
            added_actors, performer_display_names = add_performer_metadata(programme, source_id)
            translated, shortened = localize_taiwan_title(programme, source_id, performer_display_names)
            if translated:
                translated_programmes += 1
            if shortened:
                shortened_visible_titles += 1
            if programme.find("sub-title") is not None and source_id in TAIWAN_PERFORMER_SOURCE_IDS:
                performer_programmes += 1
            performer_credits += added_actors
            output.append(programme)
            programme_total += 1
        if not source_programmes:
            fallback_channels.append(playlist_id)
            block_start = now.replace(minute=0, second=0, microsecond=0)
            fallback_title = fallback_titles.get(playlist_id, display_names.get(playlist_id, "番組情報未提供"))
            for block in range(84):
                start = block_start + timedelta(hours=block * 2)
                stop = start + timedelta(hours=2)
                programme = ET.Element(
                    "programme",
                    {
                        "channel": playlist_id,
                        "start": start.strftime("%Y%m%d%H%M%S +0000"),
                        "stop": stop.strftime("%Y%m%d%H%M%S +0000"),
                    },
                )
                ET.SubElement(programme, "title", {"lang": "ja"}).text = fallback_title
                ET.SubElement(programme, "desc", {"lang": "ja"}).text = (
                    "詳細番組表を取得できないため、チャンネル名を表示しています。"
                )
                output.append(programme)
                programme_total += 1
                fallback_programmes += 1

    channel_total = len(output.findall("channel"))
    programme_channels = {item.get("channel", "") for item in output.findall("programme")}
    no_programme_channels = sorted(set(requested) - programme_channels)
    if channel_total != len(requested) or no_programme_channels or programme_total < 5000:
        raise RuntimeError(
            "Refusing to publish incomplete guide: "
            f"channels={channel_total}/{len(requested)}, programmes={programme_total}, "
            f"no_programme_channels={no_programme_channels}"
        )

    with KODI_MAPPING.open(encoding="utf-8-sig", newline="") as handle:
        kodi_ids = {
            row.get("tvg_id", "").strip()
            for row in csv.DictReader(handle)
            if row.get("tvg_id", "").strip()
        }
    output_ids = {channel.get("id", "") for channel in output.findall("channel")}
    missing_kodi_ids = sorted(kodi_ids - output_ids)
    if missing_kodi_ids:
        raise RuntimeError(f"Refusing to publish incomplete Kodi guide: missing={missing_kodi_ids}")

    kodi_output = ET.Element("tv", dict(output.attrib))
    for element in output:
        if element.tag == "channel" and element.get("id", "") in kodi_ids:
            kodi_output.append(copy.deepcopy(element))
        elif element.tag == "programme" and element.get("channel", "") in kodi_ids:
            kodi_output.append(copy.deepcopy(element))
    kodi_channel_total = len(kodi_output.findall("channel"))
    kodi_programme_total = len(kodi_output.findall("programme"))
    kodi_programme_channels = {
        item.get("channel", "") for item in kodi_output.findall("programme")
    }
    no_kodi_programme_channels = sorted(kodi_ids - kodi_programme_channels)
    if (
        kodi_channel_total != len(kodi_ids)
        or no_kodi_programme_channels
        or kodi_programme_total < 1000
    ):
        raise RuntimeError(
            "Refusing to publish incomplete Kodi guide: "
            f"channels={kodi_channel_total}/{len(kodi_ids)}, programmes={kodi_programme_total}, "
            f"no_programme_channels={no_kodi_programme_channels}"
        )

    write_xmltv(output, "japan_iptv_epg")
    write_xmltv(kodi_output, "japan_iptv_kodi_epg")
    shutil.copyfile(KODI_PLAYLIST, PUBLIC / "japan_iptv_kodi_tv_safe.m3u")

    generated_at = datetime.now(timezone.utc).isoformat()
    status = {
        "generated_at_utc": generated_at,
        "channels": channel_total,
        "programmes": programme_total,
        "performer_programmes": performer_programmes,
        "performer_credits": performer_credits,
        "translated_programmes": translated_programmes,
        "shortened_visible_titles": shortened_visible_titles,
        "translation_requests": translation_requests,
        "missing_source_ids": missing_source_ids,
        "stale_source_ids": stale_source_ids,
        "fallback_channels": fallback_channels,
        "fallback_programmes": fallback_programmes,
        "freshness_checked_source_ids": sorted(FRESHNESS_REQUIRED_SOURCE_IDS),
        "sources": source_stats,
    }
    (PUBLIC / "status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    kodi_status = {
        "generated_at_utc": generated_at,
        "channels": kodi_channel_total,
        "programmes": kodi_programme_total,
        "adult_channels": 0,
        "source_guide": "japan_iptv_epg.xml.gz",
    }
    (PUBLIC / "kodi_status.json").write_text(
        json.dumps(kodi_status, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(status, ensure_ascii=True, indent=2))
    print(json.dumps({"kodi_guide": kodi_status}, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
