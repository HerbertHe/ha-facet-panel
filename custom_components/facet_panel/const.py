"""FACET Manager constants."""

DOMAIN = "facet_panel"
VERSION = "0.1.1"
PANEL_PATH = "facet-manager"
STATIC_PATH = "/facet_manager_static"
REQUEST_EVENT = "esphome.facet_catalog_request"
NOTICE_READ_EVENT = "esphome.facet_notice_read"
DEVICE_ENTRY = "esphome_entry_id"
SUPPORTED_DOMAINS = {
    "light", "switch", "fan", "cover", "climate", "scene", "media_player",
    "input_boolean",
}
LEGACY_ACTIONS = ("catalog_begin", "catalog_chunk", "catalog_finish")
V2_ACTIONS = ("catalog_begin_v2", "catalog_chunk_v2", "catalog_finish_v2")
MAX_NOTICE = 500
MAX_CHUNKS = 256
MAX_AREAS = 128
MAX_AREA_ENTITIES = 180
MAX_ENTITIES = 1024
MAX_PAYLOAD_BYTES = 8192
