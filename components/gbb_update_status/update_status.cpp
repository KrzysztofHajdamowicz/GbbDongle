#include "update_status.h"

#include <atomic>
#include <cerrno>
#include <cinttypes>
#include <cstring>
#include <memory>

#include <esp_crt_bundle.h>
#include <esp_heap_caps.h>
#include <esp_http_client.h>
#include <esp_tls_errors.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <lwip/netdb.h>
#include <lwip/sockets.h>

#include "esphome/components/json/json_util.h"
#include "esphome/components/network/util.h"
#include "esphome/core/defines.h"
#include "esphome/core/hal.h"
#include "esphome/core/log.h"

namespace esphome {
namespace gbb_update_status {

static const char *const TAG = "gbb_update_status";

static const int HTTP_TIMEOUT_MS = 10 * 1000;
// Manifests are a few hundred bytes; anything much larger is not one.
static const size_t MAX_MANIFEST_BYTES = 4096;
static const int MAX_REDIRECTS = 3;
// Same stack as ESPHome's http_request update task: the mbedTLS handshake,
// including certificate verification, runs on it.
static const uint32_t TASK_STACK_BYTES = 8192;
static const UBaseType_t TASK_PRIORITY = 1;
// http_request's own check (DNS, TLS, 4.5 s timeouts) has answered long before.
static const uint32_t CHECK_ANSWER_MS = 60 * 1000;
// http_request runs its first check once the network is up; one that missed
// it (network up after its ~60 s of retries) gets a check from here.
static const uint32_t BOOT_CHECK_AFTER_MS = 30 * 1000;

/// One probe. The main loop fills the inputs and hands the job to the task;
/// the task writes the outputs and then sets `done`. Neither side touches the
/// job while the other one owns it.
struct ProbeJob {
  std::string url;
  std::string user_agent;
  bool read_body{false};  // manifest: read it; firmware image: headers only
  uint8_t phase{0};

  std::string layer;  // empty = the server answered 200; else dns, connect, tls, http
  std::string detail;
  std::string body;
  std::atomic<bool> done{false};
};

// --- Probe (its own task) -------------------------------------------------------

static void split_url(const std::string &url, std::string &host, int &port) {
  size_t start = url.find("://");
  start = start == std::string::npos ? 0 : start + 3;
  size_t end = url.find_first_of("/?#", start);
  if (end == std::string::npos)
    end = url.size();
  host = url.substr(start, end - start);
  port = url.compare(0, 5, "http:") == 0 ? 80 : 443;
  const size_t colon = host.rfind(':');
  if (colon != std::string::npos && host.find(']') == std::string::npos) {
    port = atoi(host.c_str() + colon + 1);
    host.resize(colon);
  }
}

// What the certificate check said, from the mbedTLS code: with the CA
// bundle esp-tls reports no verify flags. Dates are never checked (no
// CONFIG_MBEDTLS_HAVE_TIME_DATE), so an expired certificate passes.
static const char *describe_tls_code(int tls_code) {
  switch (tls_code < 0 ? -tls_code : tls_code) {
    case 0x3000:  // the bundle's verify callback: no CA in the bundle signs the chain
      return "certificate not issued by a trusted CA";
    case 0x2700:
      return "certificate rejected (other name or broken chain)";
    default:
      return nullptr;
  }
}

// mbedTLS "allocation failed" codes (SSL, X.509, PK, MPI, ECP).
static bool is_alloc_failure(int tls_code) {
  const int code = tls_code < 0 ? -tls_code : tls_code;
  return code == 0x7F00 || code == 0x2880 || code == 0x3F80 || code == 0x0010 || code == 0x4D80;
}

// mbedTLS takes its buffers from internal RAM: on boards without PSRAM a
// second TLS session next to the MQTT one may not find a block big enough.
static std::string describe_heap() {
  char buf[80];
  snprintf(buf, sizeof(buf), "free heap %u B, largest block %u B",
           (unsigned) heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT),
           (unsigned) heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
  return buf;
}

static bool is_connect_error(esp_err_t err) {
  switch (err) {
    case ESP_ERR_ESP_TLS_CANNOT_CREATE_SOCKET:
    case ESP_ERR_ESP_TLS_UNSUPPORTED_PROTOCOL_FAMILY:
    case ESP_ERR_ESP_TLS_FAILED_CONNECT_TO_HOST:
    case ESP_ERR_ESP_TLS_SOCKET_SETOPT_FAILED:
    case ESP_ERR_ESP_TLS_CONNECTION_TIMEOUT:
      return true;
    default:
      return false;
  }
}

// esp_http_client_open() failed: esp-tls tells which step of the connection.
static void classify_open_failure(ProbeJob &job, esp_http_client_handle_t client, esp_err_t err,
                                  const std::string &host, const std::string &address, int port) {
  int tls_code = 0;
  int tls_flags = 0;
  const esp_err_t last = esp_http_client_get_and_clear_last_tls_error(client, &tls_code, &tls_flags);
  const int sock_errno = esp_http_client_get_errno(client);
  char buf[160];
  if (last == ESP_ERR_ESP_TLS_CANNOT_RESOLVE_HOSTNAME) {
    job.layer = "dns";
    snprintf(buf, sizeof(buf), "cannot resolve %s", host.c_str());
  } else if (is_connect_error(last) || last == ESP_OK) {
    job.layer = "connect";
    const char *why = last == ESP_ERR_ESP_TLS_CONNECTION_TIMEOUT ? "timed out"
                      : sock_errno != 0                          ? strerror(sock_errno)
                      : last != ESP_OK                           ? esp_err_to_name(last)
                                                                 : esp_err_to_name(err);
    snprintf(buf, sizeof(buf), "%s:%d (%s): %s", host.c_str(), port, address.c_str(), why);
  } else if (last == ESP_ERR_NO_MEM || is_alloc_failure(tls_code)) {
    job.layer = "memory";
    job.detail = "not enough memory for a TLS session with " + host + " (" + describe_heap() + ")";
    return;
  } else {
    job.layer = "tls";
    std::string text = "handshake with " + host + " failed";
    const char *why = describe_tls_code(tls_code);
    if (why != nullptr)
      text += std::string(": ") + why;
    char code[48];
    if (tls_code != 0) {
      snprintf(code, sizeof(code), " (mbedTLS -0x%04X)", (unsigned) (tls_code < 0 ? -tls_code : tls_code));
    } else {
      snprintf(code, sizeof(code), " (%s)", esp_err_to_name(last));
    }
    job.detail = text + code + ", " + describe_heap();
    return;
  }
  job.detail = buf;
}

static void run_probe(ProbeJob &job) {
  std::string host;
  int port = 443;
  split_url(job.url, host, port);

  // Resolved here as well, so a connection failure names the address tried.
  struct addrinfo hints = {};
  hints.ai_family = AF_UNSPEC;
  hints.ai_socktype = SOCK_STREAM;
  struct addrinfo *res = nullptr;
  const int rc = lwip_getaddrinfo(host.c_str(), nullptr, &hints, &res);
  if (rc != 0 || res == nullptr) {
    job.layer = "dns";
    job.detail = "cannot resolve " + host + " (error " + std::to_string(rc) + ")";
    return;
  }
  char address[48] = "?";
  if (res->ai_family == AF_INET) {
    inet_ntop(AF_INET, &reinterpret_cast<struct sockaddr_in *>(res->ai_addr)->sin_addr, address, sizeof(address));
  }
#if LWIP_IPV6
  else if (res->ai_family == AF_INET6) {
    inet_ntop(AF_INET6, &reinterpret_cast<struct sockaddr_in6 *>(res->ai_addr)->sin6_addr, address,
              sizeof(address));
  }
#endif
  lwip_freeaddrinfo(res);

  esp_http_client_config_t config = {};
  config.url = job.url.c_str();
  config.method = HTTP_METHOD_GET;
  config.timeout_ms = HTTP_TIMEOUT_MS;
  config.crt_bundle_attach = esp_crt_bundle_attach;
  config.user_agent = job.user_agent.c_str();
  config.buffer_size = 1024;
  config.buffer_size_tx = 1024;
  config.disable_auto_redirect = true;

  esp_http_client_handle_t client = esp_http_client_init(&config);
  if (client == nullptr) {
    job.layer = "memory";
    job.detail = "not enough memory for the HTTP client (" + describe_heap() + ")";
    return;
  }

  int status = 0;
  for (int redirects = 0;; redirects++) {
    const esp_err_t err = esp_http_client_open(client, 0);
    if (err != ESP_OK) {
      classify_open_failure(job, client, err, host, address, port);
      break;
    }
    const int64_t length = esp_http_client_fetch_headers(client);
    if (length < 0) {
      job.layer = "http";
      job.detail = std::string("no answer from ") + host +
                   (length == -ESP_ERR_HTTP_EAGAIN ? " (timed out)" : " (connection closed)");
      break;
    }
    status = esp_http_client_get_status_code(client);
    if (status >= 300 && status < 400 && redirects < MAX_REDIRECTS &&
        esp_http_client_set_redirection(client) == ESP_OK) {
      esp_http_client_close(client);
      continue;
    }
    if (status != 200) {
      job.layer = "http";
      job.detail = "HTTP " + std::to_string(status) + " from " + host;
      break;
    }
    if (!job.read_body)
      break;
    char buffer[256];
    while (true) {
      const int n = esp_http_client_read(client, buffer, sizeof(buffer));
      if (n == 0)
        break;
      if (n < 0) {
        job.layer = "http";
        job.detail = "the answer from " + host + " broke off";
        break;
      }
      if (job.body.size() + n > MAX_MANIFEST_BYTES) {
        // Not a manifest; the main loop reports it as one that does not parse.
        break;
      }
      job.body.append(buffer, n);
    }
    break;
  }
  esp_http_client_close(client);
  esp_http_client_cleanup(client);
}

static void probe_task(void *param) {
  auto *job = static_cast<ProbeJob *>(param);
  run_probe(*job);
  job->done.store(true, std::memory_order_release);
  vTaskDelete(nullptr);
}

// The checks http_request's update applies to a manifest; empty when it passes.
static std::string check_manifest(const std::string &body) {
  std::string problem = "not a valid JSON manifest";
  json::parse_json(body, [&problem](JsonObject root) -> bool {
    if (!root["name"].is<const char *>() || !root["version"].is<const char *>() ||
        !root["builds"].is<JsonArray>()) {
      problem = "manifest lacks name, version or builds";
      return false;
    }
    JsonArray builds = root["builds"].as<JsonArray>();
    for (JsonVariant build : builds) {
      if (build["chipFamily"] != ESPHOME_VARIANT)
        continue;
      JsonObject ota = build["ota"];
      if (ota.isNull() || !ota["path"].is<const char *>() || !ota["md5"].is<const char *>()) {
        problem = "manifest entry for " ESPHOME_VARIANT " lacks ota.path or ota.md5";
        return false;
      }
      problem.clear();
      return true;
    }
    problem = "manifest has no build for " ESPHOME_VARIANT;
    return false;
  });
  return problem;
}

// --- Main loop ------------------------------------------------------------------

void UpdateStatus::setup() {
  this->publish_("checking");
  this->update_->add_on_state_callback([this]() { this->on_update_state_(); });
  this->ota_->add_state_listener(this);
}

void UpdateStatus::dump_config() { ESP_LOGCONFIG(TAG, "Update status: reports update checks and installs"); }

void UpdateStatus::loop() {
  if (this->job_ != nullptr && this->job_->done.load(std::memory_order_acquire))
    this->finish_probe_();

  // http_request sets the flag on every failed check or install and never
  // clears it until a check succeeds; clearing it here turns each failure
  // into an edge. Nothing else reads the update entity's flag.
  if (this->update_->status_has_error()) {
    this->update_->status_clear_error();
    if (this->ota_failed_) {
      this->ota_failed_ = false;  // on_ota_state() already handled it
    } else {
      this->on_check_failed_();
    }
  }

  if (!this->boot_check_done_) {
    if (!network::is_connected()) {
      this->connected_since_ = 0;
    } else if (this->connected_since_ == 0) {
      this->connected_since_ = millis() | 1;
    } else if (millis() - this->connected_since_ >= BOOT_CHECK_AFTER_MS) {
      this->boot_check_done_ = true;
      if (this->code_ == "checking" && !this->check_pending_ && this->job_ == nullptr)
        this->request_check_();
    }
  }

  if (this->check_pending_ && millis() - this->check_started_ >= CHECK_ANSWER_MS) {
    this->check_pending_ = false;
    if (this->job_ == nullptr)
      this->publish_("check_failed", "no answer from the update check within 60 s");
  }
}

void UpdateStatus::check_now() {
  this->retried_ = false;
  if (!network::is_connected()) {
    this->publish_("check_failed_network", "no network connection");
    return;
  }
  this->request_check_();
}

void UpdateStatus::request_check_() {
  this->check_pending_ = true;
  this->check_started_ = millis();
  this->publish_("checking");
  this->update_->update();
}

void UpdateStatus::on_update_state_() {
  const auto &info = this->update_->update_info;
  switch (this->update_->state) {
    case update::UPDATE_STATE_INSTALLING:
      this->publish_("installing", info.latest_version);
      break;
    case update::UPDATE_STATE_NO_UPDATE:
      this->check_pending_ = false;
      this->retried_ = false;
      this->failed_version_.clear();
      this->publish_("up_to_date", info.current_version);
      break;
    case update::UPDATE_STATE_AVAILABLE:
      this->check_pending_ = false;
      this->retried_ = false;
      if (!this->failed_version_.empty() && this->failed_version_ == info.latest_version) {
        // Still the release whose install failed: keep saying why.
        this->publish_(this->failed_code_, this->failed_detail_);
        break;
      }
      this->failed_version_.clear();
      this->publish_("available", info.latest_version);
      break;
    default:
      break;
  }
}

void UpdateStatus::on_ota_state(ota::OTAState state, float progress, uint8_t error) {
  if (state == ota::OTA_STARTED) {
    this->publish_("installing", this->update_->update_info.latest_version);
  } else if (state == ota::OTA_ERROR || state == ota::OTA_ABORT) {
    this->ota_failed_ = true;
    this->on_install_failed_(error);
  }
}

void UpdateStatus::on_check_failed_() {
  this->check_pending_ = false;
  if (!network::is_connected()) {
    this->publish_("check_failed_network", "no network connection");
    return;
  }
  if (this->job_ != nullptr)
    return;
  const char *url = this->update_->get_source_url();
  this->start_probe_(Phase::CHECK, url != nullptr ? url : "");
}

void UpdateStatus::on_install_failed_(uint8_t error) {
  this->failed_version_ = this->update_->update_info.latest_version;
  char buf[48];
  switch (error) {
    case http_request::OTA_MD5_INVALID:
    case http_request::OTA_BAD_URL:
    case http_request::OTA_CONNECTION_ERROR:
      if (this->job_ == nullptr && !this->update_->update_info.firmware_url.empty()) {
        this->start_probe_(Phase::INSTALL, this->update_->update_info.firmware_url);
        return;
      }
      this->set_install_failure_("install_failed_download", "the firmware download failed");
      return;
    case ota::OTA_RESPONSE_ERROR_MD5_MISMATCH:
      this->set_install_failure_("install_failed_md5", "the downloaded image does not match its MD5");
      return;
    case ota::OTA_RESPONSE_ERROR_UPDATE_PREPARE:
    case ota::OTA_RESPONSE_ERROR_WRITING_FLASH:
    case ota::OTA_RESPONSE_ERROR_UPDATE_END:
    case ota::OTA_RESPONSE_ERROR_ESP32_NOT_ENOUGH_SPACE:
    case ota::OTA_RESPONSE_ERROR_NO_UPDATE_PARTITION:
      snprintf(buf, sizeof(buf), "flash error 0x%02X", error);
      this->set_install_failure_("install_failed_flash", buf);
      return;
    default:
      snprintf(buf, sizeof(buf), "OTA error 0x%02X", error);
      this->set_install_failure_("install_failed", buf);
      return;
  }
}

void UpdateStatus::set_install_failure_(const std::string &code, const std::string &detail) {
  this->failed_code_ = code;
  this->failed_detail_ = detail;
  this->publish_(code, detail);
}

void UpdateStatus::start_probe_(Phase phase, const std::string &url) {
  auto *job = new ProbeJob();  // NOLINT(cppcoreguidelines-owning-memory)
  job->url = url;
  job->user_agent = this->user_agent_;
  job->read_body = phase == Phase::CHECK;
  job->phase = static_cast<uint8_t>(phase);
  if (xTaskCreate(probe_task, "gbb_upd_probe", TASK_STACK_BYTES, job, TASK_PRIORITY, nullptr) != pdPASS) {
    delete job;  // NOLINT(cppcoreguidelines-owning-memory)
    ESP_LOGE(TAG, "Could not start the connection test (out of memory)");
    if (phase == Phase::CHECK) {
      this->publish_("check_failed", "the update check failed");
    } else {
      this->set_install_failure_("install_failed_download", "the firmware download failed");
    }
    return;
  }
  this->job_ = job;
  ESP_LOGD(TAG, "Testing the connection to %s", url.c_str());
}

void UpdateStatus::finish_probe_() {
  std::unique_ptr<ProbeJob> job(this->job_);
  this->job_ = nullptr;
  const bool install = job->phase == static_cast<uint8_t>(Phase::INSTALL);

  if (!job->layer.empty()) {
    const std::string code = std::string(install ? "install_failed_" : "check_failed_") + job->layer;
    ESP_LOGW(TAG, "%s: %s", code.c_str(), job->detail.c_str());
    if (install) {
      this->set_install_failure_(code, job->detail);
    } else {
      this->publish_(code, job->detail);
    }
    return;
  }
  if (install) {
    // The server answers now: the download broke off midway.
    this->set_install_failure_("install_failed_download", "the download broke off; the server answers now");
    return;
  }
  const std::string problem = check_manifest(job->body);
  if (!problem.empty()) {
    ESP_LOGW(TAG, "check_failed_manifest: %s", problem.c_str());
    this->publish_("check_failed_manifest", problem);
    return;
  }
  if (!this->retried_) {
    // The manifest is reachable and valid now: the failure was passing.
    this->retried_ = true;
    ESP_LOGI(TAG, "The manifest is reachable now; checking again");
    this->request_check_();
    return;
  }
  this->publish_("check_failed", "the update check failed, but the manifest is reachable now");
}

void UpdateStatus::publish_(const std::string &code, const std::string &detail) {
  this->code_ = code;
  std::string text = detail.empty() ? code : code + ": " + detail;
  if (text == this->published_ || this->status_sensor_ == nullptr)
    return;
  this->published_ = text;
  this->status_sensor_->publish_state(text);
}

}  // namespace gbb_update_status
}  // namespace esphome
