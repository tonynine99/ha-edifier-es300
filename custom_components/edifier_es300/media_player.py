from __future__ import annotations

from typing import Any

from edifier_es300 import EqPreset
from homeassistant.components.media_player import (
    BrowseMedia,
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import EdifierES300Coordinator, build_device_info

LOCAL_PLAYER = "media_player.local_audio"
SOUND_MODE_MAP = {
    "Classic": EqPreset.CLASSIC,
    "Monitor": EqPreset.MONITOR,
    "Game": EqPreset.GAME,
    "Vocal": EqPreset.VOCAL,
    "Customized": EqPreset.CUSTOMIZED,
}
REV_SOUND_MODE = {0: "Classic", 1: "Monitor", 2: "Game", 3: "Vocal", 4: "Customized"}
SRC_MAP = {
    "filesystem": "Local",
    "spotify": "Spotify",
    "ytmusic": "YouTube Music",
    "apple_music": "Apple Music",
    "deezer": "Deezer",
    "tidal": "Tidal",
    "qobuz": "Qobuz",
    "plex": "Plex",
    "jellyfin": "Jellyfin",
    "subsonic": "Subsonic",
}


def _normalize_image_url(raw: Any) -> str | None:
    if not raw:
        return None
    url = str(raw).strip()
    if not url or url.startswith("/api/media_player_proxy/"):
        return None
    if url.startswith(("http://", "https://")):
        return url
    return f"http://127.0.0.1:8123{url}" if url.startswith("/") else f"http://{url}"


def _parse_stream(st: str, station: str | None) -> tuple[str | None, str | None]:
    raw = st.strip()
    if not raw or (station and raw.casefold() == station.strip().casefold()):
        return None, None
    if " - " in raw:
        a, t = raw.split(" - ", 1)
        return a.strip() or None, t.strip() or None
    return None, raw


def _artists(raw: Any) -> str | None:
    if not isinstance(raw, list):
        return None
    names = [
        str(e["name"]).strip()
        if isinstance(e, dict) and e.get("name")
        else (e.strip() if isinstance(e, str) else "")
        for e in raw
    ]
    return ", ".join(dict.fromkeys(n for n in names if n)) or None


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: EdifierES300Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([EdifierES300MediaPlayer(coordinator, entry)])


class EdifierES300MediaPlayer(
    CoordinatorEntity[EdifierES300Coordinator], MediaPlayerEntity
):
    _attr_has_entity_name = True
    _attr_name = None
    _attr_icon = "mdi:disc"
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
    _attr_media_content_type = MediaType.MUSIC
    _attr_supported_features = (
        MediaPlayerEntityFeature.VOLUME_SET
        | MediaPlayerEntityFeature.VOLUME_MUTE
        | MediaPlayerEntityFeature.PLAY
        | MediaPlayerEntityFeature.PAUSE
        | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.NEXT_TRACK
        | MediaPlayerEntityFeature.PREVIOUS_TRACK
        | MediaPlayerEntityFeature.SHUFFLE_SET
        | MediaPlayerEntityFeature.REPEAT_SET
        | MediaPlayerEntityFeature.SELECT_SOUND_MODE
        | MediaPlayerEntityFeature.BROWSE_MEDIA
        | MediaPlayerEntityFeature.PLAY_MEDIA
    )
    _attr_sound_mode_list = list(SOUND_MODE_MAP.keys())

    def __init__(self, coordinator: EdifierES300Coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_player"
        self._attr_device_info = build_device_info(entry, coordinator.data)
        self._sound_mode = "Classic"
        self._ma_key = self._ma_flight = None
        self._ma: dict[str, str | None] = {
            "title": None,
            "artist": None,
            "album": None,
            "channel": None,
        }

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        @callback
        def _on_chg(event: Event) -> None:
            self._sync_ma()
            self.async_write_ha_state()

        self.async_on_remove(
            async_track_state_change_event(self.hass, [LOCAL_PLAYER], _on_chg)
        )
        self._sync_ma()

    def _local(self):
        return self.hass.states.get(LOCAL_PLAYER)

    def _local_entity(self) -> MediaPlayerEntity | None:
        comp = self.hass.data.get("media_player")
        return comp.get_entity(LOCAL_PLAYER) if comp else None

    def _is_ma(self, st: Any) -> bool:
        a = st.attributes if st else {}
        return bool(
            st
            and (
                a.get("app_id") == "music_assistant"
                or a.get("active_queue")
                or a.get("mass_player_type") is not None
            )
        )

    @callback
    def _sync_ma(self) -> None:
        st = self._local()
        if not self._is_ma(st) or st.state not in ("playing", "paused", "buffering"):
            self._ma_key = self._ma_flight = None
            self._ma = {"title": None, "artist": None, "album": None, "channel": None}
            return
        a = st.attributes
        key = (
            st.state,
            a.get("active_queue"),
            a.get("media_content_id"),
            a.get("media_title"),
            a.get("media_artist"),
            a.get("media_channel"),
            a.get("media_position_updated_at"),
        )
        if key not in (self._ma_key, self._ma_flight):
            self._ma = {"title": None, "artist": None, "album": None, "channel": None}
            self._ma_flight = key
            self.hass.async_create_task(self._refresh_ma(key))
    async def _refresh_ma(self, key: tuple[Any, ...]) -> None:
        try:
            if not self.hass.services.has_service("music_assistant", "get_queue"):
                return
            resp = await self.hass.services.async_call("music_assistant", "get_queue", {"entity_id": LOCAL_PLAYER}, blocking=True, return_response=True)
            if self._ma_flight != key or not isinstance(resp, dict):
                return
            qd = resp.get(LOCAL_PLAYER) if isinstance(resp.get(LOCAL_PLAYER), dict) else next((v for v in resp.values() if isinstance(v, dict) and "current_item" in v), None)
            if not isinstance(qd, dict):
                return
            cur = qd.get("current_item")
            if not isinstance(cur, dict):
                self._ma = {"title": None, "artist": None, "album": None, "channel": None}
                self.async_write_ha_state()
                return
            mi = cur.get("media_item") if isinstance(cur.get("media_item"), dict) else {}
            sd = cur.get("stream_details") if isinstance(cur.get("stream_details"), dict) else {}
            alb = mi.get("album") if isinstance(mi.get("album"), dict) else {}
            iname = str(mi.get("name") or "").strip() or None
            iart = _artists(mi.get("artists")) or _artists(alb.get("artists"))
            ialb = str(alb.get("name") or "").strip() or None
            prov = str(sd.get("provider") or mi.get("provider") or "").strip()
            if not prov and isinstance(mi.get("provider_mappings"), list):
                prov = next((str(m["provider_domain"]).strip() for m in mi["provider_mappings"] if isinstance(m, dict) and m.get("provider_domain")), "")
            stitle = str(cur.get("stream_title") or sd.get("stream_title") or "").strip()
            if str(mi.get("media_type") or "").lower() == "radio":
                sa, sp = _parse_stream(stitle, iname)
                meta = {"title": sp or iname, "artist": sa or iart, "album": ialb, "channel": iname}
            else:
                dom = prov.split("--", 1)[0].strip().lower()
                uri = str(mi.get("uri") or "").lower()
                src = next((v for k, v in SRC_MAP.items() if dom.startswith(k)), None) if dom else None
                if not src and uri.startswith(("library://track", "library://album", "library://playlist", "library://artist", "media-source://")):
                    src = "Local"
            meta = {"title": iname, "artist": iart, "album": ialb, "channel": src}
            st_cur = self._local()
            cur_cid = str(st_cur.attributes.get("media_content_id") or "").lower() if st_cur else ""
            if str(mi.get("media_type") or "").lower() == "radio" and cur_cid and not cur_cid.startswith(("library://radio", "radio://", "tunein://", "radiobrowser://")):
                return
            self._ma_key = key
            if meta != self._ma:
                self._ma = meta
                self.async_write_ha_state()
        except Exception:
            pass
        finally:
            if self._ma_flight == key:
                self._ma_flight = None

    async def _call(self, service: str, **data: Any) -> None:
        await self.hass.services.async_call("media_player", service, {"entity_id": LOCAL_PLAYER, **data})

    @property
    def available(self) -> bool:
        return True

    @property
    def state(self) -> MediaPlayerState:
        st = self._local()
        return MediaPlayerState(st.state) if st and st.state in ("playing", "paused", "idle", "buffering") else (MediaPlayerState.PLAYING if self.coordinator.data else MediaPlayerState.IDLE)

    @property
    def media_title(self) -> str | None:
        st = self._local()
        if not st:
            return None
        bt = st.attributes.get("media_title")
        bs = str(bt).strip() if bt and str(bt).strip() else None
        if self._is_ma(st):
            mt, mc = self._ma.get("title"), self._ma.get("channel")
            if mt and (not bs or (mc and bs.casefold() == mc.casefold())):
                return mt
        return bs

    @property
    def media_artist(self) -> str | None:
        st = self._local()
        if not st:
            return None
        art = st.attributes.get("media_artist") or st.attributes.get("media_album_artist")
        artist = str(art).strip() if art and str(art).strip() else (self._ma.get("artist") if self._is_ma(st) else None)
        parts = [p for p in (self.media_title, artist, self.media_channel) if p]
        return " · ".join(dict.fromkeys(parts)) if parts else None


    @property
    def media_album_name(self) -> str | None:
        st = self._local()
        if not st:
            return None
        alb = st.attributes.get("media_album_name")
        return str(alb).strip() if alb and str(alb).strip() else (self._ma.get("album") if self._is_ma(st) else None)

    @property
    def media_channel(self) -> str | None:
        st = self._local()
        if not st:
            return None
        if self._is_ma(st):
            ch = self._ma.get("channel")
            if ch:
                return ch
            cid = str(st.attributes.get("media_content_id") or "").lower()
            if cid and not cid.startswith(("library://radio", "radio://", "tunein://", "radiobrowser://")):
                return "Local"
            alb = str(st.attributes.get("media_album_name") or "").strip()
            return alb or None
        ch = st.attributes.get("media_channel")
        return str(ch).strip() if ch and str(ch).strip() else None

    @property
    def media_image_url(self) -> str | None:
        st = self._local()
        if st:
            url = _normalize_image_url(st.attributes.get("entity_picture"))
            if url:
                return url
        ent = self._local_entity()
        if ent:
            raw = getattr(ent, "_attr_media_image_url", None) or ent.media_image_url
            return _normalize_image_url(raw)
        return None

    @property
    def media_image_remotely_accessible(self) -> bool:
        return False

    async def async_get_media_image(self) -> tuple[bytes | None, str | None]:
        url = self.media_image_url
        if not url:
            return None, None
        candidates = [url]
        if "/imageproxy/" in url and ":8095/" not in url:
            candidates.append(url.replace("/imageproxy/", ":8095/imageproxy/", 1))
        session = async_get_clientsession(self.hass)
        for target_url in candidates:
            try:
                async with session.get(target_url, timeout=10) as resp:
                    if resp.status == 200 and (data := await resp.read()):
                        return data, resp.headers.get("Content-Type", "image/jpeg")
            except Exception:
                continue
        return None, None

    @property
    def shuffle(self) -> bool | None:
        st = self._local()
        return bool(st.attributes["shuffle"]) if st and "shuffle" in st.attributes else None

    @property
    def repeat(self) -> RepeatMode | None:
        st = self._local()
        rep = st.attributes.get("repeat") if st else None
        return RepeatMode(rep) if rep in ("off", "all", "one") else None

    @property
    def volume_level(self) -> float | None:
        st = self._local()
        return float(st.attributes["volume_level"]) if st and st.attributes.get("volume_level") is not None else 0.5

    @property
    def is_volume_muted(self) -> bool | None:
        st = self._local()
        return bool(st.attributes["is_volume_muted"]) if st and "is_volume_muted" in st.attributes else False

    @property
    def sound_mode(self) -> str:
        try:
            if self.coordinator.data is not None:
                idx = int(self.coordinator.data.eq_selected_index)
                if idx in REV_SOUND_MODE:
                    self._sound_mode = REV_SOUND_MODE[idx]
        except Exception:
            pass
        return self._sound_mode

    async def async_set_volume_level(self, volume: float) -> None:
        await self._call("volume_set", volume_level=volume)

    async def async_mute_volume(self, mute: bool) -> None:
        await self._call("volume_mute", is_volume_muted=mute)

    async def async_media_play(self) -> None:
        await self._call("media_play")

    async def async_media_pause(self) -> None:
        await self._call("media_pause")

    async def async_media_stop(self) -> None:
        await self._call("media_stop")

    async def async_media_next_track(self) -> None:
        await self._call("media_next_track")

    async def async_media_previous_track(self) -> None:
        await self._call("media_previous_track")

    async def async_set_shuffle(self, shuffle: bool) -> None:
        await self._call("shuffle_set", shuffle=shuffle)

    async def async_set_repeat(self, repeat: RepeatMode) -> None:
        await self._call("repeat_set", repeat=repeat.value)

    async def async_select_sound_mode(self, sound_mode: str) -> None:
        if sound_mode in SOUND_MODE_MAP:
            await self.coordinator.async_cmd("eq_preset", SOUND_MODE_MAP[sound_mode])
            self._sound_mode = sound_mode
            self.async_write_ha_state()

    async def async_play_media(self, media_type: MediaType | str, media_id: str, **kwargs: Any) -> None:
        await self._call("play_media", media_content_id=media_id, media_content_type=media_type)

    async def async_browse_media(self, media_content_type: MediaType | str | None = None, media_content_id: str | None = None) -> BrowseMedia:
        ent = self._local_entity()
        return await ent.async_browse_media(media_content_type, media_content_id)
