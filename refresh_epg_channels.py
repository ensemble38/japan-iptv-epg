"""Refresh specific channel mappings in the published XMLTV guides."""

import copy
import csv
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

from build_epg import MAPPING, PUBLIC, SOURCES, download_xml, write_xmltv, xmltv_timestamp


SOURCE_BY_CHANNEL = {
    "KBSWorld.kr": "epgshare-sg1",
    "CinemaxAsia.sg@Taiwan": "epgshare-sg1",
    "CNBCAsia.sg@Taiwan": "epgshare-sg1",
    "HBOAsia.sg@Taiwan": "epgshare-sg1",
    "CNNInternational.us@Taiwan": "epgshare-sg1",
    "CartoonNetworkAsia.sg@Taiwan": "epgshare-sg1",
}


def read_updates(channel_ids):
    with MAPPING.open(encoding="utf-8-sig", newline="") as handle:
        mapped_rows = {row["tvg_id"]: row for row in csv.DictReader(handle)}
    now = datetime.now(timezone.utc)
    source_urls = dict(SOURCES)
    updates = {}
    source_guides = {}
    for channel_id in channel_ids:
        source_name = SOURCE_BY_CHANNEL[channel_id]
        source_id = mapped_rows[channel_id]["source_id"]
        display_name = mapped_rows[channel_id]["display_name"].strip() or channel_id
        if source_name not in source_guides:
            source_guides[source_name] = download_xml(source_name, source_urls[source_name])
        guide = source_guides[source_name]
        channels = [node for node in guide.findall("channel") if node.get("id") == source_id]
        programmes = []
        for node in guide.findall("programme"):
            if node.get("channel") != source_id:
                continue
            start = xmltv_timestamp(node.get("start", ""))
            stop = xmltv_timestamp(node.get("stop", ""))
            if start is not None and stop is not None and start < stop:
                programmes.append(node)
        if len(channels) != 1 or not any(
            xmltv_timestamp(node.get("stop")) > now for node in programmes if node.get("stop")
        ):
            raise RuntimeError(f"{source_name}: missing current XMLTV data for {source_id}")
        programmes.sort(key=lambda node: xmltv_timestamp(node.get("start", "")))
        channel = copy.deepcopy(channels[0])
        channel.set("id", channel_id)
        for node in list(channel.findall("display-name")):
            channel.remove(node)
        ET.SubElement(channel, "display-name", {"lang": "ja"}).text = display_name
        programmes = [copy.deepcopy(programme) for programme in programmes]
        for programme in programmes:
            programme.set("channel", channel_id)
        updates[channel_id] = (channel, programmes)
    return updates


def refresh_guide(stem, updates):
    guide = ET.parse(PUBLIC / f"{stem}.xml").getroot()
    existing_ids = {node.get("id") for node in guide.findall("channel")}
    if not updates.keys() <= existing_ids:
        raise RuntimeError(f"{stem}: selected channels absent from the published guide")
    changed = ET.Element("tv", guide.attrib)
    programmes_by_channel = defaultdict(list)
    for programme in guide.findall("programme"):
        programmes_by_channel[programme.get("channel")].append(programme)
    for channel in guide.findall("channel"):
        channel_id = channel.get("id")
        changed.append(updates[channel_id][0] if channel_id in updates else channel)
    for channel in changed.findall("channel"):
        channel_id = channel.get("id")
        programmes = updates[channel_id][1] if channel_id in updates else programmes_by_channel[channel_id]
        changed.extend(programmes)
    return changed


def main():
    channel_ids = set(sys.argv[1:])
    if not channel_ids or channel_ids - SOURCE_BY_CHANNEL.keys():
        raise SystemExit("Specify supported playlist IDs for the XMLTV refresh")
    updates = read_updates(sorted(channel_ids))
    for stem, status_file in (
        ("japan_iptv_epg", "status.json"),
        ("japan_iptv_kodi_epg", "kodi_status.json"),
    ):
        guide = refresh_guide(stem, updates)
        write_xmltv(guide, stem)
        status_path = PUBLIC / status_file
        status = json.loads(status_path.read_bytes())
        status["programmes"] = len(guide.findall("programme"))
        status["channels_refreshed_at_utc"] = datetime.now(timezone.utc).isoformat()
        status["refreshed_channel_ids"] = sorted(updates)
        if "missing_source_ids" in status:
            status["missing_source_ids"] = [row for row in status["missing_source_ids"] if row["tvg_id"] not in updates]
        if "fallback_channels" in status:
            status["fallback_channels"] = [channel_id for channel_id in status["fallback_channels"] if channel_id not in updates]
            fallback_ids = set(status["fallback_channels"])
            status["fallback_programmes"] = sum(
                item.get("channel") in fallback_ids for item in guide.findall("programme")
            )
        status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
        print(stem, status["programmes"], {channel_id: len(pair[1]) for channel_id, pair in updates.items()})


if __name__ == "__main__":
    main()
