from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch
import json
from ha_mock import setup
setup()
from custom_components.facet_panel.catalog import Row
from custom_components.facet_panel.manager import PanelManager
from custom_components.facet_panel.const import V2_ACTIONS, LEGACY_ACTIONS

class Services:
    def __init__(self):
        self.calls=[]
        self.names=set(V2_ACTIONS)|set(LEGACY_ACTIONS)|{"panel_context","show_notice_v2","notice_read_result"}
        self.fail=None
        self.weather_response=None
    def has_service(self,domain,name):
        return (domain=="weather" and name=="get_forecasts" and self.weather_response is not None) or (domain=="esphome" and name.startswith("example_panel_") and name.removeprefix("example_panel_") in self.names)
    async def async_call(self,domain,name,data,blocking=False,return_response=False):
        assert blocking
        self.calls.append((domain,name,data))
        if self.fail and name.endswith(self.fail):
            raise RuntimeError("mock connection lost")
        if domain=="weather":
            assert return_response
            return self.weather_response

class ManagerTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.services=Services()
        self.esphome=NS(data={"device_name":"example-panel"},options={"allow_service_calls":False})
        self.hass=NS(services=self.services,config_entries=NS(async_get_entry=lambda id:self.esphome))
        self.entry=NS(data={"esphome_entry_id":"esphome-id"},options={},entry_id="manager")
        self.manager=PanelManager(self.hass,self.entry)
        self.manager.device_ids=lambda:{"device-id"}
        self.manager.legacy_conflict=lambda:False
        self.rows=[Row("light.demo","Demo",state="on",area_id="living")]
        p=patch("custom_components.facet_panel.manager.registered_rows",lambda hass:(self.rows,{"living":"Living"}))
        p.start()
        self.addCleanup(p.stop)
    async def test_v2_complete_ordered(self):
        await self.manager.sync()
        c=self.services.calls
        self.assertEqual([name for _,name,_ in c],["example_panel_panel_context","example_panel_catalog_begin_v2","example_panel_catalog_chunk_v2","example_panel_catalog_finish_v2"])
        self.assertEqual(c[1][2]["chunks"],1)
        self.assertEqual(c[2][2]["index"],0)
        self.assertEqual(len({c[i][2]["token"] for i in (1,2,3)}),1)
        self.assertEqual(json.loads(c[2][2]["payload"])["devices"][0]["id"],"light.demo")
        self.assertFalse(self.manager.permission())
    async def test_no_change_no_send_and_force(self):
        await self.manager.sync()
        self.services.calls.clear()
        await self.manager.sync()
        self.assertEqual(self.services.calls,[])
        await self.manager.sync(force=True)
        self.assertEqual(len(self.services.calls),4)
    async def test_state_change_diff_catalog(self):
        await self.manager.sync()
        self.services.calls.clear()
        self.rows[0].state="off"
        await self.manager.sync()
        self.assertEqual(len(self.services.calls),3)
    async def test_legacy_and_no_cross_panel(self):
        self.services.names=set(LEGACY_ACTIONS)|{"panel_context","show_notice"}
        await self.manager.sync()
        self.assertTrue(all("_v2" not in name for _,name,_ in self.services.calls))
        self.assertTrue(self.manager.same_panel(NS(data={"device_id":"device-id"})))
        self.assertFalse(self.manager.same_panel(NS(data={"device_id":"other-id","panel":"example-panel"})))
        self.assertFalse(self.manager.same_panel(NS(data={"device_id":"device-id","panel":"other-panel"})))
    async def test_failed_transfer_not_finished(self):
        self.services.fail="catalog_chunk_v2"
        await self.manager._run()
        self.assertIsNone(self.manager.digest)
        self.assertFalse(any(name.endswith("catalog_finish_v2") for _,name,_ in self.services.calls))
        self.services.fail=None
        await self.manager._run()
        self.assertIsNotNone(self.manager.digest)
    async def test_legacy_conflict_blocks_send(self):
        self.manager.legacy_conflict=lambda:True
        await self.manager.sync()
        self.assertEqual(self.services.calls,[])
        self.assertIn("legacy YAML",self.manager.last_error)
    async def test_notice_is_transport_only(self):
        await self.manager.send_notice("测试通知")
        self.assertEqual(self.services.calls,[("esphome","example_panel_show_notice_v2",{"message":"测试通知"})])
        self.assertEqual(self.manager.notices[-1][0],"测试通知")
        with self.assertRaises(RuntimeError):
            await self.manager.send_notice("字"*501)
    async def test_empty_v2(self):
        self.rows.clear()
        await self.manager.sync()
        self.assertEqual([name for _,name,_ in self.services.calls],["example_panel_panel_context","example_panel_catalog_begin_v2","example_panel_catalog_finish_v2"])
        self.assertEqual(self.services.calls[1][2]["chunks"],0)
    async def test_queue_changes_during_sync(self):
        self.manager.task=object()
        self.manager.schedule()
        self.assertTrue(self.manager.reschedule)
    async def test_notice_history_bound(self):
        for i in range(22):
            await self.manager.send_notice(f"notice {i}")
        self.assertEqual(len(self.manager.notices),20)
        self.assertEqual(self.manager.notices[0][0],"notice 2")

    async def test_notice_requires_delivered_text_and_device(self):
        self.entry.options={"tts":"tts.example","player":"media_player.example"}
        self.esphome.options["allow_service_calls"]=True
        self.rows.extend([Row("tts.example","TTS"),Row("media_player.example","Player",state="idle",attrs={"supported_features":1049088},device_id="device-id")])
        await self.manager.send_notice("Delivered")
        pending=[]
        self.entry.async_create_background_task=lambda hass,coro,*args,**kwargs: pending.append(coro)
        old_check=self.services.has_service
        self.services.has_service=lambda domain,name: (domain=="tts" and name=="speak") or old_check(domain,name)
        self.manager._notice_read(NS(data={"device_id":"other-id","panel":"example-panel","message":"Delivered"}))
        self.manager._notice_read(NS(data={"device_id":"device-id","panel":"example-panel","message":"Forged"}))
        self.assertFalse(pending)
        self.manager._notice_read(NS(data={"device_id":"device-id","panel":"example-panel","message":"Delivered"}))
        self.assertEqual(len(pending),1)
        await pending.pop()
        self.assertEqual(self.services.calls[-1],("tts","speak",{"entity_id":"tts.example","media_player_entity_id":"media_player.example","message":"Delivered","cache":False}))
        self.manager._notice_read(NS(data={"device_id":"device-id","panel":"example-panel","message":"Delivered"}))
        self.assertFalse(pending)

    async def test_main_device_identity_wins(self):
        self.esphome.runtime_data=NS(main_device_entry_id="real-main")
        self.assertFalse(self.manager.same_panel(NS(data={"device_id":"device-id","panel":"example-panel"})))
        self.assertTrue(self.manager.same_panel(NS(data={"device_id":"real-main","panel":"example-panel"})))

    def prepare_voice(self, language=""):
        self.entry.options={"tts":"tts.example","player":"media_player.example","tts_language":language}
        self.esphome.options["allow_service_calls"]=True
        self.rows.extend([Row("tts.example","TTS",integration="google_translate"),
            Row("media_player.example","Player",state="idle",device_id="device-id",attrs={"supported_features":1049088})])
        check=self.services.has_service
        self.services.has_service=lambda domain,name: (domain=="tts" and name=="speak") or check(domain,name)
        pending=[]
        self.entry.async_create_background_task=lambda hass,coro,*args,**kwargs: pending.append(coro)
        return pending

    async def test_voice_readiness_context_and_no_playback(self):
        await self.manager.sync()
        self.assertIs(json.loads(self.services.calls[0][2]["payload"])["notice_tts"],False)
        self.services.calls.clear()
        self.prepare_voice()
        await self.manager.sync()
        self.assertEqual(len(self.services.calls),1)
        self.assertIs(json.loads(self.services.calls[0][2]["payload"])["notice_tts"],True)
        self.assertFalse(any(domain=="tts" for domain,_,_ in self.services.calls))
        self.rows[-1].state="unavailable"
        self.assertFalse(self.manager.notice_tts_ready())

    async def test_notice_correlation_chinese_and_replay(self):
        pending=self.prepare_voice()
        await self.manager.send_notice("测试通知")
        data={"device_id":"device-id","panel":"example-panel","message":"测试通知","request_id":"boot-a_1"}
        self.manager._notice_read(NS(data={**data,"request_id":"bad id"}))
        self.manager._notice_read(NS(data={**data,"message":"forged"}))
        self.assertEqual(pending,[])
        self.manager._notice_read(NS(data=data))
        self.manager._notice_read(NS(data=data))
        self.assertEqual(len(pending),1)
        await pending.pop()
        self.assertEqual(self.services.calls[-2],("tts","speak",{"entity_id":"tts.example","media_player_entity_id":"media_player.example","message":"测试通知","cache":False,"language":"zh-CN"}))
        self.assertEqual(self.services.calls[-1],("esphome","example_panel_notice_read_result",{"request_id":"boot-a_1","success":True}))
        # Different legitimate request inside the rate window gets failure, no speech.
        self.manager._notice_read(NS(data={**data,"request_id":"boot-a_2"}))
        await pending.pop()
        self.assertEqual(self.services.calls[-1],("esphome","example_panel_notice_read_result",{"request_id":"boot-a_2","success":False}))

    async def test_tts_explicit_language_and_service_failure(self):
        pending=self.prepare_voice("zh-TW")
        await self.manager.send_notice("Test")
        self.services.fail="speak"
        self.manager._notice_read(NS(data={"device_id":"device-id","panel":"example-panel","message":"Test","request_id":"boot-b_1"}))
        await pending.pop()
        self.assertEqual(self.services.calls[-2][2]["language"],"zh-TW")
        self.assertEqual(self.services.calls[-1][2],{"request_id":"boot-b_1","success":False})
        self.assertFalse(self.manager.reading)

    async def test_new_edge_tts_unknown_is_selectable_and_can_speak(self):
        pending=self.prepare_voice()
        edge=self.rows[-2]
        edge.entity_id="tts.edge_tts_service_edge_tts"
        edge.name="Edge TTS"
        edge.integration="edge_tts"
        edge.state="unknown"
        self.entry.options["tts"]=edge.entity_id
        self.entry.title="Example panel"
        options=self.manager.describe()["context_options"]["tts"]
        self.assertEqual(options,[{"id":edge.entity_id,"name":"Edge TTS","state":"unknown"}])
        self.assertTrue(self.manager.notice_tts_ready())
        await self.manager.send_notice("测试通知")
        self.manager._notice_read(NS(data={"device_id":"device-id","panel":"example-panel",
            "message":"测试通知","request_id":"edge-first"}))
        self.assertEqual(len(pending),1)
        await pending.pop()
        self.assertEqual(self.services.calls[-2],("tts","speak",{"entity_id":edge.entity_id,
            "media_player_entity_id":"media_player.example","message":"测试通知","cache":False}))
        self.assertEqual(self.services.calls[-1][2],{"request_id":"edge-first","success":True})
        edge.state="unavailable"
        self.assertFalse(self.manager.notice_tts_ready())
        edge.state="unknown"
        edge.disabled=True
        self.assertFalse(self.manager.notice_tts_ready())
        self.assertEqual(self.manager.describe()["context_options"]["tts"],[])

    async def test_notice_player_requires_announcement_and_ownership(self):
        self.prepare_voice()
        self.rows[-1].attrs["supported_features"]=512
        self.assertFalse(self.manager.notice_tts_ready())
        self.rows[-1].attrs["supported_features"]=1049088
        self.rows[-1].device_id="other"
        self.assertFalse(self.manager.notice_tts_ready())

    async def test_qweather_forecast_today_cache_and_fallback(self):
        from datetime import timedelta
        w=Row("weather.qweather_pro_demo_weather","QWeather",state="sunny",integration="qweather_pro",device_id="weather-device",attrs={"temperature":8,"supported_features":7})
        supplement=Row("sensor.qweather_pro_demo_real_time_temperature","QWeather Temperature",state="8",integration="qweather_pro",device_id="weather-device",attrs={"max_temp":9,"min_temp":2})
        self.rows.extend([w,supplement])
        today,_=self.manager.forecast_day()
        self.services.weather_response={w.entity_id:{"forecast":[
            {"datetime":(today+timedelta(days=1)).isoformat()+"T00:00:00+00:00","temperature":90,"templow":80},
            {"datetime":today.isoformat()+"T00:00:00+00:00","temperature":13,"templow":3}]}}
        await self.manager.sync()
        weather_calls=[c for c in self.services.calls if c[0]=="weather"]
        context=[json.loads(data["payload"]) for domain,name,data in self.services.calls if name.endswith("_panel_context")][0]
        self.assertEqual((context["high"],context["low"],context["outside"]),(13,3,8))
        self.assertEqual(len(weather_calls),1)
        self.services.calls.clear()
        await self.manager.sync(force=True)
        self.assertFalse(any(c[0]=="weather" for c in self.services.calls))
        # Simulate cache expiry and forecast failure; same current QWeather source fallback.
        self.manager.forecast_checked-=601
        self.services.fail="get_forecasts"
        self.services.calls.clear()
        await self.manager.sync()
        context=[json.loads(data["payload"]) for domain,name,data in self.services.calls if name.endswith("_panel_context")][0]
        self.assertEqual((context["high"],context["low"]),(9,2))

    async def test_no_other_weather_provider_service(self):
        self.rows.append(Row("weather.other","Other",state="sunny",attrs={"temperature":30,"supported_features":1}))
        self.services.weather_response={"weather.other":{"forecast":[]}}
        await self.manager.sync()
        self.assertFalse(any(c[0]=="weather" for c in self.services.calls))
        ctx=json.loads(self.services.calls[0][2]["payload"])
        self.assertEqual((ctx["weather_id"],ctx["outside"],ctx["condition"]),("",None,""))
