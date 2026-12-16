"""Refresh the five reassigned Taiwan adult slots without rebuilding unrelated guides."""

from __future__ import annotations

import copy
import csv
import json
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET

from build_epg import MAPPING, PUBLIC, SOURCES, download_xml, write_xmltv, xmltv_timestamp


SOURCE_NAME_BY_ID = {
    "456841": "epgpw-tw-456841",
    "456834": "epgpw-tw-456834",
    "456835": "epgpw-tw-456835",
    "456842": "epgpw-tw-456842",
}
TARGET_IDS = {
    "Taiwan3016.tw",
    "ModelMedia.tw",
    "AoShi1.tw",
    "AoShi2.tw",
    "Taiwan1023.tw",
}


def mapping_rows() -> dict[str, dict[str, str]]:
    with MAPPING.open(encoding="utf-8-sig", newline="") as handle:
        rows = {row["tvg_id"]: row for row in csv.DictReader(handle)}
    missing = TARGET_IDS - rows.keys()
    if missing:
        raise RuntimeError(f"Missing mapping rows: {sorted(missing)}")
    return {channel_id: rows[channel_id] for channel_id in TARGET_IDS}


def current_source_data(source_id: str) -> tuple[ET.Element, list[ET.Element]]:
    source_name = SOURCE_NAME_BY_ID[source_id]
    guide = download_xml(source_name, dict(SOURCES)[source_name])
    channel = next((node for node in guide.findall("channel") if node.get("id") == source_id), None)
    programmes = [node for node in guide.findall("programme") if node.get("channel") == source_id]
    now = datetime.now(timezone.utc)
    if channel is None or not programmes or not any(
        xmltv_timestamp(node.get("stop", "")) > now for node in programmes if node.get("stop")
    ):
        raise RuntimeError(f"No current XMLTV data for source {source_id}")
    programmes.sort(key=lambda node: xmltv_timestamp(node.get("start", "")))
    return channel, programmes


def fallback_programmes(channel_id: str, title: str) -> list[ET.Element]:
    start0 = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    result = []
    for block in range(84):
        start = start0 + timedelta(hours=2 * block)
        programme = ET.Element(
            "programme",
            {
                "channel": channel_id,
                "start": start.strftime("%Y%m%d%H%M%S +0000"),
                "stop": (start + timedelta(hours=2)).strftime("%Y%m%d%H%M%S +0000"),
            },
        )
        ET.SubElement(programme, "title", {"lang": "ja"}).text = title
        ET.SubElement(programme, "desc", {"lang": "ja"}).text = (
            "詳細番組表を取得できないため、チャンネル名を表示しています。"
        )
        result.append(programme)
    return result


def main() -> None:
    rows = mapping_rows()
    cached_sources: dict[str, tuple[ET.Element, list[ET.Element]]] = {}
    replacements: dict[str, tuple[ET.Element, list[ET.Element]]] = {}
    for channel_id, row in rows.items():
        source_id = row["source_id"].strip()
        display_name = row["display_name"].strip() or channel_id
        if source_id:
            if source_id not in cached_sources:
                cached_sources[source_id] = current_source_data(source_id)
            source_channel, source_programmes = cached_sources[source_id]
            channel = copy.deepcopy(source_channel)
            channel.set("id", channel_id)
            for display in list(channel.findall("display-name")):
                channel.remove(display)
            ET.SubElement(channel, "display-name", {"lang": "ja"}).text = display_name
            programmes = []
            for source_programme in source_programmes:
                programme = copy.deepcopy(source_programme)
                programme.set("channel", channel_id)
                programmes.append(programme)
        else:
            channel = ET.Element("channel", {"id": channel_id})
            ET.SubElement(channel, "display-name", {"lang": "ja"}).text = display_name
            programmes = fallback_programmes(channel_id, row["fallback_title"].strip() or display_name)
        replacements[channel_id] = channel, programmes

    root = ET.parse(PUBLIC / "japan_iptv_epg.xml").getroot()
    existing_ids = {node.get("id") for node in root.findall("channel")}
    if not TARGET_IDS <= existing_ids:
        raise RuntimeError(f"Guide is missing target IDs: {sorted(TARGET_IDS - existing_ids)}")
    output = ET.Element("tv", root.attrib)
    for channel in root.findall("channel"):
        channel_id = channel.get("id", "")
        output.append(replacements[channel_id][0] if channel_id in replacements else channel)
    for programme in root.findall("programme"):
        if programme.get("channel") not in TARGET_IDS:
            output.append(programme)
    for channel in root.findall("channel"):
        channel_id = channel.get("id", "")
        if channel_id in replacements:
            output.extend(replacements[channel_id][1])
    write_xmltv(output, "japan_iptv_epg")

    status_path = PUBLIC / "status.json"
    status = json.loads(status_path.read_text(encoding="utf-8"))
    status["programmes"] = len(output.findall("programme"))
    status["channels_refreshed_at_utc"] = datetime.now(timezone.utc).isoformat()
    status["refreshed_channel_ids"] = sorted(TARGET_IDS)
    status["reassigned_programmes"] = {
        channel_id: len(replacements[channel_id][1]) for channel_id in sorted(TARGET_IDS)
    }
    status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    print(status["programmes"], status["reassigned_programmes"])


if __name__ == "__main__":
    main()
