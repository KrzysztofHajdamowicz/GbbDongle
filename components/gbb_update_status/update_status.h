#pragma once

#include <cstdint>
#include <string>

#include "esphome/components/http_request/update/http_request_update.h"
#include "esphome/components/ota/ota_backend.h"
#include "esphome/components/text_sensor/text_sensor.h"
#include "esphome/core/component.h"

namespace esphome {
namespace gbb_update_status {

struct ProbeJob;

/// Explains the firmware update entity's state in one text sensor.
///
/// ESPHome's http_request update leaves its state unchanged when a manifest
/// check fails and only sets the component's error flag, so the entity reads
/// "unknown" for as long as the device cannot reach the manifest. This
/// component watches that flag and the OTA listener, and after each failure
/// fetches the manifest (or HEADs the firmware image) once more with
/// esp_http_client on its own task. The esp-tls error of that attempt names
/// the layer that failed: name resolution, the TCP connection, memory for
/// the TLS session (boards without PSRAM hold the MQTT session too), the TLS
/// handshake, the HTTP status, or the manifest itself.
///
/// The "Update Status" text sensor carries `<code>` or `<code>: <detail>`.
/// The web panel translates the code and shows the detail as is:
///   checking, up_to_date, available, installing,
///   check_failed_network, check_failed_dns, check_failed_connect,
///   check_failed_memory, check_failed_tls, check_failed_http, check_failed_manifest, check_failed,
///   install_failed_dns, install_failed_connect, install_failed_memory,
///   install_failed_tls,
///   install_failed_http, install_failed_download, install_failed_md5,
///   install_failed_flash, install_failed
class UpdateStatus : public Component, public ota::OTAStateListener {
 public:
  void set_update(http_request::HttpRequestUpdate *update) { this->update_ = update; }
  void set_ota(ota::OTAComponent *ota) { this->ota_ = ota; }
  void set_status_text_sensor(text_sensor::TextSensor *s) { this->status_sensor_ = s; }
  void set_user_agent(const std::string &user_agent) { this->user_agent_ = user_agent; }

  void setup() override;
  void loop() override;
  void dump_config() override;
  // After http_request's update entity, so its state listener is registered first.
  float get_setup_priority() const override { return setup_priority::AFTER_WIFI - 1.0f; }

  /// Run a manifest check now ("Check for Updates" button).
  void check_now();

  void on_ota_state(ota::OTAState state, float progress, uint8_t error) override;

 protected:
  enum class Phase : uint8_t { CHECK, INSTALL };

  void on_update_state_();
  void on_check_failed_();
  void on_install_failed_(uint8_t error);
  void start_probe_(Phase phase, const std::string &url);
  void finish_probe_();
  void request_check_();
  void set_install_failure_(const std::string &code, const std::string &detail);
  void publish_(const std::string &code, const std::string &detail = "");

  http_request::HttpRequestUpdate *update_{nullptr};
  ota::OTAComponent *ota_{nullptr};
  text_sensor::TextSensor *status_sensor_{nullptr};
  std::string user_agent_{"GbbDongle"};

  std::string code_;
  std::string published_;
  ProbeJob *job_{nullptr};       // probe in flight, owned here until its task is done
  bool check_pending_{false};    // a check was requested and has not answered yet
  uint32_t check_started_{0};
  bool retried_{false};          // the failed check was already repeated once after a passing probe
  bool boot_check_done_{false};  // this component asked for a check after the network came up
  uint32_t connected_since_{0};
  bool ota_failed_{false};       // the error flag about to show up comes from the failed install
  std::string failed_version_;   // release whose install failed; its "available" keeps the failure shown
  std::string failed_code_;
  std::string failed_detail_;
};

}  // namespace gbb_update_status
}  // namespace esphome
