"""Readable status of the firmware self-update (see update_status.h)."""

import esphome.codegen as cg
from esphome.components import esp32, ota, text_sensor
from esphome.components.http_request.ota import OtaHttpRequestComponent
from esphome.components.http_request.update import HttpRequestUpdate
import esphome.config_validation as cv
from esphome.const import CONF_ID

CODEOWNERS = ["@KrzysztofHajdamowicz"]
DEPENDENCIES = ["update", "ota", "text_sensor", "network", "json", "esp32"]

CONF_UPDATE_ID = "update_id"
CONF_OTA_ID = "ota_id"
CONF_STATUS_ID = "status_id"
CONF_USER_AGENT = "user_agent"

gbb_update_status_ns = cg.esphome_ns.namespace("gbb_update_status")
UpdateStatus = gbb_update_status_ns.class_("UpdateStatus", cg.Component)

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(UpdateStatus),
        cv.Required(CONF_UPDATE_ID): cv.use_id(HttpRequestUpdate),
        cv.Required(CONF_OTA_ID): cv.use_id(OtaHttpRequestComponent),
        cv.Required(CONF_STATUS_ID): cv.use_id(text_sensor.TextSensor),
        cv.Optional(CONF_USER_AGENT, default="GbbDongle"): cv.string,
    }
).extend(cv.COMPONENT_SCHEMA)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    cg.add(var.set_update(await cg.get_variable(config[CONF_UPDATE_ID])))
    cg.add(var.set_ota(await cg.get_variable(config[CONF_OTA_ID])))
    cg.add(var.set_status_text_sensor(await cg.get_variable(config[CONF_STATUS_ID])))
    cg.add(var.set_user_agent(config[CONF_USER_AGENT]))
    # The connection test is a request of its own, checked against the same
    # certificate bundle http_request uses.
    esp32.request_http_client()
    esp32.require_certificate_bundle()
    ota.request_ota_component_state_listeners()
