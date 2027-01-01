from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch
from ha_mock import setup
setup()
from custom_components.facet_panel.manager import registered_rows

class RegistryTests(TestCase):
    def test_label_names_and_area_mapping(self):
        area=NS(id="living",name="Living room",labels={"label_area"})
        areas=NS(areas={"living":area},async_get_area=lambda id:area if id=="living" else None)
        dev=NS(area_id="living",name_by_user="Device",name="Original",labels={"label_device"})
        devices=NS(async_get=lambda id:dev)
        er=NS(entities={"light.demo":NS(device_id="d",area_id=None,labels={"opaque_42"},name=None,original_name="Lamp",platform="test",entity_category=None,disabled_by=None,hidden_by=None)})
        labels={"opaque_42":NS(name="FACET_HIDE"),"label_device":NS(name="facet_show"),"label_area":NS(name="Area label")}
        lr=NS(async_get_label=lambda id:labels.get(id))
        hass=NS(states=NS(async_all=lambda:[NS(entity_id="light.demo",state="on",attributes={"friendly_name":"Named lamp"})]))
        with patch("custom_components.facet_panel.manager.ar.async_get",lambda h:areas,create=True),patch("custom_components.facet_panel.manager.dr.async_get",lambda h:devices,create=True),patch("custom_components.facet_panel.manager.er.async_get",lambda h:er,create=True),patch("custom_components.facet_panel.manager.lr.async_get",lambda h:lr,create=True):
            rows, names=registered_rows(hass)
        self.assertEqual(names,{"living":"Living room"})
        self.assertEqual((rows[0].area_id,rows[0].device_name,rows[0].name),("living","Device","Named lamp"))
        self.assertIn("facet_hide",rows[0].labels)
        self.assertIn("facet_show",rows[0].labels)
        self.assertIn("area label",rows[0].labels)
