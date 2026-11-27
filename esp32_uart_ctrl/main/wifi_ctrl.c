/* Wi-Fi control: ESP32 soft-AP + web page (two virtual joysticks) + WebSocket.
 *   SSID/password below, then browse to http://192.168.4.1/  (phone or laptop; no app needed).
 * WebSocket text messages from the page:  "A,pit,rol,thr,yaw" (0..255, 128 centre) every 50 ms,
 *   "K" takeoff,  "L" land,  "X" emergency stop (latched),  "G" resume / clear the latch.
 * Telemetry back every 200 ms:  {"st":state,"v":volts,"lk":link,"fl":flags,"age":ms,"fs":latched}.
 * Safety: main.c's watchdog lands the drone if control messages stop for 400 ms or the client disconnects,
 *   and LATCHES the control path (axes + takeoff refused) until a "G" arrives. The latch matters: without
 *   it a client that reconnects re-applies the stick position it was still holding when the link dropped. */
#include <string.h>
#include <stdio.h>
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "lwip/sockets.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "ctrl.h"
#include "wifi_secrets.h"
#include <arpa/inet.h>

#define AP_SSID  "HW2181-DRONE"
#define AP_PASS  "drone2181!"          /* CHANGE ME (WPA2, >= 8 chars) */
static const char *TAG = "wifi_ctrl";
static httpd_handle_t server = NULL;
static volatile int ws_fd = -1;
static volatile int sta_up = 0, sta_connecting = 0; static uint32_t sta_try_ms = (uint32_t)(0 - 30000); static char sta_ip[16] = "";
static esp_netif_t *sta_netif;
extern const uint8_t index_html_start[] asm("_binary_index_html_start");
extern const uint8_t index_html_end[]   asm("_binary_index_html_end");

static esp_err_t index_get(httpd_req_t *req)
{
    httpd_resp_set_type(req, "text/html");
    return httpd_resp_send(req, (const char *)index_html_start, index_html_end - index_html_start);
}

/* True if this socket belongs to a client on our own AP (192.168.4.0/24).
 * Those clients already passed the WPA2 password, so they need no token.
 * Checks the *peer* subnet (robust) and falls back to the local address
 * (AP interface IP = 192.168.4.1). The old version only used getsockname();
 * if that ever fails, every AP client looks "unauthorized" and the server
 * kicks it -> the page loops connected/disconnected every second. */
/* Helper: extract IPv4 address from socket (handles both AF_INET and dual-stack IPv4-mapped AF_INET6).
 * Returns 1 on success and writes the host-byte-order IPv4 address to *ip_host, or 0 on failure. */
static int get_sock_ipv4(int fd, int peer, uint32_t *ip_host)
{
    struct sockaddr_storage ss; socklen_t sl = sizeof ss;
    int r = peer ? getpeername(fd, (struct sockaddr *)&ss, &sl)
                 : getsockname(fd, (struct sockaddr *)&ss, &sl);
    if (r != 0) return 0;
    if (ss.ss_family == AF_INET) {
        struct sockaddr_in *sin = (struct sockaddr_in *)&ss;
        *ip_host = ntohl(sin->sin_addr.s_addr);
        return 1;
    }
#if CONFIG_LWIP_IPV6
    if (ss.ss_family == AF_INET6) {
        struct sockaddr_in6 *sin6 = (struct sockaddr_in6 *)&ss;
        if (IN6_IS_ADDR_V4MAPPED(&sin6->sin6_addr)) {
            *ip_host = ((uint32_t)sin6->sin6_addr.s6_addr[12] << 24) |
                       ((uint32_t)sin6->sin6_addr.s6_addr[13] << 16) |
                       ((uint32_t)sin6->sin6_addr.s6_addr[14] << 8)  |
                       ((uint32_t)sin6->sin6_addr.s6_addr[15]);
            return 1;
        }
    }
#endif
    return 0;
}

/* True if this socket belongs to a client on our own AP (192.168.4.0/24).
 * Those clients already passed the WPA2 password, so they need no token.
 * Checks the *peer* subnet (robust) and falls back to the local address
 * (AP interface IP = 192.168.4.1). Dual-stack IPv6 sockets wrap these as
 * IPv4-mapped IPv6 addresses, which get_sock_ipv4 handles. */
static int is_ap_side(int fd)
{
    uint32_t peer_ip = 0;
    if (get_sock_ipv4(fd, 1, &peer_ip)) {
        if ((peer_ip & 0xFFFFFF00) == 0xC0A80400) return 1;   /* 192.168.4.x */
    }
    uint32_t local_ip = 0;
    if (get_sock_ipv4(fd, 0, &local_ip)) {
        if (local_ip == 0xC0A80401) return 1;                 /* 192.168.4.1 */
    }
    return 0;
}

/* Authentication is per frame (the server completes the WS handshake itself, before any handler code runs):
 * a socket becomes the controlling client (ws_fd) if it is AP-side, or its first message is "T,<LAN_TOKEN>".
 * Frames from any other socket are dropped and the socket is closed. Only the controlling client feeds the watchdog. */
static esp_err_t ws_handler(httpd_req_t *req)
{
    if (req->method == HTTP_GET) return ESP_OK;                              /* handshake */
    int fd = httpd_req_to_sockfd(req);
    httpd_ws_frame_t f = { .type = HTTPD_WS_TYPE_TEXT }; uint8_t buf[64] = {0};
    f.payload = buf;
    esp_err_t r = httpd_ws_recv_frame(req, &f, sizeof buf - 1);
    if (r != ESP_OK) return r;
    if (f.type != HTTPD_WS_TYPE_TEXT || f.len == 0) return ESP_OK;
    buf[f.len] = 0;
    if (fd != ws_fd) {
        int ok = is_ap_side(fd) || (buf[0] == 'T' && buf[1] == ',' && strcmp((char *)buf + 2, LAN_TOKEN) == 0);
        if (!ok) {
            uint32_t peer_ip = 0; char pip[32] = "?";
            if (get_sock_ipv4(fd, 1, &peer_ip)) {
                snprintf(pip, sizeof pip, "%u.%u.%u.%u",
                         (unsigned)((peer_ip >> 24) & 0xff),
                         (unsigned)((peer_ip >> 16) & 0xff),
                         (unsigned)((peer_ip >> 8) & 0xff),
                         (unsigned)(peer_ip & 0xff));
            }
            char m[96]; snprintf(m, sizeof m, "WS unauthorized frame from %s: closing (len %d)\r\n", pip, (int)f.len);
            ctrl_say(m);
            httpd_sess_trigger_close(server, fd); return ESP_OK;
        }
        int old = ws_fd; ws_fd = fd;
        if (old >= 0) httpd_sess_trigger_close(server, old);                 /* replace the previous controller */
        ctrl_say(is_ap_side(fd) ? "WS client authorized (AP)\r\n" : "WS client authorized (LAN token)\r\n");
        ctrl_wifi_seen();
        if (buf[0] == 'T') return ESP_OK;
    }
    ctrl_wifi_seen();
    switch (buf[0]) {
    case 'A': { int p, ro, t, y; if (sscanf((char *)buf, "A,%d,%d,%d,%d", &p, &ro, &t, &y) == 4) {
                    #define CL(v) ((v) < 0 ? 0 : (v) > 255 ? 255 : (v))
                    ctrl_set_axes(CL(p), CL(ro), CL(t), CL(y)); } break; }
    case 'K': ctrl_takeoff(); ctrl_say("WEB: takeoff\r\n"); break;
    case 'L': ctrl_land();    ctrl_say("WEB: land\r\n"); break;
    case 'X': ctrl_estop();   ctrl_say("WEB: EMERGENCY STOP (latched - press RESUME)\r\n"); break;
    case 'G': ctrl_resume();  ctrl_say("WEB: resumed\r\n"); break;
    default: break;                                                          /* 'P' ping / 'T' re-auth: just feeds the watchdog */
    }
    return ESP_OK;
}

static void on_close(httpd_handle_t hd, int sockfd)
{
    /* NOTE: do NOT close(sockfd) here — httpd owns the socket and closes it
     * after this callback returns. Closing it ourselves corrupts the fd
     * table and makes later WebSocket connections flap. */
    if (sockfd == ws_fd) { ws_fd = -1; ctrl_wifi_gone(); ctrl_say("WS client gone -> failsafe\r\n"); }
}

/* /api/tlm : telemetry + network info (no token, read-only) */
static esp_err_t tlm_get(httpd_req_t *req)
{
    ctrl_tlm_t t; ctrl_get_tlm(&t); wifi_sta_list_t l = {0}; esp_wifi_ap_get_sta_list(&l);
    char j[256]; int n = snprintf(j, sizeof j, "{\"st\":%u,\"v\":%.2f,\"lk\":%u,\"fl\":%u,\"age\":%d,\"n\":%u,\"ws\":%d,\"fs\":%d,\"raw\":%u,\"bad\":%u,\"inv\":%d,\"sta\":\"%s\",\"ap_clients\":%d}",
                                 t.state, t.volts, t.link, t.flags, t.age_ms == 0xffffffff ? -1 : (int)t.age_ms, (unsigned)t.count, ws_fd >= 0, t.latched, (unsigned)t.raw, (unsigned)t.bad, t.inv, sta_up ? sta_ip : "", l.num);
    httpd_resp_set_type(req, "application/json"); return httpd_resp_send(req, j, n);
}

static void wifi_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        wifi_event_sta_disconnected_t *d = (wifi_event_sta_disconnected_t *)data; char m[80];
        snprintf(m, sizeof m, "STA disconnected: reason %d\r\n", d->reason); ctrl_say(m);
        /* Cool the STA retry down: re-connecting every 3 s hops the single
         * radio off the AP channel and kicks phones off HW2181-DRONE.
         * net_task honours sta_try_ms as "earliest next attempt". */
        sta_up = 0; sta_connecting = 0; sta_ip[0] = 0;
        sta_try_ms = xTaskGetTickCount() * portTICK_PERIOD_MS; }
    if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *e = (ip_event_got_ip_t *)data; snprintf(sta_ip, sizeof sta_ip, IPSTR, IP2STR(&e->ip_info.ip)); sta_up = 1; sta_connecting = 0;
        char m[96]; snprintf(m, sizeof m, "HOME WIFI up: http://%s/#<token in wifi_secrets.h>\r\n", sta_ip); ctrl_say(m);
    }
}

/* Home-network manager. Scanning/joining hops the radio off the AP channel, so it is only attempted when NO phone is on our AP,
 * no WebSocket client is connected and the drone reports disarmed (state 0). */
static void net_task(void *arg)
{
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(3000));
        if (sta_up) continue;
        wifi_sta_list_t l = {0}; esp_wifi_ap_get_sta_list(&l);
        ctrl_tlm_t t; ctrl_get_tlm(&t);
        int flying = (t.count > 0 && t.age_ms < 1500 && t.state != 0);
        uint32_t now = xTaskGetTickCount() * portTICK_PERIOD_MS;
        if (sta_connecting && now - sta_try_ms < 15000) continue;       /* let an attempt in progress finish */
        if (!sta_connecting && now - sta_try_ms < 30000) continue;      /* cooldown after a failure: keep the AP channel stable */
        if (l.num == 0 && ws_fd < 0 && !flying) { sta_connecting = 1; sta_try_ms = now; esp_wifi_connect(); }
    }
}

static void tlm_task(void *arg)
{
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(200));
        int fd = ws_fd; if (fd < 0 || !server) continue;
        ctrl_tlm_t t; ctrl_get_tlm(&t);
        char j[160]; int n = snprintf(j, sizeof j, "{\"st\":%u,\"v\":%.2f,\"lk\":%u,\"fl\":%u,\"age\":%d,\"fs\":%d,\"raw\":%u,\"bad\":%u,\"inv\":%d}",
                                     t.state, t.volts, t.link, t.flags, t.age_ms == 0xffffffff ? -1 : (int)t.age_ms, t.latched, (unsigned)t.raw, (unsigned)t.bad, t.inv);
        httpd_ws_frame_t f = { .type = HTTPD_WS_TYPE_TEXT, .payload = (uint8_t *)j, .len = n };
        httpd_ws_send_frame_async(server, fd, &f);
    }
}

void wifi_ctrl_status(char *out, int n)
{
    wifi_sta_list_t l = {0}; esp_wifi_ap_get_sta_list(&l); wifi_ap_record_t ap;
    int assoc = esp_wifi_sta_get_ap_info(&ap) == ESP_OK;
    ctrl_tlm_t t; ctrl_get_tlm(&t);
    snprintf(out, n, "net: AP clients=%d ws_fd=%d%s | STA %s ip=%s %s rssi=%d ch=%d\r\n", l.num, (int)ws_fd,
             t.latched ? " LATCHED" : "", sta_up ? "UP" : "down", sta_ip,
             assoc ? (char *)ap.ssid : "(not associated)", assoc ? ap.rssi : 0, assoc ? ap.primary : 0);
}
void wifi_ctrl_scan(void)
{
    wifi_scan_config_t sc = { .show_hidden = true }; char m[120];
    if (esp_wifi_scan_start(&sc, true) != ESP_OK) { ctrl_say("scan failed\r\n"); return; }
    uint16_t n = 0; esp_wifi_scan_get_ap_num(&n); if (n > 20) n = 20;
    static wifi_ap_record_t r[20]; esp_wifi_scan_get_ap_records(&n, r);
    snprintf(m, sizeof m, "scan: %d networks (2.4 GHz only)\r\n", n); ctrl_say(m);
    for (int i = 0; i < n; i++) {
        static const char *am[] = {"open","WEP","WPA","WPA2","WPA/WPA2","EAP","WPA3","WPA2/WPA3"};
        snprintf(m, sizeof m, "  ch%-2d %4d dBm  %-10s  '%s'\r\n", r[i].primary, r[i].rssi, r[i].authmode < 8 ? am[r[i].authmode] : "?", (char *)r[i].ssid); ctrl_say(m);
    }
}
void wifi_ctrl_join(void) { sta_connecting = 1; sta_try_ms = xTaskGetTickCount() * portTICK_PERIOD_MS; esp_wifi_connect(); }

void wifi_ctrl_start(void)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_ap();
    sta_netif = esp_netif_create_default_wifi_sta(); esp_netif_set_hostname(sta_netif, "hw2181-drone");
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, wifi_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, wifi_event, NULL));
    wifi_init_config_t ic = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&ic));
    wifi_config_t wc = { .ap = { .ssid = AP_SSID, .ssid_len = strlen(AP_SSID), .channel = 6, .password = AP_PASS,
                                 .max_connection = 1, .authmode = WIFI_AUTH_WPA2_PSK } };
    wifi_config_t sc = { .sta = { .ssid = HOME_SSID, .password = HOME_PASS, .threshold.authmode = WIFI_AUTH_WPA2_PSK, .pmf_cfg = { .capable = true, .required = false }, .sae_pwe_h2e = WPA3_SAE_PWE_BOTH } };   /* WPA2/WPA3 transition routers */
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &wc));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &sc));
    ESP_ERROR_CHECK(esp_wifi_start());
    esp_wifi_set_ps(WIFI_PS_NONE);                              /* lowest latency */

    httpd_config_t hc = HTTPD_DEFAULT_CONFIG();
    hc.close_fn = on_close; hc.lru_purge_enable = true; hc.max_open_sockets = 7;
    ESP_ERROR_CHECK(httpd_start(&server, &hc));
    httpd_uri_t idx = { .uri = "/", .method = HTTP_GET, .handler = index_get };
    httpd_uri_t ws  = { .uri = "/ws", .method = HTTP_GET, .handler = ws_handler, .is_websocket = true };
    httpd_register_uri_handler(server, &idx);
    httpd_register_uri_handler(server, &ws);
    httpd_uri_t tl = { .uri = "/api/tlm", .method = HTTP_GET, .handler = tlm_get };
    httpd_register_uri_handler(server, &tl);
    xTaskCreate(net_task, "net", 3072, NULL, 3, NULL);
    xTaskCreate(tlm_task, "wstlm", 3072, NULL, 3, NULL);
    ESP_LOGI(TAG, "AP '%s' up: http://192.168.4.1/", AP_SSID);
}
