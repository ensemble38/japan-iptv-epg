from __future__ import annotations

import re
import sys
from pathlib import Path


GROUP_RENAMES = {
    "09 趣味・ライフ": "08 趣味・ライフ",
    "10 地域・文化": "09 地域・文化",
    "11 通販": "10 通販",
    "12 宗教": "11 宗教",
    "13 ABEMA": "12 ABEMA",
    "14 スポーツ配信": "13 スポーツ配信",
    "15 バラエティ配信": "14 バラエティ配信",
    "16 成人・年齢制限": "15 成人・年齢制限",
    "17 台湾・公開配信": "16 台湾・公開配信",
    "18 海外": "17 海外",
    "08 趣味・ライフ": "07 趣味・ライフ",
    "09 地域・文化": "08 地域・文化",
    "10 通販": "09 通販",
    "11 宗教": "10 宗教",
    "12 ABEMA": "11 ABEMA",
    "13 スポーツ配信": "12 スポーツ配信",
    "14 バラエティ配信": "13 バラエティ配信",
    "15 成人・年齢制限": "99 成人・年齢制限",
    "16 台湾・公開配信": "14 台湾・公開配信",
    "17 海外": "15 海外",
}

SPECIALIST_IDS = {
    "fastch_v2_samri",
    "fastch_v2_kids",
    "fastch_v2_goshogi",
    "ShopChannel.jp",
    "GSTV.jp@SD",
    "QVC.jp@SD",
}

ROUTE_UPDATES = {
    "http://125.227.210.55:1004/VideoInput/play.ts": "http://50.7.38.210:8072/discoverytwn_twn/playlist.m3u8",
    "http://125.227.210.55:1008/VideoInput/play.ts": "http://31.43.191.125:8080/live/restream/restream/158781.ts",
    "http://125.227.210.55:1036/VideoInput/play.ts": "https://d2jc41c1shgcol.cloudfront.net/live/tvbsnewsqt/playlist.m3u8",
    "http://125.227.210.55:1038/VideoInput/play.ts": "http://best-8k.org:80/live/dtv2024_800910/zR4XazRG/283901.ts",
    "http://125.227.210.55:3018/VideoInput/play.ts": "http://211.72.174.95:8112/0.ts",
    "http://125.227.210.55:3049/VideoInput/play.ts": "http://211.72.174.95:8113/0.ts",
    "http://125.227.210.55:3024/VideoInput/play.ts": "http://211.72.174.95:8116/0.ts",
}

SOURCE_UPDATES = {
    "GreenChannel.jp": "https://ensemble38.github.io/japan-iptv-epg/greenchannel.m3u8",
    # The native HLS route intermittently returns 403.  Keep the continuously
    # verified TS feed and force capable players to treat it as an endless
    # realtime stream through SOURCE_HEADERS below.
    "Taiwan3016.tw": "http://15.204.105.50:25461/live/G2s9zK2n9m/xDtwVfWM8T/85.ts",
    "CartoonNetworkAsia.sg@Taiwan": "http://50.7.38.210:8072/momo1_twn/playlist.m3u8",
    "HBOAsia.sg@Taiwan": "http://88.212.15.50/live/test_hbo_hd_hevc/playlist.m3u8",
    "CNBCAsia.sg@Taiwan": "https://amg01079-nbcuuk-amg01079c2-samsung-gb-1258.playouts.now.amagi.tv/playlist.m3u8",
    "CinemaxAsia.sg@Taiwan": "http://50.7.38.210:8072/cinemax_twn/playlist.m3u8",
    "rch_100": "https://igo-shogi-jp.fast.rakuten.tv/v1/master/0547f18649bd788bec7b67b746e47670f558b6b2/production-hls-aes128-rchannels-12-playout/master.m3u8?ads.country=jp&ads.custom_device_type=r_channels&ads.language=ja&ads.rtv_channel_name=igoshogieu&ads.rtv_content_id=12&ads.stream_type=hlslinear&channel_id=12&publishing_platform_id=16&tenant_identifier=rchannels",
    "rch_86": "https://pet-jp.fast.rakuten.tv/v1/master/0547f18649bd788bec7b67b746e47670f558b6b2/production-hls-aes128-rchannels-18-playout/master.m3u8?ads.country=jp&ads.custom_device_type=r_channels&ads.language=ja&ads.rtv_channel_name=peteu&ads.rtv_content_id=18&ads.stream_type=hlslinear&channel_id=18&publishing_platform_id=16&tenant_identifier=rchannels",
    "FTVNews.tw": "http://38.64.72.148:80/hls/modn/list/4012/chunklist1.m3u8?blog.ntnas.top",
    "SanlihTaiwanChannel.tw": "http://50.7.38.210:8072/sanlitaiwan/playlist.m3u8",
    "VideolandSports.tw": "http://50.7.38.210:8072/videolandsport/playlist.m3u8",
    "CTiEntertainment.tw": "http://50.7.38.210:8072/ctient/playlist.m3u8",
    "rch_37": "https://deep-nagoya-tv-jp.fast.rakuten.tv/v1/master/0547f18649bd788bec7b67b746e47670f558b6b2/production-hls-aes128-rchannels-9-playout/master.m3u8?ads.country=jp&ads.custom_device_type=r_channels&ads.language=ja&ads.rtv_channel_name=nagoyatveu&ads.rtv_content_id=9&ads.stream_type=hlslinear&channel_id=9&publishing_platform_id=16&tenant_identifier=rchannels",
    "rch_98": "https://sexy-entertainment-jp.fast.rakuten.tv/v1/master/0547f18649bd788bec7b67b746e47670f558b6b2/production-hls-aes128-rchannels-5-playout/master.m3u8?ads.country=jp&ads.custom_device_type=r_channels&ads.language=ja&ads.rtv_channel_name=sexyentermeeu&ads.rtv_content_id=5&ads.stream_type=hlslinear&channel_id=5&publishing_platform_id=16&tenant_identifier=rchannels",
    "rch_59": "https://mens-neco-jp.fast.rakuten.tv/v1/master/0547f18649bd788bec7b67b746e47670f558b6b2/production-hls-aes128-rchannels-4-playout/master.m3u8?ads.country=jp&ads.custom_device_type=r_channels&ads.language=ja&ads.rtv_channel_name=mensnecoeu&ads.rtv_content_id=4&ads.stream_type=hlslinear&channel_id=4&publishing_platform_id=16&tenant_identifier=rchannels",
    "rch_42": "https://adult-movies-jp.fast.rakuten.tv/v1/master/0547f18649bd788bec7b67b746e47670f558b6b2/production-hls-aes128-rchannels-3-playout/master.m3u8?ads.country=jp&ads.custom_device_type=r_channels&ads.language=ja&ads.rtv_channel_name=adultmovieeu&ads.rtv_content_id=3&ads.stream_type=hlslinear&channel_id=3&publishing_platform_id=16&tenant_identifier=rchannels",
    "rch_41": "https://gravure-jp.fast.rakuten.tv/v1/master/0547f18649bd788bec7b67b746e47670f558b6b2/production-hls-aes128-rchannels-2-playout/master.m3u8?ads.country=jp&ads.custom_device_type=r_channels&ads.language=ja&ads.rtv_channel_name=idolgravureeu&ads.rtv_content_id=2&ads.stream_type=hlslinear&channel_id=2&publishing_platform_id=16&tenant_identifier=rchannels",
    "rch_40": "https://shigeki-strong-jp.fast.rakuten.tv/v1/master/0547f18649bd788bec7b67b746e47670f558b6b2/production-hls-aes128-rchannels-1-playout/master.m3u8?ads.country=jp&ads.custom_device_type=r_channels&ads.language=ja&ads.rtv_channel_name=shigekistrongeu&ads.rtv_content_id=1&ads.stream_type=hlslinear&channel_id=1&publishing_platform_id=16&tenant_identifier=rchannels",
    "TVBSG.tw": "http://50.7.38.210:8072/tvbshuanle_twn/playlist.m3u8",
    # The retired CloudFront HLS now returns 403. Japan CGNTV's current live page
    # embeds this official YouTube channel; it is only resolvable while the station is live.
    "CGNTVJapan.jp@SD": "https://www.youtube.com/channel/UCtmf6YK4fCCOzlPWcbQvITw/live",
}

SOURCE_HEADERS = {
    # The server advertises Content-Length: 0 on this endless TS stream.  Kodi
    # must bypass its cURL path and buffer it as a realtime FFmpeg stream;
    # VLC should reconnect and keep a larger network buffer.
    "Taiwan3016.tw": [
        "#EXTVLCOPT:http-reconnect=true",
        "#EXTVLCOPT:network-caching=5000",
        "#KODIPROP:inputstream=inputstream.ffmpegdirect",
        "#KODIPROP:mimetype=video/mp2t",
        "#KODIPROP:inputstream.ffmpegdirect.open_mode=ffmpeg",
        "#KODIPROP:inputstream.ffmpegdirect.is_realtime_stream=true",
        "#KODIPROP:inputstream.ffmpegdirect.stream_mode=timeshift",
    ],
}

NEW_CHANNELS = [
    (
        '#EXTINF:-1 tvg-id="rch_47" tvg-name="日テレNEWS" tvg-chno="CH 104" '
        'tvg-logo="https://channel.rakuten.co.jp/service/img/logo/chlogo-with-number/104_ntvnews.png" '
        'group-title="04 ニュース・天気",日テレNEWS（公開配信）',
        "https://cdn-apne1.tsv2.amagi.tv/linear/amg01287-rakutentvjapan-news1hlscmaf-rakutenjp/playlist.m3u8",
    ),
    (
        '#EXTINF:-1 tvg-id="rch_115" tvg-name="MBSニュース" tvg-chno="CH 106" '
        'tvg-logo="https://channel.rakuten.co.jp/service/img/logo/chlogo-with-number/106_mbs.png" '
        'group-title="04 ニュース・天気",MBSニュース（公開配信）',
        "https://cdn-uw2-prod.tsv2.amagi.tv/linear/amg01287-rakutentvjapan-news5-cmaf-rakutenjp/playlist.m3u8",
    ),
]

ADULT_BLOCKS = [
    [
        '#EXTINF:-1 tvg-id="rch_59" tvg-name="おとなの歓楽街 by MEN\'S NECO" tvg-chno="AD952" '
        'group-title="99 成人・年齢制限",おとなの歓楽街 by MEN\'S NECO（国内・12秒A/V確認済）',
        "https://cdn-apne1.tsv2.amagi.tv/linear/amg01287-rakutentvjapan-rchannelmensnecohlscmaf-rakutenjp/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="rch_42" tvg-name="映画（R15+）" tvg-chno="AD953" '
        'tvg-logo="https://channel.rakuten.co.jp/service/img/logo/chlogo-with-number/243_r-15movie.png" '
        'group-title="99 成人・年齢制限",映画（R15+）（国内・12秒A/V確認済）',
        "https://cdn-apne1.tsv2.amagi.tv/linear/amg01287-rakutentvjapan-movie2cmaf-rakutenjp/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="rch_41" tvg-name="アイドル・グラビア" tvg-chno="AD954" '
        'tvg-logo="https://channel.rakuten.co.jp/service/img/logo/chlogo-with-number/241_gravure.png" '
        'group-title="99 成人・年齢制限",アイドル・グラビア（国内・12秒A/V確認済）',
        "https://cdn-apne1.tsv2.amagi.tv/linear/amg01287-rakutentvjapan-gravurecmaf-rakutenjp/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="rch_40" tvg-name="刺激ストロング" tvg-chno="AD955" '
        'tvg-logo="https://channel.rakuten.co.jp/service/img/logo/chlogo-with-number/242_shigekistrong.png" '
        'group-title="99 成人・年齢制限",刺激ストロング（国内・12秒A/V確認済）',
        "https://cdn-apne1.tsv2.amagi.tv/linear/amg01287-rakutentvjapan-shigekicmaf-rakutenjp/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="BabesTV.cz" tvg-name="Babes TV" tvg-chno="AD929" '
        'tvg-logo="https://epg.iptvx.one/picons/babes-tv.png" group-title="99 成人・年齢制限",'
        'Babes TV（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://88.212.7.11/live/test_basbes_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="BrazzersTVEurope.nl" tvg-name="Brazzers TV Europe" tvg-chno="AD930" '
        'tvg-logo="https://epg.iptvx.one/picons/brazzers.png" group-title="99 成人・年齢制限",'
        'Brazzers TV Europe（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://88.212.7.11/live/test_brazzers_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="ExtasyTV.cz" tvg-name="Extasy TV" tvg-chno="AD931" '
        'tvg-logo="https://epg.iptvx.one/picons/extasytv.png" group-title="99 成人・年齢制限",'
        'Extasy TV（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://88.212.7.11/live/test_extasy_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="DesireTV.int" tvg-name="Desire" tvg-chno="AD932" '
        'tvg-logo="http://epg.one/img2/3164.png" group-title="99 成人・年齢制限",'
        'Desire（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://88.212.7.11/live/test_desire_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="EroXHD.nl" tvg-name="EroX HD" tvg-chno="AD933" '
        'tvg-logo="https://epg.iptvx.one/picons/erox-ua.png" group-title="99 成人・年齢制限",'
        'EroX HD（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://88.212.7.11/live/test_erox_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="EroXXXHD.nl" tvg-name="EroXXX HD" tvg-chno="AD934" '
        'tvg-logo="https://epg.iptvx.one/picons/eroxxxhd.png" group-title="99 成人・年齢制限",'
        'EroXXX HD（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://212.102.38.45/live/test_eroxxx_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="DorcelTV.fr" tvg-name="Dorcel TV" tvg-chno="AD935" '
        'tvg-logo="https://epg.iptvx.one/picons/dorcel.png" group-title="99 成人・年齢制限",'
        'Dorcel TV（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://88.212.7.11/live/test_dorcel_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="LeoTV.cz" tvg-name="Leo TV" tvg-chno="AD936" '
        'tvg-logo="https://epg.iptvx.one/picons/leo-tv-xxx.png" group-title="99 成人・年齢制限",'
        'Leo TV（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://88.212.7.11/live/test_leo_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="LeoTVGold.cz" tvg-name="Leo TV Gold" tvg-chno="AD937" '
        'tvg-logo="https://epg.iptvx.one/picons/leo-tv-xxx.png" group-title="99 成人・年齢制限",'
        'Leo TV Gold（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://88.212.7.11/live/test_leogold_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="RealityKingsTV.us" tvg-name="Reality Kings TV" tvg-chno="AD938" '
        'tvg-logo="https://epg.iptvx.one/picons/reality-kings.png" group-title="99 成人・年齢制限",'
        'Reality Kings TV（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://88.212.7.11/live/test_realitykings_sd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="Dusk.nl" tvg-name="Dusk" tvg-chno="AD939" '
        'tvg-logo="https://www.lyngsat.com/logo/tv/dd/dusk-tv-nl.svg" group-title="99 成人・年齢制限",'
        'Dusk（海外・12秒A/V・ロゴ確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://88.212.7.11/live/test_dusk_sd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="PornClassic.br" tvg-name="Porn Classic" tvg-chno="AD940" '
        'group-title="99 成人・年齢制限",Porn Classic（海外・12秒A/V・ロゴ確認済）',
        "http://200.194.238.229:8383/live/pornclassic/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="PrivateTV.nl" tvg-name="Private TV" tvg-chno="AD941" '
        'tvg-logo="https://epg.iptvx.one/picons/private-tv.png" group-title="99 成人・年齢制限",'
        'Private TV（海外・12秒A/V・ロゴ確認済）',
        "http://77.46.130.252:99/private",
    ],
    [
        '#EXTINF:-1 tvg-id="Taiwan1023.tw" tvg-name="台湾1023" tvg-chno="AD942" '
        'group-title="99 成人・年齢制限",台湾1023（局名未確定・直TS・12秒A/V確認済）',
        "http://125.227.210.55:1023/VideoInput/play.ts",
    ],
    [
        '#EXTINF:-1 tvg-id="JingYanAdultMovie.tw" tvg-name="驚豔成人電影台" tvg-chno="AD943" '
        'group-title="99 成人・年齢制限",驚豔台（台湾・別ホスト予備）',
        "http://128.14.206.166/pull-f5.flive.douyincdn.com/live/jyt.flv",
    ],
    [
        '#EXTINF:-1 tvg-id="RealityKingsTV.us" tvg-name="Reality Kings TV" tvg-chno="AD944" '
        'tvg-logo="https://epg.iptvx.one/picons/reality-kings.png" group-title="99 成人・年齢制限",'
        'Reality Kings TV（海外・別IP予備・12秒A/V確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://212.102.38.45/live/test_realitykings_sd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="BrazzersTVEurope.nl" tvg-name="Brazzers TV Europe" tvg-chno="AD945" '
        'tvg-logo="https://epg.iptvx.one/picons/brazzers.png" group-title="99 成人・年齢制限",'
        'Brazzers TV Europe（海外・別IP予備・12秒A/V確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://212.102.38.45/live/test_brazzers_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="DesireTV.int" tvg-name="Desire" tvg-chno="AD946" '
        'tvg-logo="http://epg.one/img2/3164.png" group-title="99 成人・年齢制限",'
        'Desire（海外・別IP予備・12秒A/V確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://212.102.38.45/live/test_desire_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="ExtasyTV.cz" tvg-name="Extasy TV" tvg-chno="AD947" '
        'tvg-logo="https://epg.iptvx.one/picons/extasytv.png" group-title="99 成人・年齢制限",'
        'Extasy TV（海外・別IP予備・12秒A/V確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://212.102.38.45/live/test_extasy_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="DorcelTV.fr" tvg-name="Dorcel TV" tvg-chno="AD948" '
        'tvg-logo="https://epg.iptvx.one/picons/dorcel.png" group-title="99 成人・年齢制限",'
        'Dorcel TV（海外・別IP予備・12秒A/V確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://212.102.38.45/live/test_dorcel_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="EroXHD.nl" tvg-name="EroX HD" tvg-chno="AD949" '
        'tvg-logo="https://epg.iptvx.one/picons/erox-ua.png" group-title="99 成人・年齢制限",'
        'EroX HD（海外・別IP予備・12秒A/V確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://212.102.38.45/live/test_erox_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="BabesTV.cz" tvg-name="Babes TV" tvg-chno="AD950" '
        'tvg-logo="https://epg.iptvx.one/picons/babes-tv.png" group-title="99 成人・年齢制限",'
        'Babes TV（海外・別IP予備・12秒A/V確認済）',
        "#EXTVLCOPT:http-user-agent=SmartTV",
        "#KODIPROP:inputstream.adaptive.stream_headers=User-Agent=SmartTV",
        "http://212.102.38.45/live/test_basbes_hd_hevc/playlist.m3u8",
    ],
    [
        '#EXTINF:-1 tvg-id="DorcelTV.fr" tvg-name="Dorcel TV" tvg-chno="AD951" '
        'tvg-logo="https://epg.iptvx.one/picons/dorcel.png" group-title="99 成人・年齢制限",'
        'Dorcel TV（海外・別配信元予備・12秒A/V・ロゴ確認済）',
        "http://77.46.130.252:99/dorcel",
    ],
]


TAIWAN_HINET_CHANNELS = [
    ("KBSWorld.kr", "KBS World", "1025", "KBS World（ロゴ・番組照合済）"),
    ("FTVNews.tw", "民視新聞台HD", "3017", "民視新聞台HD（ロゴ確認済）"),
    ("TTV.tw", "台視HD", "3018", "台視HD（主回線・ロゴ確認済）"),
    ("SanlihTaiwanChannel.tw", "三立台灣台", "3020", "三立台灣台（ロゴ確認済）"),
    ("CinemaxAsia.sg@Taiwan", "Cinemax", "1001", "Cinemax（台湾回線・ロゴ確認済）"),
    ("CNBCAsia.sg@Taiwan", "CNBC Europe", "1002", "CNBC（欧州版）"),
    ("HBOAsia.sg@Taiwan", "HBO HD", "1003", "HBO HD（チェコ版）"),
    ("DiscoveryAsia.sg@Taiwan", "Discovery Asia HD", "1004", "Discovery Asia HD（アジア回線・台湾番組照合済・途中切断あり）"),
    ("VideolandSports.tw", "緯來體育台HD", "1005", "緯來體育台HD（ロゴ確認済）"),
    ("TTV.tw", "台視HD", "1008", "台視HD（予備・別配信元・局ロゴ・映像・音声確認済）"),
    ("TVBSNews.tw", "TVBS新聞台HD", "1036", "TVBS新聞台HD（ロゴ確認済）"),
    ("TVBS.tw", "TVBS HD", "1038", "TVBS HD（別配信元・局ロゴ・映像・音声確認済）"),
    ("SETNews.tw", "三立新聞台", "3022", "三立新聞台（ロゴ確認済）"),
    ("PTS.tw", "公視HD", "3024", "公視HD（ロゴ確認済）"),
    ("CNNInternational.us@Taiwan", "CNN International HD", "3026", "CNN International HD（番組表照合済）"),
    ("CartoonNetworkAsia.sg@Taiwan", "Cartoon Network", "3027", "Cartoon Network（台湾・卡通頻道）"),
    ("CTiEntertainment.tw", "中天娛樂台HD", "3044", "中天娛樂台HD（ロゴ確認済）"),
    ("TVBSG.tw", "TVBS歡樂台HD", "3047", "TVBS歡樂台HD（ロゴ確認済）"),
    ("CTV.tw", "中視HD", "3049", "中視HD（ロゴ確認済）"),
]

CID_CHANNELS = [
    ("WOWOWCinema.jp", "WOWOWシネマ", "bs07", "02 BS", False),
    ("StarBS10.jp", "BS10プレミアム", "bs08", "02 BS", False),
    ("WOWOWPrime.jp", "WOWOWプライム", "bs12", "02 BS", False),
    ("GreenChannel.jp", "グリーンチャンネル", "bs14", "02 BS", False),
    ("Animax.in", "アニマックス", "bs15", "02 BS", False),
    ("JSPORTS1.jp", "J SPORTS 1", "bs18", "02 BS", False),
    ("JSPORTS2.jp", "J SPORTS 2", "bs19", "02 BS", False),
    ("WOWOWLive.jp", "WOWOWライブ", "bs20", "02 BS", False),
    ("JSPORTS3.jp", "J SPORTS 3", "bs21", "02 BS", False),
    ("JSPORTS4.jp", "J SPORTS 4", "bs22", "02 BS", False),
    ("NihonEigaSenmonChannel.jp", "日本映画専門チャンネル", "bs23", "02 BS", False),
    ("DisneyChannel.jp", "ディズニー・チャンネル", "bs24", "02 BS", False),
    ("FishingVision.jp", "釣りビジョン", "bs25", "02 BS", False),
    ("SpaceShowerTV.jp", "スペースシャワーTV", "bs26", "02 BS", False),
    ("BSShochikuTokyu.jp", "J:COM BS", "bs31", "02 BS", False),
    ("SkyA.jp", "スカイA", "cs01", "03 CS・専門", False),
    ("NitteleGPlus.jp", "日テレジータス", "cs02", "03 CS・専門", False),
    ("GolfNetwork.jp", "ゴルフネットワーク", "cs03", "03 CS・専門", False),
    ("JidaigekiSenmonChannel.jp", "時代劇専門チャンネル", "cs04", "03 CS・専門", False),
    ("HomeDramaChannel.jp", "ホームドラマチャンネル", "cs05", "03 CS・専門", False),
    ("MusicJapanTV.jp", "ミュージック・ジャパンTV", "cs06", "03 CS・専門", False),
    ("KidsStation.jp", "キッズステーション", "cs07", "03 CS・専門", False),
    ("DiscoveryChannelSoutheastAsia.sg@Japan", "ディスカバリーチャンネル", "cs08", "03 CS・専門", False),
    ("History.jp", "ヒストリーチャンネル", "cs09", "03 CS・専門", False),
    ("NationalGeographic.jp", "ナショナル ジオグラフィック", "cs10", "03 CS・専門", False),
    ("TBSNewsCS.jp", "TBS NEWS", "cs11", "03 CS・専門", False),
    ("TABIChannel.jp", "旅チャンネル", "cs12", "03 CS・専門", False),
    ("KayoPops.jp", "歌謡ポップスチャンネル", "cs13", "03 CS・専門", False),
    ("MoviePlus.jp", "ムービープラス", "cs14", "03 CS・専門", False),
    ("BBCNews.uk@AsiaPacific", "BBCニュース", "cs15", "03 CS・専門", False),
    ("CNNj.jp", "CNNj", "cs16", "03 CS・専門", False),
    ("GAORASPORTS.jp", "GAORA SPORTS", "cs17", "03 CS・専門", False),
    ("MTV.jp", "MTV", "cs18", "03 CS・専門", False),
    ("LaLaTV.jp", "女性チャンネル♪LaLa TV", "cs19", "03 CS・専門", False),
    ("FamilyGekijyo.jp", "ファミリー劇場", "cs20", "03 CS・専門", False),
    ("MONDOTV.jp", "MONDO TV", "cs21", "03 CS・専門", False),
    ("EiseiGekijo.jp", "衛星劇場", "cs22", "03 CS・専門", False),
    ("DisneyJunior.jp", "ディズニージュニア", "cs23", "03 CS・専門", False),
    ("AnimalPlanet.jp", "アニマルプラネット", "cs24", "03 CS・専門", False),
    ("CartoonNetwork.jp", "カートゥーン ネットワーク", "cs25", "03 CS・専門", False),
    ("FujiTVNEXT.jp", "フジテレビNEXT", "cs26", "03 CS・専門", False),
    ("ToeiChannel.jp", "東映チャンネル", "cs27", "03 CS・専門", False),
    ("TAKARAZUKASKYSTAGE.jp", "TAKARAZUKA SKY STAGE", "cs28", "03 CS・専門", False),
    ("ChannelGinga.jp", "チャンネル銀河", "cs29", "03 CS・専門", False),
    ("rch_86", "ワンニャンチャンネル", "rch_86", "07 趣味・ライフ", False),
    ("rch_100", "囲碁・将棋ライト (Rチャンネル)", "rch_100", "03 CS・専門", False),
    ("rch_98", "セクシーエンタメチャンネル", "rch_98", "99 成人・年齢制限", True),
]


def tvg_id(extinf: str) -> str:
    match = re.search(r'tvg-id="([^"]+)"', extinf)
    return match.group(1) if match else ""


def group_name(extinf: str) -> str:
    match = re.search(r'group-title="([^"]+)"', extinf)
    return match.group(1) if match else "99 その他"


def organize(path: Path) -> None:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    header: list[str] = []
    blocks: list[list[str]] = []
    index = 0
    while index < len(lines) and not lines[index].startswith("#EXTINF"):
        header.append(lines[index])
        index += 1
    while index < len(lines):
        if not lines[index].startswith("#EXTINF"):
            raise ValueError(f"Unexpected playlist line {index + 1} in {path}: {lines[index]!r}")
        block = [lines[index]]
        index += 1
        while index < len(lines) and not lines[index].startswith("#EXTINF"):
            block.append(lines[index])
            index += 1
        if not any(line and not line.startswith("#") for line in block[1:]):
            raise ValueError(f"Missing URL for {block[0]!r} in {path}")
        blocks.append(block)

    existing_ids = {tvg_id(block[0]) for block in blocks}
    for extinf, url in NEW_CHANNELS:
        if tvg_id(extinf) not in existing_ids:
            blocks.append([extinf, url])

    existing_urls = {
        line
        for block in blocks
        for line in block[1:]
        if line and not line.startswith("#")
    }
    for playlist_id, name, port, label in TAIWAN_HINET_CHANNELS:
        url = f"http://125.227.210.55:{port}/VideoInput/play.ts"
        if url in existing_urls or ROUTE_UPDATES.get(url) in existing_urls or SOURCE_UPDATES.get(playlist_id) in existing_urls:
            continue
        extinf = (
            f'#EXTINF:-1 tvg-id="{playlist_id}" tvg-name="{name}" tvg-chno="TW{port}" '
            f'group-title="14 台湾・公開配信",{label}'
        )
        blocks.append([extinf, url])
        existing_urls.add(url)

    tv_safe = "safe" in path.name.casefold() or path.name == "kodi_playlist.m3u"
    existing_ids = {tvg_id(block[0]) for block in blocks}
    for playlist_id, name, cid, group, adult_only in CID_CHANNELS:
        if adult_only and tv_safe:
            continue
        if playlist_id in existing_ids:
            continue
        extinf = (
            f'#EXTINF:-1 tvg-id="{playlist_id}" tvg-name="{name}" '
            f'group-title="{group}",{name}'
        )
        blocks.append([extinf, f"https://ri.shinori.my.id/pxx.php?shk_cid={cid}"])
        existing_ids.add(playlist_id)

    if not tv_safe:
        existing_urls = {
            line
            for block in blocks
            for line in block[1:]
            if line and not line.startswith("#")
        }
        for block in ADULT_BLOCKS:
            url = next(line for line in block[1:] if line and not line.startswith("#"))
            if url not in existing_urls and SOURCE_UPDATES.get(tvg_id(block[0])) not in existing_urls:
                blocks.append(block.copy())
                existing_urls.add(url)

    for block in blocks:
        playlist_id = tvg_id(block[0])
        url = next(line for line in block[1:] if line and not line.startswith("#"))
        replacement = ROUTE_UPDATES.get(url) or SOURCE_UPDATES.get(playlist_id)
        if replacement:
            headers = SOURCE_HEADERS.get(playlist_id, [])
            block[:] = [line for line in block if line.startswith("#") and line not in headers]
            block.extend(headers)
            block.append(replacement)
        if playlist_id == "CGNTVJapan.jp@SD":
            block[0] = block[0].replace(
                "CGNTV Japan (1080p)", "CGNTV Japan（公式YouTube・配信時のみ）"
            )

    for block in blocks:
        extinf = block[0]
        if tvg_id(extinf) in SPECIALIST_IDS:
            extinf = re.sub(r'group-title="[^"]+"', 'group-title="03 CS・専門"', extinf)
        else:
            for old, new in GROUP_RENAMES.items():
                extinf = extinf.replace(f'group-title="{old}"', f'group-title="{new}"')
        block[0] = extinf

    blocks.sort(key=lambda block: (int(group_name(block[0]).split()[0]),))

    channel_count = len(blocks)
    adult_count = sum(group_name(block[0]) == "99 成人・年齢制限" for block in blocks)
    header = [
        re.sub(r"channels=\d+ adult-group=\d+", f"channels={channel_count} adult-group={adult_count}", line)
        for line in header
    ]
    notes = [
        (
            "#NOTE:2026-10-25 added verified official public NTV NEWS and MBS NEWS feeds; "
            "created 03 CS-specialist group and sorted all category prefixes numerically."
        ),
        (
            "#NOTE:2026-10-25 added 44 BS/CS subscription channels after sequential A/V decode; "
            "no free/paid filter was applied."
        ),
        (
            "#NOTE:2026-10-25 added distinct live R-channel feeds for pets, igo/shogi and adult entertainment; "
            "the adult feed remains full-playlist-only."
        ),
        (
            "#NOTE:2026-10-25 re-dug adult sources without content-category filtering: added 15 live routes "
            "and 8 verified backup routes after 12-second A/V decode and visual channel checks; Kodi stays adult-free."
        ),
        (
            "#NOTE:2026-11-01 full 205-entry health audit completed; replaced R-channel relay URLs for "
            "igo/shogi, pets and adult entertainment with verified direct HLS feeds. CGNTV Japan now points "
            "to its official YouTube live page because the retired CloudFront HLS returns 403."
        ),
        (
            "#NOTE:2026-11-01 identified and added 18 distinct HiNet Taiwan channels plus one exact "
            "TTV HD backup after A/V decode and logo checks; port 1008 matched port 3018 over 35/35 frames."
        ),
        (
            "#NOTE:2026-11-01 restored four verified R-channel age-restricted feeds to the full playlist; "
            "they remain excluded from the Kodi TV-safe playlist."
        ),
    ]
    if tv_safe:
        notes.append(
            "#NOTE:2026-10-25 Kodi playlist and EPG refreshed after the adult-source revalidation; "
            "all adult routes remain excluded from the TV-safe outputs."
        )
    for note in notes:
        if note not in header:
            header.append(note)

    output = header + [line for block in blocks for line in block]
    path.write_text("\n".join(output) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: organize_playlists.py PLAYLIST [PLAYLIST ...]")
    for name in sys.argv[1:]:
        organize(Path(name))
