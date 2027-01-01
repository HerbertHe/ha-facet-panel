import json
import unittest
from pathlib import Path
from ha_mock import setup
setup()
from custom_components.facet_panel.catalog import Row, build_catalog, build_context, default_settings, eligible, make_chunks, validate_settings

AREAS = {"living":"客厅","infra":"基础架构层","bedroom":"卧室"}
PANEL = {"facet-device"}

class CatalogTests(unittest.TestCase):
    def test_default_curated(self):
        rows=[
            Row("light.lamp","灯",area_id="living",state="on",attrs={"brightness":128}),
            Row("switch.diag","诊断",category="diagnostic",area_id="living"),
            Row("switch.hidden","隐藏",hidden=True,area_id="living"),
            Row("switch.mesh","组网",area_id="infra"),
            Row("switch.unassigned","未知"),
            Row("button.hair_light","灯遥控",integration="hair",area_id="living"),
            Row("button.unlock","解锁",integration="hair",area_id="living"),
            Row("scene.goodnight","晚安"),
            Row("media_player.panel","面板",area_id="living",device_id="facet-device"),
            Row("switch.hidden_label","隐",area_id="living",labels=frozenset({"facet_hide"})),
            Row("switch.show_label","独立插座",labels=frozenset({"facet_show"})),
        ]
        got={d["id"]:d for a in build_catalog(rows,AREAS,default_settings(),PANEL) for d in a["devices"]}
        self.assertEqual(set(got),{"light.lamp","scene.goodnight","switch.show_label"})
        self.assertEqual(got["light.lamp"]["brightness"],50)
    def test_user_order_and_alias(self):
        rows=[Row("light.lamp","灯",area_id="living"),Row("light.other","另一盏灯",area_id="bedroom"),Row("button.remote","遥控",integration="hair",area_id="living")]
        s=validate_settings({"entities":{"light.lamp":{"alias":"吊灯","favorite":True,"order":10},"light.other":{"room":"living","order":0},"button.remote":{"show":True,"order":1}},"rooms":{"living":{"alias":"客厅一","order":2}}},rows,AREAS,PANEL)
        result=build_catalog(rows,AREAS,s,PANEL)
        self.assertEqual(result[0]["name"],"客厅一")
        self.assertEqual([r["id"] for r in result[0]["devices"]],["light.other","button.remote","light.lamp"])
        self.assertTrue(result[0]["devices"][-1]["favorite"])
    def test_hidden_room_and_empty(self):
        rows=[Row("light.lamp","灯",area_id="living")]
        s=validate_settings({"rooms":{"living":{"show":False}}},rows,AREAS,PANEL)
        self.assertEqual(make_chunks(build_catalog(rows,AREAS,s,PANEL)),[])
    def test_safety_not_overrideable(self):
        rows=[Row("button.reset","Reset",integration="hair",area_id="living"),Row("switch.config","配置",category="config",area_id="living")]
        for r in rows:
            self.assertFalse(eligible(r,PANEL)[0])
            with self.assertRaises(ValueError):
                validate_settings({"entities":{r.entity_id:{"show":True}}},rows,AREAS,PANEL)
    def test_schema_strict(self):
        rows=[Row("light.lamp","灯",area_id="living")]
        for prefs in [{"order":True},{"alias":"汉"*49},{"room":"missing"},{"show":"true"},{"other":False}]:
            with self.subTest(prefs=prefs),self.assertRaises(ValueError):
                validate_settings({"entities":{"light.lamp":prefs}},rows,AREAS,PANEL)
    def test_tts_player_scope(self):
        rows=[Row("media_player.panel","面板",device_id="facet-device"),Row("media_player.other","音响",device_id="other"),Row("tts.local","TTS")]
        self.assertEqual(validate_settings({"tts":"tts.local","player":"media_player.panel"},rows,AREAS,PANEL)["player"],"media_player.panel")
        with self.assertRaises(ValueError):
            validate_settings({"player":"media_player.other"},rows,AREAS,PANEL)
    def test_chunks_order_bounds(self):
        rows=[Row(f"light.lamp_{i}",f"灯{i}",area_id="living",attrs={"hvac_modes":["汉"*64]*16,"fan_modes":["字"*64]*16}) for i in range(30)]
        chunks=make_chunks(build_catalog(rows,AREAS,default_settings(),PANEL))
        self.assertTrue(all(len(c.encode())<=8192 for c in chunks))
        self.assertEqual(sum(len(json.loads(c)["devices"]) for c in chunks),30)
    def test_capacity_and_duplicate(self):
        r=Row("light.lamp","灯",area_id="living")
        with self.assertRaises(ValueError):
            build_catalog([r,r],AREAS,default_settings(),PANEL)
        with self.assertRaises(ValueError):
            build_catalog([Row(f"light.lamp_{i}","灯",area_id="living") for i in range(181)],AREAS,default_settings(),PANEL)
    def test_context_full(self):
        rows=[Row("weather.qweather_pro_demo_weather","天气",state="sunny",attrs={"city":"示例城市","temperature":16,"humidity":60,"pressure":1010,"visibility":10,"wind_speed":8}),Row("sensor.qweather_pro_demo_real_time_temperature","温度",attrs={"max_temp":20,"min_temp":8}),Row("sensor.qweather_pro_demo_weather_warnings","预警",state="1",attrs={"title":"大风预警","text":"请注意","color":"Blue","type_name":"大风","sender":"示例气象台"}),Row("sensor.mesh_active_gatt_proxy","Mesh",integration="esphome_xiaomi_mesh",state="connected",attrs={"mesh_device_count":3})]
        c=build_context(rows,default_settings())
        self.assertEqual((c["high"],c["low"],c["outside"]),(20,8,16))
        self.assertEqual(c["title"],"大风预警")
        self.assertEqual(c["mesh_devices"],3)
    def test_finite_values(self):
        r=Row("light.lamp","灯",area_id="living",attrs={"brightness":float("nan"),"temperature":float("inf"),"supported_features":-3})
        d=build_catalog([r],AREAS,default_settings(),PANEL)[0]["devices"][0]
        self.assertIsNone(d["brightness"]);self.assertEqual(d["features"],0);self.assertIsNone(d["temperature"])
    def test_shared_fixture(self):
        f=json.loads((Path(__file__).parent/"protocol-v2.json").read_text())
        chunks=make_chunks(f["catalog"])
        self.assertEqual(chunks,[c["payload"] for c in f["chunks"]])
        self.assertEqual(f["begin"]["chunks"],len(chunks))
        self.assertEqual([c["index"] for c in f["chunks"]],list(range(len(chunks))))

    def test_tts_language_validation(self):
        rows=[]
        for language in ("","zh-CN","zh-TW","en_US"):
            self.assertEqual(validate_settings({"tts_language":language},rows,AREAS,PANEL)["tts_language"],language)
        for language in ("invalid language","x","a"*80,7):
            with self.assertRaises(ValueError):
                validate_settings({"tts_language":language},rows,AREAS,PANEL)
